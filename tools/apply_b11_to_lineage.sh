#!/usr/bin/env bash
# Idempotently installs BTV B11 device tree, vendor radio/makefiles, kernel DTS,
# and sm1_b11_v1 U-Boot board files into a LineageOS 22.2 source tree.
#
# Usage:
#   ./tools/apply_b11_to_lineage.sh /path/to/lineage

set -euo pipefail

if [[ $# -ne 1 ]]; then
    echo "Usage: $0 <lineage_root>" >&2
    exit 1
fi

LINEAGE_ROOT="$(readlink -f "$1")"
B11_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ ! -d "$LINEAGE_ROOT/device/amlogic/g12-common" ]]; then
    echo "Error: $LINEAGE_ROOT does not look like a synced LineageOS 22.2 tree (missing device/amlogic/g12-common)" >&2
    exit 1
fi

echo "==> 1. Installing device/btv/b11"
mkdir -p "$LINEAGE_ROOT/device/btv/b11"
rsync -a --delete --exclude='.git' "$B11_ROOT/device/btv/b11/" "$LINEAGE_ROOT/device/btv/b11/"

echo "==> 2. Installing vendor/btv/b11 (bootloader.img + misc.img + makefiles)"
mkdir -p "$LINEAGE_ROOT/vendor/btv/b11"
rsync -a --delete --exclude='.git' "$B11_ROOT/vendor/btv/b11/" "$LINEAGE_ROOT/vendor/btv/b11/"

echo "==> 3. Installing kernel DTS (sm1_s905x3_b11.dts)"
DTS_DIR="$LINEAGE_ROOT/kernel/amlogic/linux-4.9/arch/arm64/boot/dts/amlogic"
cp "$B11_ROOT/kernel-patches/b11_overrides.dtsi" "$DTS_DIR/b11_overrides.dtsi"
cp "$DTS_DIR/sm1_s905x3_ac213.dts" "$DTS_DIR/sm1_s905x3_b11.dts"
printf '\n#include "b11_overrides.dtsi"\n' >> "$DTS_DIR/sm1_s905x3_b11.dts"

if ! grep -q "sm1_s905x3_b11.dtb" "$DTS_DIR/Makefile"; then
    sed -i '/sm1_s905x3_odroidc4.dtb/a dtb-y += sm1_s905x3_b11.dtb' "$DTS_DIR/Makefile"
fi


echo "==> 3b. Patching remote_meson.c so IR mouse cursor appears immediately on toggle"
RM_C="$LINEAGE_ROOT/kernel/amlogic/linux-4.9/drivers/amlogic/input/remote/remote_meson.c"
python3 - "$RM_C" << 'PYEOF'
import sys
p = sys.argv[1]
txt = open(p).read()
needle = "if (ct->ir_dev_mode == NORMAL_MODE)\n\t\t\tct->ir_dev_mode = MOUSE_MODE;"
repl = "if (ct->ir_dev_mode == NORMAL_MODE) {\n\t\t\tct->ir_dev_mode = MOUSE_MODE;\n\t\t\tinput_event(chip->r_dev->input_device, EV_REL, REL_X, 1);\n\t\t\tinput_sync(chip->r_dev->input_device);\n\t\t}"
if "REL_X, 1" not in txt:
    assert needle in txt, "needle not found in remote_meson.c"
    txt = txt.replace(needle, repl, 1)
    open(p, "w").write(txt)
    print("  Patched remote_meson.c instant mouse cursor!")
else:
    print("  OK: remote_meson.c already patched")
PYEOF

echo "==> 4. Verifying vendor dependencies (TheMuppets)"
for dep in vendor/hardkernel/odroidc4 vendor/amlogic/g12-common; do
    if [[ ! -d "$LINEAGE_ROOT/$dep" ]]; then
        echo "WARNING: missing $dep (clone from TheMuppets branch lineage-22.2 before brunch b11)"
    else
        echo "  OK: $dep present"
    fi
done

echo ""
echo "Done! Next inside $LINEAGE_ROOT:"
echo "  source build/envsetup.sh && breakfast b11 && brunch b11"
