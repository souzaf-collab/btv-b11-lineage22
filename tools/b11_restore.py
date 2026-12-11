#!/usr/bin/env python3
"""
USB eMMC restorer for BTV B11 (Amlogic S905X3 / SM1) in U-Boot TPL mode (Stage 0.16).

SAFETY: Defaults to --dry-run. Refuses to write a single byte unless BOTH
  --write AND --i-understand-this-writes-emmc are explicitly passed.

Supports:
  1. Restoring the full raw bit-for-bit eMMC backup (emmc_user_full.bin + emmc_boot0.bin + emmc_boot1.bin)
  2. Restoring any single partition image via `download store <part> normal <size>`
  3. Restoring a specific sector range of eMMC user area (e.g. first 256 MiB / reserved / bootloader)

If the eMMC bootloader itself was corrupted and the box is in BootROM MaskROM (Stage 0.0),
first boot TPL over USB using:
  tools/pyamlboot/venv/bin/python tools/pyamlboot/boot-g12.py dumps/partitions/bootloader.img
and then run this script.
"""

import argparse
import hashlib
import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(SCRIPT_DIR, "pyamlboot"))
from pyamlboot import pyamlboot  # noqa: E402

RAM_SCRATCH = 0x02000000
USB_BLOCK = 0x10000  # 64 KiB per writeMedia
MMC_CHUNK_SECTORS = 0x8000  # 16 MiB per mmc write


class B11TplRestorer:
    def __init__(self, timeout=10):
        self.dev = pyamlboot.AmlogicSoC(timeout=timeout)
        self.dev.dev.reset()
        socid = [ord(c) for c in self.dev.identify()]
        print(f"Connected: SOCID={socid[:6]} (ROM {socid[0]}.{socid[1]}, Stage {socid[2]}.{socid[3]})")
        if (socid[2], socid[3]) != (0, 16):
            raise RuntimeError(
                f"Expected TPL stage (0, 16), got ({socid[2]}, {socid[3]}). "
                "If in BootROM (0, 0), first run boot-g12.py dumps/partitions/bootloader.img."
            )

    def bcmd(self, cmd, timeout=30000):
        resp = self.dev.bulkCmd(cmd, timeout=timeout).tobytes().rstrip(b"\x00")
        if resp != b"success":
            raise RuntimeError(f"U-Boot command {cmd!r} failed: {resp!r}")
        return resp

    def _upload_to_device(self, cmd, data_bytes):
        self.dev.tplCommand(1, cmd)
        st = self.dev.tplStat(timeout=10000).tobytes().rstrip(b"\x00")
        if st != b"success":
            raise RuntimeError(f"tplCommand({cmd!r}) failed: {st!r}")
        seq = 0
        for off in range(0, len(data_bytes), USB_BLOCK):
            chunk = data_bytes[off : off + USB_BLOCK]
            ok = self.dev.writeMedia(chunk, ackLen=0x200, seq=seq, retryTimes=0)
            if not ok:
                raise RuntimeError(f"writeMedia failed at seq {seq}")
            ack = self.dev.devRead(0x200, timeout=10000).tobytes()
            if not ack.startswith(b"OK!!"):
                raise RuntimeError(f"Bad ack at seq {seq}: {ack[:32]!r}")
            seq += 1
        self.bcmd("download get_status")

    def restore_raw_file(self, path, hwpart=0, start_sector=0, label="raw"):
        size = os.path.getsize(path)
        assert size % 512 == 0, f"Raw image {path} size ({size}) must be multiple of 512"
        total_sectors = size // 512
        self.bcmd(f"mmc dev 1 {hwpart}")
        self.bcmd("store disprotect key")
        t0 = time.time()
        done_sectors = 0
        with open(path, "rb") as f:
            while done_sectors < total_sectors:
                cnt = min(MMC_CHUNK_SECTORS, total_sectors - done_sectors)
                buf = f.read(cnt * 512)
                blk = start_sector + done_sectors
                self._upload_to_device(f"download mem 0x{RAM_SCRATCH:x} normal 0x{len(buf):x}", buf)
                self.bcmd(f"mmc write 0x{RAM_SCRATCH:x} {blk:x} {cnt:x}", timeout=60000)
                done_sectors += cnt
                mb = (done_sectors * 512) / (1024 * 1024)
                tot_mb = size / (1024 * 1024)
                rate = mb / max(time.time() - t0, 1e-6)
                print(f"  [RESTORE {label}] {mb:.1f}/{tot_mb:.1f} MiB ({100.0*done_sectors/total_sectors:.1f}%) @ {rate:.2f} MB/s", flush=True)
        self.bcmd("mmc dev 1 0")
        print(f"  DONE restoring {label} ({size} bytes)!")

    def restore_partition(self, part, path):
        size = os.path.getsize(path)
        data = open(path, "rb").read()
        print(f"Restoring partition '{part}' ({size} bytes) from {path}...", flush=True)
        if part == "reserved":
            self.bcmd("store disprotect key")
        self._upload_to_device(f"download store {part} normal 0x{size:x}", data)
        print(f"  DONE restoring partition '{part}'!")


