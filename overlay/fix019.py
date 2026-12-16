#!/usr/bin/env python3
# fix019: do not install the GSI USB test app (UsbDisableDebugger)
#
# What was wrong: device/generic/common/gsi_arm64.mk, which the TB310FU product inherits, adds
# UsbDisableDebugger (com.android.usb.testing.debuggertool.datasignal) to PRODUCT_PACKAGES_DEBUG.
# It is a Google test tool for GSIs with buttons that turn the USB data signal off, so it showed
# up in the app drawer of every userdebug build, including the release builds.
# Fix: drop that line. Make merges inherited product variables after our own makefile, so a
# filter-out in lineage_tb310fu.mk cannot remove it.
import sys

F = "/src/device/generic/common/gsi_arm64.mk"
LINE = "PRODUCT_PACKAGES_DEBUG += UsbDisableDebugger\n"
NEW = "# tb310fu fix019: UsbDisableDebugger (GSI USB test app) not installed\n"

s = open(F).read()
if NEW in s:
    print("(019): already")
    sys.exit(0)
if s.count(LINE) != 1:
    sys.exit("(019): FAIL line found %d times in %s" % (s.count(LINE), F))
open(F, "w").write(s.replace(LINE, NEW))
print("(019): UsbDisableDebugger removed from gsi_arm64.mk")
