#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

## Bluetooth (Ampak AP6212A / Broadcom BCM43438A1 on UART /dev/ttyS1)
BOARD_HAVE_BLUETOOTH := true

PRODUCT_PACKAGES += \
    BluetoothOverlayTarget \
    libbt-vendor

$(call soong_config_set,brcm_libbt,bdroid_buildcfg_include_dir,$(LOCAL_PATH)/bluetooth/include)
$(call soong_config_set,brcm_libbt,custom_bt_config,//$(LOCAL_PATH):vnd_b11.txt)
$(call soong_config_set_bool,brcm_libbt,use_bluetooth_bcm4343,true)

PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/configs/bt/bt_vendor.conf:$(TARGET_COPY_OUT_VENDOR)/etc/bluetooth/bt_vendor.conf

## Bluetooth firmware (LineageOS dhd-driver shared Broadcom HCDs + B11 BCM43438A1.hcd in b11-vendor.mk)
include kernel/amlogic/kernel-modules/dhd-driver/firmware/bluetooth/bluetooth.mk

## Factory
PRODUCT_HOST_PACKAGES += \
    aml_image_packer

## Init (loads dhd.ko for Ampak AP6212A Wi-Fi)
PRODUCT_PACKAGES += \
    init.amlogic.wifi_buildin.rc

## IR Remote (strictly hardware keymaps)
PRODUCT_COPY_FILES += \
    $(LOCAL_PATH)/configs/ir/remote.cfg:$(TARGET_COPY_OUT_VENDOR)/etc/remote.cfg \
    $(LOCAL_PATH)/configs/ir/remote.tab:$(TARGET_COPY_OUT_VENDOR)/etc/remote.tab \
    $(LOCAL_PATH)/configs/ir/remote.tab1:$(TARGET_COPY_OUT_VENDOR)/etc/remote.tab1 \
    $(LOCAL_PATH)/configs/ir/remote.tab2:$(TARGET_COPY_OUT_VENDOR)/etc/remote.tab2 \
    $(LOCAL_PATH)/configs/ir/remote.tab3:$(TARGET_COPY_OUT_VENDOR)/etc/remote.tab3 \
    $(LOCAL_PATH)/configs/ir/Vendor_0001_Product_0001.kl:$(TARGET_COPY_OUT_VENDOR)/usr/keylayout/Vendor_0001_Product_0001.kl

## Platform
TARGET_AMLOGIC_SOC := sm1

## Soong Namespaces
PRODUCT_SOONG_NAMESPACES += \
    $(LOCAL_PATH) \
    hardware/broadcom/libbt

## TEE (disabled for Phase 1, matching odroidc4)
TARGET_HAS_TEE := false

## Wi-Fi (Ampak AP6212A / Broadcom BCM43438A1, SDIO 4-bit)
BOARD_HAVE_WIFI := true

include kernel/amlogic/kernel-modules/dhd-driver/firmware/wifi/wifi.mk

## Inherit from the common tree product makefile
$(call inherit-product, device/amlogic/g12-common/g12.mk)

## Inherit from the proprietary files makefile
$(call inherit-product, vendor/btv/b11/b11-vendor.mk)
