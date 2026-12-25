#
# Lenovo Tab M9 (TB310FU): LineageOS system build for the stock vendor
#
# SPDX-License-Identifier: Apache-2.0
#
# Only the system image is built (system_ext and product live inside it, ext4, like a GSI).
# The stock Lenovo vendor, kernel, TEE and the OrangeFox boot image stay on the tablet.

# System-only base: generic system, VNDK APEXes for the Android 12 (VNDK 31) vendor
$(call inherit-product, device/generic/common/gsi_arm64.mk)

# Wi-Fi only: no telephony base
$(call inherit-product, $(SRC_TARGET_DIR)/product/full_base.mk)

# LineageOS: full tablet, Wi-Fi only
$(call inherit-product, vendor/lineage/config/common_full_tablet_wifionly.mk)

# Device
$(call inherit-product, device/lenovo/tb310fu/device.mk)

# Build the system image with Make (LineageOS packages), not the Soong-defined GSI image
USE_SOONG_DEFINED_SYSTEM_IMAGE := false
PRODUCT_SOONG_DEFINED_SYSTEM_IMAGE :=
PRODUCT_USE_DYNAMIC_PARTITION_SIZE := true
PRODUCT_ENFORCE_ARTIFACT_PATH_REQUIREMENTS :=
TARGET_NO_KERNEL_OVERRIDE := true

# Count as a LineageOS GSI-style build: otherwise build/make/target/product/gsi/Android.bp
# enables aosp_system_image, which depends on AOSP's "Calendar" (LineageOS ships Etar) and
# stops Soong analysis (run01). gsi_release.mk only sets this for lineage_gsi_* products.
BUILDING_LINEAGE_GSI := true

PRODUCT_NAME := lineage_tb310fu
PRODUCT_DEVICE := tb310fu
PRODUCT_BRAND := Lenovo
# fix 16: the marketing name as the model, so "Lenovo Tab M9" shows everywhere Android uses
# the model (Settings > About, USB/MTP, other devices), as on stock. The model number TB310FU
# stays in the device name (fix 29), the vendor props and the vendor fingerprint.
PRODUCT_MODEL := Lenovo Tab M9
PRODUCT_MANUFACTURER := LENOVO
# fix 29: ro.product.device in capitals, as on stock. The stock TEE only loads some of its programs,
# among them the one that installs the Widevine L1 key, when this name is on the list of models in
# vendor/thh/ta/isee_model.json, which has "TB310FU". ro.lineage.device stays tb310fu.
PRODUCT_BUILD_PROP_OVERRIDES += DeviceName=TB310FU
PRODUCT_CHARACTERISTICS := tablet

# GApps variant: TB310FU_GAPPS=true in the build environment adds MindTheGapps
# (vendor/gapps, branch cinnamonbun for Android 17). The vanilla build has no Google apps.
ifeq ($(TB310FU_GAPPS),true)
$(call inherit-product, vendor/gapps/arm64/arm64-vendor.mk)
endif
