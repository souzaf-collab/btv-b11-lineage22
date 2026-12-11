#!/usr/bin/env python3
"""
Read-only USB eMMC / partition dumper for BTV B11 (Amlogic S905X3 / SM1)
running in stock U-Boot TPL USB Burning Mode (Stage 0.16, 1b8e:c003).

Zero writes/erases — strictly read-only commands:
  - env export -t <ram_addr>
  - store dtb read <ram_addr>
  - store size <part> <ram_addr>
  - store disprotect key  (RAM-only flag so raw mmc read can also back up the key/reserved area)
  - upload store <part> normal <size>
  - upload mem <ram_addr> normal <size>
  - mmc dev 1 [hwpart] / mmc read <ram_addr> <blk> <cnt>
"""

import argparse
import hashlib
import os
import struct
import sys
import time
import usb.util

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(SCRIPT_DIR, "pyamlboot"))
from pyamlboot import pyamlboot  # noqa: E402

RAM_SCRATCH = 0x02000000
RAM_SMALL = 0x01080000
USB_CHUNK = 0x10000  # Device streams in up to 64 KiB chunks per REQ_READ_MEDIA (0x33)
MMC_CHUNK_SECTORS = 0x8000  # 32,768 sectors = 16 MiB per mmc read

DEFAULT_PARTITIONS = [
    "bootloader",
    "reserved",
    "env",
    "logo",
    "recovery",
    "misc",
    "dtbo",
    "cri_data",
    "rsv",
    "metadata",
    "vbmeta",
    "param",
    "boot",
    "tee",
    "vendor",
    "odm",
    "system",
    "product",
]


