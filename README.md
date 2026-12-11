# LineageOS 22.2 (Android 15 TV) — BTV B11

[![LineageOS](https://img.shields.io/badge/LineageOS-22.2-167C80?style=flat&logo=lineageos&logoColor=white)](https://github.com/LineageOS/android)
[![Android](https://img.shields.io/badge/Android-15%20TV-3DDC84?style=flat&logo=android&logoColor=white)](https://developer.android.com/tv)
[![SoC](https://img.shields.io/badge/SoC-Amlogic%20S905X3-blue?style=flat)](#supported-hardware)
[![Release](https://img.shields.io/github/v/release/souzaf-collab/btv-b11-lineage22?style=flat&label=Release)](https://github.com/souzaf-collab/btv-b11-lineage22/releases)
[![License](https://img.shields.io/badge/License-Apache%202.0-orange?style=flat)](LICENSE)

> 🇧🇷 **[Leia esta documentação em Português (README.pt-BR.md)](README.pt-BR.md)**

Full port of **LineageOS 22.2** (Android 15, **Android TV** UI) for the **BTV B11** TV Box (Amlogic S905X3 / SM1), built on top of the official **HardKernel ODROID-C4** (`device/hardkernel/odroidc4`) and **Amlogic G12/SM1** trees — replacing the stock firmware completely with a clean, debloated, **SELinux Enforcing** Android 15 TV system.

> [!WARNING]
> This project is experimental and provided as-is without warranty. Always take a **full eMMC backup** before flashing anything to your device.

---

## Engineering Highlights

Key technical problems solved during bringup:

- **Solderless / UART-free eMMC Backup & Recovery (`Stage 0.16` TPL):** Discovered that USB Burn Mode (`1b8e:c003`) exposes the stock U-Boot TPL with DDR3 already initialized, enabling full bit-for-bit eMMC dumps (`emmc_user_full.bin`, `boot0`, `boot1`, partitions, and stock DTB) and safe partition flashing over USB via `tools/b11_dump.py` and `tools/b11_restore.py` (`pyamlboot`).
- **Soong Mali GPU Dependency Fix:** Switched `libGLES_mali` in `vendor/btv/b11` to Soong `cc_prebuilt_library_shared` (`odroidc4` namespace) so `libdmabufheap.so` is properly packaged on `/vendor/lib`.
- **Custom Kernel Device Tree & Input Patches (`kernel-patches/b11_overrides.dtsi`):**
  - 2 GiB DDR3 memory map, internal 10/100 Ethernet PHY, AP6212A (BCM43438A1) SDIO Wi-Fi + UART Bluetooth (`/dev/ttyS1`), and stock IR remote keymaps (`0x4040`).
  - Remapped status LED to `GPIOH_6` (`default-state = "on"`).
  - Configured USB 2.0 PHY/controller for Host mode (`otg = <0>`, `dwc2_a` disabled).
  - Patched `remote_meson.c` (`tools/apply_b11_to_lineage.sh`) so toggling IR Mouse mode immediately renders the cursor.

---

## Supported Hardware

| Component | Specification |
| :--- | :--- |
| **SoC** | Amlogic S905X3 (SM1, ARMv8 64-bit / 32-bit `arm` userspace) |
| **RAM** | 2 GiB DDR3 |
| **Storage** | 16 GiB eMMC |
| **Wi-Fi / Bluetooth** | Ampak AP6212A (Broadcom BCM43438A1 — SDIO + UART `/dev/ttyS1`) |
| **Ethernet** | Internal 10/100 PHY (`internal_phy = 1`) |
| **IR Remote** | Meson IR receiver (`0x4040` + built-in Mouse cursor toggle) |
| **USB Ports** | USB 2.0 and USB 3.0 in Host mode |

---

## Current Status

### Working
- Autonomous boot from internal eMMC with **SELinux `Enforcing`**
- **1080p60 HDMI** video + HDMI audio with hardware decoding
- **Wi-Fi** (`bcmdhd` / AP6212A) and **Bluetooth** (`libbt-vendor`)
- **Ethernet**
- Full **IR remote** + instant Mouse mode cursor
- Center status **LED** (`GPIOH_6`)
- **USB Host** ports (mouse, keyboard, flash drives)
- **MindTheGapps 15.0 (`arm-ATV`)** compatible (Play Store, YouTube TV, etc.)

### Known Limitations
- **Widevine L3 (`TARGET_HAS_TEE := false`):** No factory TEE/RPMB provisioning. Apps that strictly require Widevine L1 or hardware-backed Cast/Play Integrity attestation (such as official Netflix TV and certified Google Cast receivers) will not authenticate at L1.
- **LineageOS 22.2 (Android 15):** Official LineageOS support for S905X3 / Linux 4.9 ended with `lineage-22.2`.

---

## Development Environment

- **Local OS:** Developed and tested on **Ubuntu 26.04.1 LTS (Resolute Raccoon)** (8 threads, ~13 GiB RAM). Adapting the **backup, USB flashing, and `adb sideload` workflow to Windows** is straightforward: `tools/b11_dump.py` and `tools/b11_restore.py` are pure Python 3 scripts requiring only `pyusb` with a `libusb`/WinUSB driver (via **Zadig** for `1b8e:c003`) and Windows `adb` — or running directly inside **WSL2** with `usbipd`. *(Only compiling LineageOS from source requires Linux.)*
- **Cloud Build (GCP):** Because 13 GiB of local RAM was insufficient for `soong_build` and linking LineageOS 22.2, the full ROM build (`brunch b11`) was executed on a **Google Cloud `n2-standard-16`** VM (**16 vCPUs, 64 GiB RAM**, 400 GB SSD, Spot), completing in ~2h10min with ~19 GiB peak RAM usage and zero swap.

---

## Installation Guide

### Prerequisites
- Linux PC (tested on Ubuntu 26.04.1 LTS; Windows works for flashing/ADB via `pyusb` + Zadig or WSL2) with `python3`, `pyusb`/`libusb`, and `adb` (`android-sdk-platform-tools`)
- **USB-A male ↔ USB-A male** cable connected to the B11 burn USB port
- Clone this repository along with [`pyamlboot`](https://github.com/superna9999/pyamlboot) in `tools/pyamlboot`:
  ```bash
  git clone https://github.com/souzaf-collab/btv-b11-lineage22.git
  cd btv-b11-lineage22
  git clone https://github.com/superna9999/pyamlboot.git tools/pyamlboot
  ```

### 1. Enter USB Burn Mode (`1b8e:c003`)
1. Unplug the B11 power cable.
2. Connect the USB-A ↔ USB-A cable between your PC and the B11 burn port.
3. Press and hold the reset pin inside the **AV** port while plugging in power.
4. Release after ~3 seconds and confirm `1b8e:c003` appears in `lsusb`.

### 2. Back Up eMMC (Mandatory)
Save a full backup of your original firmware before writing anything:
```bash
python3 tools/b11_dump.py --help
```
*(To restore a full backup later: `python3 tools/b11_restore.py --full-dir <backup_dir> --write --i-understand-this-writes-emmc`.)*

### 3. Download & Verify Release Assets
Download all assets from [**Releases**](https://github.com/souzaf-collab/btv-b11-lineage22/releases) and verify SHA-256 checksums:
```bash
sha256sum -c b11_release_sha256.txt
```

### 4. Flash Boot & Recovery Partitions via USB Burn Mode
With the B11 in USB Burn Mode (`1b8e:c003`):
```bash
python3 tools/b11_restore.py --part _aml_dtb --img dtb.img      --write --i-understand-this-writes-emmc
python3 tools/b11_restore.py --part boot     --img boot.img     --write --i-understand-this-writes-emmc
python3 tools/b11_restore.py --part dtbo     --img dtbo.img     --write --i-understand-this-writes-emmc
python3 tools/b11_restore.py --part recovery --img recovery.img --write --i-understand-this-writes-emmc
python3 tools/b11_restore.py --part vbmeta   --img vbmeta.img   --write --i-understand-this-writes-emmc
```

### 5. Sideload LineageOS (and MindTheGapps) in Recovery
1. Power off, disconnect the burn cable if switching to TV HDMI, and boot into **LineageOS Recovery** by holding the **AV** reset button while powering on.
2. On first install, select **Factory reset → Format data/factory reset**.
3. Select **Apply update → Apply from ADB**, then run on your PC:
   ```bash
   adb sideload lineage-22.2-20261210-UNOFFICIAL-b11.zip
   ```
4. *(Optional — recommended for Play Store & YouTube TV)* Without rebooting, select **Apply update → Apply from ADB** again and sideload **MindTheGapps 15.0 `arm-ATV`** (confirm *Yes* if prompted about signature verification):
   ```bash
   adb sideload MindTheGapps-15.0.0-arm-ATV-*.zip
   ```
5. Select **Reboot system now**. First boot takes ~1–2 minutes.

> [!NOTE]
> Since both USB ports operate in Host mode after booting Android, use **ADB over network** (Developer Options) in daily use: `adb connect <B11_IP>:5555`.

---

## Repository Structure

- [`device/btv/b11/`](device/btv/b11/) — BTV B11 device tree (`BoardConfig.mk`, `device.mk`, `lineage_b11.mk`, overlays, Wi-Fi/BT/IR configs, properties).
- [`vendor/btv/b11/`](vendor/btv/b11/) — Minimal hardware-only proprietary blobs (Mali GPU, AP6212A firmware, `bootloader.img`).
- [`kernel-patches/`](kernel-patches/) — `b11_overrides.dtsi` applied on top of `sm1_s905x3_ac213.dts`.
- [`tools/`](tools/) — Helper scripts (`apply_b11_to_lineage.sh`, `b11_dump.py`, `b11_restore.py`).
- [`fip-b11/`](fip-b11/) — Reference bootloader/FIP artifacts.
- [`CLAUDE.md`](CLAUDE.md) — Detailed technical bringup notes (Portuguese).

---

## Building from Source

On a Linux build machine with **32+ GiB RAM** (e.g., GCP `n2-standard-16`):

1. Sync `lineage-22.2` and clone the reference vendor repositories:
   ```bash
   git clone -b lineage-22.2 --depth=1 https://github.com/TheMuppets/proprietary_vendor_hardkernel_odroidc4 vendor/hardkernel/odroidc4
   git clone -b lineage-22.2 --depth=1 https://github.com/TheMuppets/proprietary_vendor_amlogic_g12-common vendor/amlogic/g12-common
   ```
2. Apply B11 device/vendor trees and kernel patches:
   ```bash
   ./tools/apply_b11_to_lineage.sh /path/to/lineage
   ```
3. Build:
   ```bash
   cd /path/to/lineage
   source build/envsetup.sh
   breakfast b11
   brunch b11
   ```

---

## Credits & Source Repositories

- **LineageOS (`lineage-22.2`):** https://github.com/LineageOS/android
- **HardKernel ODROID-C4 Device Tree:** https://github.com/LineageOS/android_device_hardkernel_odroidc4
- **Amlogic G12 Common Device Tree:** https://github.com/LineageOS/android_device_amlogic_g12-common
- **Amlogic Linux 4.9 Kernel:** https://github.com/LineageOS/android_kernel_amlogic_linux-4.9
- **TheMuppets (Proprietary Vendor Blobs):**
  - https://github.com/TheMuppets/proprietary_vendor_hardkernel_odroidc4
  - https://github.com/TheMuppets/proprietary_vendor_amlogic_g12-common
- **pyamlboot (`superna9999`):** https://github.com/superna9999/pyamlboot

---

## Author

**Flavio F. de Souza**
- GitHub: [@souzaf-collab](https://github.com/souzaf-collab)
- LinkedIn: [linkedin.com/in/flaviofsouza](https://www.linkedin.com/in/flaviofsouza/)
