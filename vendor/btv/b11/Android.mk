#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

LOCAL_PATH := $(call my-dir)

ifeq ($(TARGET_DEVICE),b11)

$(call add-radio-file,radio/bootloader.img)
$(call add-radio-file,radio/misc.img)

endif
