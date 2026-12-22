#!/usr/bin/env python3
# fix023: double tap to wake
#
# What was missing: stock has double tap to wake. The ILITEK touch driver wakes the tablet with
# a double tap while the screen is off once /sys/bus/spi/devices/spi2.0/ili_gesture_mode is 1.
# On stock, Lenovo's settings set persist.sys.gesture.dclick and an init rule writes the node.
# LineageOS has its own "Tap to wake" setting, but PowerManagerService only passes it to the
# power HAL (Mode.DOUBLE_TAP_TO_WAKE), and the MediaTek vendor power HAL ignores it.
# Fix: PowerManagerService also sets persist.sys.gesture.dclick when the setting changes. The
# device tree adds the init rule (init.tb310fu.rc), the node's SELinux type as on stock, and
# config_supportDoubleTapWake=true, which shows the setting.
import sys

MARK = "tb310fu fix023"
F = "/src/frameworks/base/services/core/java/com/android/server/power/PowerManagerService.java"
OLD = ("                mDoubleTapWakeEnabled = doubleTapWakeEnabled;\n"
       "                mNativeWrapper.nativeSetPowerMode(Mode.DOUBLE_TAP_TO_WAKE, mDoubleTapWakeEnabled);\n")
NEW = OLD + ("                // %s: the MediaTek power HAL ignores DOUBLE_TAP_TO_WAKE; the touch\n"
             "                // driver's gesture switch follows this property (init.tb310fu.rc), as on stock\n"
             "                SystemProperties.set(\"persist.sys.gesture.dclick\",\n"
             "                        mDoubleTapWakeEnabled ? \"1\" : \"0\");\n" % MARK)
s = open(F).read()
if MARK in s:
    print("(023): already"); sys.exit(0)
if s.count(OLD) != 1:
    sys.exit("!!! PATCH FAILED: (023) anchor found %d times" % s.count(OLD))
if "import android.os.SystemProperties;" not in s:
    sys.exit("!!! PATCH FAILED: (023) SystemProperties not imported")
open(F, "w").write(s.replace(OLD, NEW))
print("(023): PowerManagerService sets persist.sys.gesture.dclick")
