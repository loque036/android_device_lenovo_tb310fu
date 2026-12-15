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

# Bluetooth profiles (fix 9). Android 13+ only starts the profiles a device declares with
# bluetooth.profile.*.enabled; the Android 12 vendor declares none, so A2DP, AVRCP and HFP
# stayed off and audio devices could not connect. Same list as the stock Android 13 product.
PRODUCT_PRODUCT_PROPERTIES += \
    bluetooth.profile.a2dp.source.enabled=true \
    bluetooth.profile.avrcp.target.enabled=true \
    bluetooth.profile.gatt.enabled=true \
    bluetooth.profile.hfp.ag.enabled=true \
    bluetooth.profile.hid.device.enabled=true \
    bluetooth.profile.hid.host.enabled=true \
    bluetooth.profile.map.server.enabled=true \
    bluetooth.profile.opp.enabled=true \
    bluetooth.profile.pan.nap.enabled=true \
    bluetooth.profile.pan.panu.enabled=true \
    bluetooth.profile.pbap.server.enabled=true

# Marketing name (fix 10): "Lenovo Tab M9" as the default device name (Settings > About,
# Bluetooth name). ro.product.model stays TB310FU, the real model number.
DEVICE_PACKAGE_OVERLAYS += $(DEVICE_PATH)/overlay
PRODUCT_PRODUCT_PROPERTIES += \
    bluetooth.device.default_name=Lenovo Tab M9

