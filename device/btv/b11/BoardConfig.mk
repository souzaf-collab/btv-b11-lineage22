#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

DEVICE_PATH := device/btv/b11

## Bluetooth (Ampak AP6212A / Broadcom BCM43438A1 on /dev/ttyS1)
BOARD_HAVE_BLUETOOTH := true

## Bootloader
TARGET_BOOTLOADER_BOARD_NAME := b11

## OTA
TARGET_OTA_ASSERT_DEVICE := b11,adt3

## USB (both Type-A ports in Host mode, matching stock B11)
TARGET_USB_DEFAULT_MODE := host

## DTB
TARGET_DTB_NAME := sm1_s905x3_b11

## Kernel modules
TARGET_KERNEL_EXT_MODULES := \
    dhd-driver/bcmdhd.101.10.591.x

## Partitions
BOARD_SUPER_PARTITION_SIZE := 2084569088

## Properties
TARGET_SYSTEM_EXT_PROP += $(DEVICE_PATH)/system_ext.prop
TARGET_VENDOR_PROP += $(DEVICE_PATH)/vendor.prop

## Wi-Fi (Ampak AP6212A / Broadcom BCM43438A1, SDIO 02D0:A9A6)
BOARD_HOSTAPD_PRIVATE_LIB := lib_driver_cmd_bcmdhd
BOARD_WLAN_DEVICE := bcmdhd
BOARD_WPA_SUPPLICANT_DRIVER := NL80211
BOARD_WPA_SUPPLICANT_PRIVATE_LIB := lib_driver_cmd_bcmdhd
WIFI_DRIVER_FW_PATH_STA := "/wifi/fw_bcm43438a1.bin"
WIFI_DRIVER_FW_PATH_AP := "/wifi/fw_bcm43438a1_apsta.bin"
WIFI_DRIVER_FW_PATH_P2P := "/wifi/fw_bcm43438a1_p2p.bin"
WIFI_DRIVER_FW_PATH_PARAM := "/sys/module/dhd/parameters/firmware_path"
WPA_SUPPLICANT_VERSION := VER_0_8_X

## Include the common tree BoardConfig makefile
include device/amlogic/g12-common/BoardConfigCommon.mk

## Include the proprietary BoardConfig makefile
include vendor/btv/b11/BoardConfigVendor.mk
