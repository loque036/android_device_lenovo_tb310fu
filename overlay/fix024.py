#!/usr/bin/env python3
# fix024: tell the touch controller how the screen is rotated
#
# What was missing: the ILITEK touch firmware has a panel_direction setting (edge and palm
# rejection follow the screen's orientation). On stock, Lenovo's DisplayRotation
# (sendRotationToDriverNode, read from stock services.jar) sets persist.sys.panel_direction to
# rotation + 1 (0 deg = 1, 90 = 2, 180 = 3, 270 = 4) on every rotation, and the stock vendor's
# init.project.rc, which is still on the tablet, writes it to
# /sys/bus/spi/devices/spi2.0/panel_direction. LineageOS never sets the property, so the touch
# firmware always assumes portrait.
# Fix: DisplayRotation sets the property for the built-in display when it is created (rotation
# 0) and whenever its rotation changes.
import sys

MARK = "tb310fu fix024"
F = "/src/frameworks/base/services/core/java/com/android/server/wm/DisplayRotation.java"
s = open(F).read()
if MARK in s:
    print("(024): already"); sys.exit(0)

edits = [
    ("        isDefaultDisplay = displayContent.isDefaultDisplay;\n",
     "        isDefaultDisplay = displayContent.isDefaultDisplay;\n"
     "        sendRotationToTouchPanel(Surface.ROTATION_0); // %s\n" % MARK),
    ("        mRotation = rotation;\n\n"
     "        mDisplayContent.applyFixedRotationForNonTopVisibleActivityIfNeeded();\n",
     "        mRotation = rotation;\n"
     "        sendRotationToTouchPanel(rotation); // %s\n\n"
     "        mDisplayContent.applyFixedRotationForNonTopVisibleActivityIfNeeded();\n" % MARK),
    ("    @VisibleForTesting\n    void setRotation(@Surface.Rotation int rotation) {\n",
     "    /**\n"
     "     * %s: the touch firmware's panel direction follows the built-in display's rotation,\n"
     "     * as on stock (rotation + 1). The stock vendor init writes it to the touch driver.\n"
     "     */\n"
     "    private void sendRotationToTouchPanel(@Surface.Rotation int rotation) {\n"
     "        if (!isDefaultDisplay) {\n"
     "            return;\n"
     "        }\n"
     "        try {\n"
     "            SystemProperties.set(\"persist.sys.panel_direction\", String.valueOf(rotation + 1));\n"
     "        } catch (RuntimeException e) {\n"
     "            Slog.w(TAG, \"Failed to set persist.sys.panel_direction\", e);\n"
     "        }\n"
     "    }\n\n"
     "    @VisibleForTesting\n    void setRotation(@Surface.Rotation int rotation) {\n" % MARK),
]
for old, new in edits:
    n = s.count(old)
    if n != 1:
        sys.exit("!!! PATCH FAILED: (024) anchor found %d times: %r" % (n, old[:60]))
    s = s.replace(old, new)
for need in ("import android.os.SystemProperties;", "import android.util.Slog;", "import android.view.Surface;"):
    if need not in s:
        sys.exit("!!! PATCH FAILED: (024) missing " + need)
if "TAG" not in s.split("class DisplayRotation", 1)[1][:4000]:
    sys.exit("!!! PATCH FAILED: (024) no TAG in DisplayRotation")
open(F, "w").write(s)
print("(024): DisplayRotation sets persist.sys.panel_direction")
