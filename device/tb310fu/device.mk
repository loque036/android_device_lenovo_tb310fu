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

# Marketing name (fix 10, corrected by fix 11): "Lenovo Tab M9" as the default device name
# (Settings > About, Bluetooth name). ro.product.model stays TB310FU, the real model number.
# fix 11: PRODUCT_PACKAGE_OVERLAYS, not DEVICE_PACKAGE_OVERLAYS (that one builds a vendor RRO,
# and we only ship system). The Bluetooth name lives in product.prop because make splits
# PRODUCT_PRODUCT_PROPERTIES on spaces.
PRODUCT_PACKAGE_OVERLAYS += $(DEVICE_PATH)/overlay


# MP3 playback (fix 14): rank Android's MP3 decoder first. MediaTek's c2.mtk.mp3.decoder,
# ranked first by the vendor, runs in the vendor Codec2 service, which its seccomp filter
# kills (SIGSYS) about 2 s into playback, so music stopped after a second. /product/etc is
# read before /vendor/etc, so this copy replaces the vendor list.
PRODUCT_COPY_FILES += \
    $(DEVICE_PATH)/media/media_codecs_c2.xml:$(TARGET_COPY_OUT_PRODUCT)/etc/media_codecs_c2.xml

# fix 23: system-side init rules (double tap to wake)
PRODUCT_COPY_FILES += \
    $(DEVICE_PATH)/init/init.tb310fu.rc:$(TARGET_COPY_OUT_SYSTEM)/etc/init/init.tb310fu.rc

# fix 26: landscape by default. The panel is native portrait (800x1340); this makes 90 degrees
# (front camera on top) the default rotation for the system and the boot animation. Touch and
# sensors keep the panel's own orientation, unlike a faked landscape panel.
PRODUCT_SYSTEM_PROPERTIES += \
    ro.bootanim.set_orientation_logical_0=ORIENTATION_90