class B11TplDumper:
    def __init__(self, timeout=10):
        self.dev = pyamlboot.AmlogicSoC(timeout=timeout)
        self.dev.dev.reset()
        cfg = self.dev.dev.get_active_configuration()
        intf = cfg[(0, 0)]
        self.epin = usb.util.find_descriptor(
            intf,
            custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress)
            == usb.util.ENDPOINT_IN,
        )
        socid = [ord(c) for c in self.dev.identify()]
        print(f"Connected: SOCID={socid[:6]} (ROM {socid[0]}.{socid[1]}, Stage {socid[2]}.{socid[3]})")
        if (socid[2], socid[3]) != (0, 16):
            raise RuntimeError(
                f"Expected TPL stage (0, 16), got ({socid[2]}, {socid[3]}). "
                "Hold UPDATE button during power-on with USB 2.0 cable connected."
            )

    def bcmd(self, cmd, timeout=15000):
        resp = self.dev.bulkCmd(cmd, timeout=timeout).tobytes().rstrip(b"\x00")
        if resp != b"success":
            raise RuntimeError(f"U-Boot command {cmd!r} failed: {resp!r}")
        return resp

    def bcmd_try(self, cmd, timeout=10000):
        return self.dev.bulkCmd(cmd, timeout=timeout).tobytes().rstrip(b"\x00")

    def _stream_upload(self, total_bytes, out_fp=None, progress_label=None):
        h = hashlib.sha256()
        buf = bytearray() if out_fp is None else None
        rem = total_bytes
        done = 0
        t0 = time.time()
        last_print = t0

        while rem > 0:
            n = min(rem, USB_CHUNK)
            blocks = (n + 511) // 512
            ret = self.dev.dev.ctrl_transfer(0xC0, 0x33, n & 0xFFFF, blocks, 16, timeout=10000)
            hdr = struct.unpack("<IIII", ret.tobytes())
            actual = hdr[1]
            if actual == 0 or actual > rem:
                raise RuntimeError(f"Unexpected upload length {actual} (rem {rem}), hdr={hdr}")
            data = self.epin.read(actual, timeout=10000).tobytes()
            if len(data) != actual:
                raise RuntimeError(f"Short USB read: {len(data)} != {actual}")
            h.update(data)
            if out_fp is not None:
                out_fp.write(data)
            else:
                buf.extend(data)
            rem -= actual
            done += actual

            now = time.time()
            if progress_label and (now - last_print >= 3.0 or rem == 0):
                mb = done / (1024 * 1024)
                tot_mb = total_bytes / (1024 * 1024)
                rate = mb / max(now - t0, 1e-6)
                print(f"  [{progress_label}] {mb:.1f}/{tot_mb:.1f} MiB ({100.0*done/total_bytes:.1f}%) @ {rate:.2f} MB/s", flush=True)
                last_print = now

        return (bytes(buf) if buf is not None else None), h.hexdigest()

    def read_ram(self, addr, size):
        self.bcmd(f"upload mem 0x{addr:x} normal 0x{size:x}")
        data, _ = self._stream_upload(size)
        return data

    def get_partition_size_bytes(self, part):
        self.bcmd(f"store size {part} 0x{RAM_SMALL:x}")
        raw = self.read_ram(RAM_SMALL, 0x200)
        sectors = struct.unpack("<Q", raw[:8])[0]
        return sectors * 512

    def dump_env(self, out_path):
        self.bcmd(f"env export -t 0x{RAM_SMALL:x}")
        raw = self.read_ram(RAM_SMALL, 0x8000)
        txt = raw.split(b"\x00", 1)[0]
        with open(out_path, "wb") as f:
            f.write(txt)
        sha = hashlib.sha256(txt).hexdigest()
        print(f"Saved {out_path} ({len(txt)} bytes) sha256={sha}")
        return sha

    def dump_dtb(self, out_path):
        self.bcmd(f"store dtb read 0x{RAM_SMALL:x}")
        hdr = self.read_ram(RAM_SMALL, 0x200)
        magic, totalsize = struct.unpack(">II", hdr[:8])
        if magic != 0xD00DFEED:
            raise RuntimeError(f"Invalid DTB magic: {hex(magic)}")
        aligned = (totalsize + 511) & ~511
        dtb = self.read_ram(RAM_SMALL, aligned)[:totalsize]
        with open(out_path, "wb") as f:
            f.write(dtb)
        sha = hashlib.sha256(dtb).hexdigest()
        print(f"Saved {out_path} ({len(dtb)} bytes) sha256={sha}")
        return sha

    def dump_partition(self, part, out_path):
        size = self.get_partition_size_bytes(part)
        print(f"Dumping partition '{part}' ({size // (1024*1024)} MiB = {size} bytes) -> {out_path}", flush=True)
        t0 = time.time()
        self.bcmd(f"upload store {part} normal 0x{size:x}")
        with open(out_path, "wb") as f:
            _, sha = self._stream_upload(size, out_fp=f, progress_label=part)
        self.bcmd("echo ok")
        dt = time.time() - t0
        print(f"  DONE {part}: {size/(1024*1024):.2f} MiB in {dt:.2f}s ({(size/(1024*1024))/max(dt,1e-6):.2f} MB/s) sha256={sha}", flush=True)
        return sha

    def select_emmc_hwpart(self, hwpart=0):
        # Select hwpart FIRST because mmc_init clears DISPROTECT_KEY, then enable RAM-only disprotect!
        if hwpart == 0:
            self.bcmd("mmc dev 1 0")
        else:
            self.bcmd(f"mmc dev 1 {hwpart}")
        r = self.bcmd_try("store disprotect key")
        print(f"store disprotect key (post mmc dev 1 {hwpart}) -> {r}")

    def probe_emmc_sectors(self, hwpart=0, max_mib=64 * 1024):
        self.select_emmc_hwpart(hwpart)
        # First check if sector 0 is readable at all
        if self.bcmd_try(f"mmc read 0x{RAM_SCRATCH:x} 0 1") != b"success":
            return 0
        lo_m, hi_m = 0, max_mib
        while lo_m < hi_m:
            mid = (lo_m + hi_m + 1) // 2
            sec = mid * 2048 - 1
            if self.bcmd_try(f"mmc read 0x{RAM_SCRATCH:x} {sec:x} 1") == b"success":
                lo_m = mid
            else:
                hi_m = mid - 1
        lo, hi = lo_m * 2048, (lo_m + 1) * 2048
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if self.bcmd_try(f"mmc read 0x{RAM_SCRATCH:x} {mid-1:x} 1") == b"success":
                lo = mid
            else:
                hi = mid - 1
        return lo

    def dump_raw_emmc(self, start_sector, num_sectors, out_path, label="raw_emmc", hwpart=0, resume=False):
        self.select_emmc_hwpart(hwpart)
        total_bytes = num_sectors * 512
        done_sectors = 0
        mode = "wb"
        if resume and os.path.exists(out_path):
            existing = os.path.getsize(out_path)
            if existing % 512 == 0 and existing <= total_bytes:
                done_sectors = existing // 512
                mode = "r+b"
                print(f"Resuming {label} at sector {done_sectors} ({existing/(1024*1024):.1f} MiB)", flush=True)

        print(f"Dumping raw eMMC hwpart={hwpart} sectors {start_sector}..{start_sector+num_sectors-1} ({total_bytes/(1024*1024):.2f} MiB) -> {out_path}", flush=True)
        t0 = time.time()
        last_print = t0
        session_start_sectors = done_sectors

        with open(out_path, mode) as f:
            if mode == "r+b":
                f.seek(done_sectors * 512)
            while done_sectors < num_sectors:
                cnt = min(MMC_CHUNK_SECTORS, num_sectors - done_sectors)
                blk = start_sector + done_sectors
                self.bcmd(f"mmc read 0x{RAM_SCRATCH:x} {blk:x} {cnt:x}", timeout=20000)
                chunk_bytes = cnt * 512
                self.bcmd(f"upload mem 0x{RAM_SCRATCH:x} normal 0x{chunk_bytes:x}")
                rem = chunk_bytes
                while rem > 0:
                    n = min(rem, USB_CHUNK)
                    blocks = (n + 511) // 512
                    ret = self.dev.dev.ctrl_transfer(0xC0, 0x33, n & 0xFFFF, blocks, 16, timeout=10000)
                    actual = struct.unpack("<IIII", ret.tobytes())[1]
                    if actual == 0 or actual > rem:
                        raise RuntimeError(f"Unexpected upload length {actual} (rem {rem})")
                    data = self.epin.read(actual, timeout=10000).tobytes()
                    if len(data) != actual:
                        raise RuntimeError(f"Short USB read: {len(data)} != {actual}")
                    f.write(data)
                    rem -= actual
                done_sectors += cnt
                now = time.time()
                if now - last_print >= 5.0 or done_sectors == num_sectors:
                    mb = (done_sectors * 512) / (1024 * 1024)
                    tot_mb = total_bytes / (1024 * 1024)
                    sess_mb = ((done_sectors - session_start_sectors) * 512) / (1024 * 1024)
                    rate = sess_mb / max(now - t0, 1e-6)
                    eta = (tot_mb - mb) / max(rate, 0.1)
                    print(f"  [{label}] {mb:.1f}/{tot_mb:.1f} MiB ({100.0*done_sectors/num_sectors:.1f}%) @ {rate:.2f} MB/s (ETA {eta:.0f}s)", flush=True)
                    last_print = now

        self.bcmd("echo ok")
        # Compute full file SHA-256 on disk to guarantee exact integrity even across resumes
        h = hashlib.sha256()
        with open(out_path, "rb") as f:
            while True:
                b = f.read(4 * 1024 * 1024)
                if not b:
                    break
                h.update(b)
        sha = h.hexdigest()
        dt = time.time() - t0
        print(f"  DONE {label}: {total_bytes/(1024*1024):.2f} MiB in {dt:.1f}s sha256={sha}", flush=True)
        return sha


