#
# Lenovo Tab M9 (TB310FU)
#
# SPDX-License-Identifier: Apache-2.0
#

DEVICE_PATH := device/lenovo/tb310fu

# GSI-style board: no kernel, system image only (ext4: this 4.19 kernel has no erofs)
include build/make/target/board/generic_arm64/BoardConfig.mk

# MT6768 (Helio G85 / MT8786): 2x Cortex-A75 + 6x Cortex-A55
TARGET_ARCH_VARIANT := armv8-2a
TARGET_CPU_VARIANT := cortex-a55
TARGET_CPU_VARIANT_RUNTIME := cortex-a75
TARGET_2ND_ARCH_VARIANT := armv8-2a
TARGET_2ND_CPU_VARIANT := cortex-a55
TARGET_2ND_CPU_VARIANT_RUNTIME := cortex-a55

TARGET_BOARD_PLATFORM := mt6768
TARGET_BOOTLOADER_BOARD_NAME := t6100a_wifi
TARGET_NO_BOOTLOADER := true

# Display: 800x1340 panel, density 200 (also set by the stock vendor)
TARGET_SCREEN_DENSITY := 200

# fix 11: product props whose values contain spaces
TARGET_PRODUCT_PROP += $(DEVICE_PATH)/product.prop

# fix 22: SELinux rule for Charging control (system_server reaches the kernel charge protection
# switch); platform policy only, the stock vendor policy already allows the write itself
SYSTEM_EXT_PRIVATE_SEPOLICY_DIRS += $(DEVICE_PATH)/sepolicy/private
