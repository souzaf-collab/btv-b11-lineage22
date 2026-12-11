#
# SPDX-FileCopyrightText: The LineageOS Project
# SPDX-License-Identifier: Apache-2.0
#

# Not set in time to check, so set before everything else
PRODUCT_IS_ATV := true

# Inherit some common AOSP stuff
$(call inherit-product, device/google/atv/products/atv_base.mk)

# Inherit some common Lineage stuff
$(call inherit-product, vendor/lineage/config/common_full_tv.mk)

# Inherit device configuration
$(call inherit-product, $(LOCAL_PATH)/device.mk)

## Device identifier. This must come after all inclusions
## Uses Google ADT-3 reference ATV identity so YouTube TV (Cobalt/InnerTube)
## issues a valid device token and zero BTV branding exists in build.prop.
PRODUCT_BRAND := ADT-3
PRODUCT_DEVICE := b11
PRODUCT_MANUFACTURER := Askey
PRODUCT_MODEL := ADT-3
PRODUCT_NAME := lineage_b11

PRODUCT_GMS_CLIENTID_BASE := android-droid-tv

PRODUCT_BUILD_PROP_OVERRIDES += \
    BuildDesc="adt3-user 13 TTT1.230205.001 9565391 release-keys" \
    BuildFingerprint=ADT-3/adt3/adt3:13/TTT1.230205.001/9565391:user/release-keys \
    DeviceName=adt3 \
    DeviceProduct=adt3 \
    ProductModel=ADT-3 \
    SystemDevice=adt3 \
    SystemName=adt3
