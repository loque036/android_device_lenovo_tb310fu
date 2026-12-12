#
# Lenovo Tab M9 (TB310FU)
#
# SPDX-License-Identifier: Apache-2.0
#

DEVICE_PATH := device/lenovo/tb310fu

# Tablet features; the stock vendor declares a handheld with GSM telephony, which this
# Wi-Fi only tablet does not have.
PRODUCT_COPY_FILES += \
    frameworks/native/data/etc/tablet_core_hardware.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/permissions/tablet_core_hardware.xml \
    $(DEVICE_PATH)/permissions/tb310fu-no-telephony.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/permissions/tb310fu-no-telephony.xml

