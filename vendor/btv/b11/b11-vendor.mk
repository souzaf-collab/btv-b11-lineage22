#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

PRODUCT_SOONG_NAMESPACES += \
    vendor/btv/b11 \
    vendor/hardkernel/odroidc4

# Reuse Mali-G31 Bifrost userspace blob + Soong shared_libs (libdmabufheap, etc.)
# from TheMuppets odroidc4 (same S905X3 GPU, zero BTV blobs)
PRODUCT_PACKAGES += \
    libGLES_mali \
    vendor_lib_hw_vulkan_amlogic_so

# Strictly hardware radio firmware for Ampak AP6212A (Broadcom BCM43438A1, SDIO 02D0:A9A6)
# Extracted from stock factory dump — ZERO BTV software/services.
PRODUCT_COPY_FILES += \
    vendor/btv/b11/proprietary/vendor/etc/wifi/fw_bcm43438a1.bin:$(TARGET_COPY_OUT_VENDOR)/firmware/wifi/fw_bcm43438a1.bin \
    vendor/btv/b11/proprietary/vendor/etc/wifi/fw_bcm43438a1_apsta.bin:$(TARGET_COPY_OUT_VENDOR)/firmware/wifi/fw_bcm43438a1_apsta.bin \
    vendor/btv/b11/proprietary/vendor/etc/wifi/fw_bcm43438a1_p2p.bin:$(TARGET_COPY_OUT_VENDOR)/firmware/wifi/fw_bcm43438a1_p2p.bin \
    vendor/btv/b11/proprietary/vendor/etc/wifi/nvram_ap6212a.txt:$(TARGET_COPY_OUT_VENDOR)/firmware/wifi/nvram_ap6212a.txt \
    vendor/btv/b11/proprietary/vendor/etc/bluetooth/BCM43438A1.hcd:$(TARGET_COPY_OUT_VENDOR)/etc/bluetooth/BCM43438A1.hcd