def main():
    parser = argparse.ArgumentParser(description="Read-only USB eMMC dumper for BTV B11 (TPL Stage 0.16)")
    parser.add_argument("--out-dir", default=os.path.join(SCRIPT_DIR, "..", "dumps"), help="Output directory")
    parser.add_argument(
        "--mode",
        choices=["partitions", "full-emmc"],
        default="partitions",
        help="partitions: env + dtb + raw first 36 MiB + 18 partitions; full-emmc: 100%% raw bit-for-bit eMMC (user + boot0 + boot1 + reserved/keys)",
    )
    parser.add_argument("--part", action="append", help="Dump only specific partition(s)")
    parser.add_argument("--resume", action="store_true", help="Resume interrupted full-emmc raw dump")
    args = parser.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)
    dumper = B11TplDumper()
    checksums = []

    if args.part:
        dumper.bcmd_try("store disprotect key")
        for p in args.part:
            fname = f"{p}.img"
            sha = dumper.dump_partition(p, os.path.join(args.out_dir, fname))
            checksums.append((sha, fname))
        sha_path = os.path.join(args.out_dir, "SHA256SUMS.txt")
        with open(sha_path, "a") as f:
            for sha, rel in checksums:
                f.write(f"{sha}  {rel}\n")
    elif args.mode == "partitions":
        sha = dumper.dump_env(os.path.join(args.out_dir, "uboot_env.txt"))
        checksums.append((sha, "uboot_env.txt"))
        sha = dumper.dump_dtb(os.path.join(args.out_dir, "stock_b11.dtb"))
        checksums.append((sha, "stock_b11.dtb"))
        sha = dumper.dump_raw_emmc(0, 36 * 2048, os.path.join(args.out_dir, "raw_first_36mb.bin"), label="raw_36m")
        checksums.append((sha, "raw_first_36mb.bin"))
        parts_dir = os.path.join(args.out_dir, "partitions")
        os.makedirs(parts_dir, exist_ok=True)
        for p in DEFAULT_PARTITIONS:
            rel = os.path.join("partitions", f"{p}.img")
            try:
                sha = dumper.dump_partition(p, os.path.join(args.out_dir, rel))
                checksums.append((sha, rel))
            except Exception as e:
                print(f"  WARNING: partition '{p}' failed ({e}), continuing...", flush=True)
                dumper.dev.dev.reset()
        sha_path = os.path.join(args.out_dir, "SHA256SUMS.txt")
        with open(sha_path, "w") as f:
            for sha, rel in checksums:
                f.write(f"{sha}  {rel}\n")
    elif args.mode == "full-emmc":
        full_dir = os.path.join(args.out_dir, "full_backup")
        os.makedirs(full_dir, exist_ok=True)

        sha = dumper.dump_env(os.path.join(full_dir, "uboot_env.txt"))
        checksums.append((sha, "uboot_env.txt"))
        sha = dumper.dump_dtb(os.path.join(full_dir, "stock_b11.dtb"))
        checksums.append((sha, "stock_b11.dtb"))

        # Dump eMMC hardware boot partitions boot0 (hwpart 1) and boot1 (hwpart 2)
        for hwpart, name in [(1, "emmc_boot0.bin"), (2, "emmc_boot1.bin")]:
            secs = dumper.probe_emmc_sectors(hwpart=hwpart, max_mib=32)
            print(f"eMMC hwpart {hwpart} ({name}): {secs} sectors ({secs*512/(1024*1024):.2f} MiB)")
            if secs > 0:
                sha = dumper.dump_raw_emmc(0, secs, os.path.join(full_dir, name), label=name, hwpart=hwpart)
                checksums.append((sha, name))

        # Dump 100% of eMMC user area (hwpart 0) bit-for-bit, including bootloader + reserved/key + all partitions + cache + data
        sectors = dumper.probe_emmc_sectors(hwpart=0)
        print(f"Exact eMMC user area: {sectors} sectors ({sectors * 512} bytes = {sectors / 2048:.2f} MiB)")
        sha = dumper.dump_raw_emmc(
            0, sectors, os.path.join(full_dir, "emmc_user_full.bin"),
            label="full_user", hwpart=0, resume=args.resume
        )
        checksums.append((sha, "emmc_user_full.bin"))

        # Switch back to hwpart 0 cleanly
        dumper.bcmd("mmc dev 1 0")

        sha_path = os.path.join(full_dir, "SHA256SUMS.txt")
        with open(sha_path, "w") as f:
            for sha, rel in checksums:
                f.write(f"{sha}  {rel}\n")
        print(f"\nFULL BACKUP COMPLETE! Checksums written to {sha_path}")


if __name__ == "__main__":
    main()