def verify_sha256_dir(backup_dir):
    sha_file = os.path.join(backup_dir, "SHA256SUMS.txt")
    if not os.path.exists(sha_file):
        raise RuntimeError(f"Missing {sha_file}")
    print(f"Verifying SHA-256 checksums in {sha_file}...")
    for line in open(sha_file):
        line = line.strip()
        if not line:
            continue
        expected, rel = line.split(None, 1)
        full = os.path.join(backup_dir, rel)
        h = hashlib.sha256()
        with open(full, "rb") as f:
            while True:
                b = f.read(4 * 1024 * 1024)
                if not b:
                    break
                h.update(b)
        actual = h.hexdigest()
        if actual != expected:
            raise RuntimeError(f"CHECKSUM MISMATCH for {rel}: expected {expected}, got {actual}")
        print(f"  OK {rel}")


def main():
    parser = argparse.ArgumentParser(description="BTV B11 eMMC Restorer (safe dry-run by default)")
    parser.add_argument("--full-dir", help="Path to full_backup directory (containing emmc_user_full.bin, emmc_boot0.bin, emmc_boot1.bin, SHA256SUMS.txt)")
    parser.add_argument("--part", help="Single partition name to restore")
    parser.add_argument("--img", help="Path to single partition .img file (used with --part)")
    parser.add_argument("--skip-verify", action="store_true", help="Skip SHA-256 verification before restore")
    parser.add_argument("--write", action="store_true", help="Actually perform writes to eMMC (without this, dry-run only)")
    parser.add_argument("--i-understand-this-writes-emmc", action="store_true", help="Mandatory safety confirmation")
    args = parser.parse_args()

    if not args.full_dir and not (args.part and args.img):
        parser.error("Specify either --full-dir <dir> or both --part <name> and --img <file>")

    if args.full_dir and not args.skip_verify:
        verify_sha256_dir(args.full_dir)

    if not (args.write and args.i_understand_this_writes_emmc):
        print("\n[DRY-RUN] No data written to eMMC. Pass --write --i-understand-this-writes-emmc to execute.")
        return

    restorer = B11TplRestorer()
    if args.full_dir:
        for hwpart, fn in [(1, "emmc_boot0.bin"), (2, "emmc_boot1.bin")]:
            p = os.path.join(args.full_dir, fn)
            if os.path.exists(p):
                restorer.restore_raw_file(p, hwpart=hwpart, label=fn)
        restorer.restore_raw_file(os.path.join(args.full_dir, "emmc_user_full.bin"), hwpart=0, label="emmc_user_full.bin")
    else:
        restorer.restore_partition(args.part, args.img)


if __name__ == "__main__":
    main()
