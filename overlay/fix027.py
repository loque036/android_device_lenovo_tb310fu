#!/usr/bin/env python3
# fix027: right battery capacity in Settings > Battery > Battery information
#
# What was wrong: the page showed a design capacity of 510 mAh and a maximum capacity of
# "5100 mAh (1000%)". The stock kernel reports charge_full_design ten times too small (510000 uAh,
# the battery is 5100 mAh), and its charge_full is not a measurement: it is always the nominal
# 5100000 uAh, so it says nothing about wear.
#
# Fix:
#  1. BatteryService: a design capacity under 1000 mAh is multiplied by 10.
#  2. Settings: a maximum capacity exactly equal to the design capacity is the nominal value, not a
#     measurement, so show "Not available" instead of a permanent 100 %.
import os, sys

MARK = "tb310fu fix027"
SRC = "/src"
done = []

def patch(path, old, new):
    s = open(path).read()
    if MARK in s:
        return
    n = s.count(old)
    if n != 1:
        sys.exit("!!! PATCH FAILED: (027) %d matches in %s" % (n, path))
    open(path, "w").write(s.replace(old, new))
    done.append(os.path.basename(path))

patch(SRC + "/frameworks/base/services/core/java/com/android/server/BatteryService.java",
      "        traceBegin(\"HealthInfoUpdate\");\n",
      "        traceBegin(\"HealthInfoUpdate\");\n"
      "\n"
      "        // %s: the stock kernel reports the design capacity ten times too small\n"
      "        if (info.batteryFullChargeDesignCapacityUah > 0\n"
      "                && info.batteryFullChargeDesignCapacityUah < 1_000_000) {\n"
      "            info.batteryFullChargeDesignCapacityUah *= 10;\n"
      "        }\n" % MARK)

patch(SRC + "/packages/apps/Settings/src/com/android/settings/deviceinfo/batteryinfo/"
      "BatteryMaximumCapacityPreferenceController.java",
      "        if (maxCapacityUah > 0 && designCapacityUah > 0) {\n",
      "        // %s: the kernel's value is the nominal capacity, not a measured one\n"
      "        if (maxCapacityUah > 0 && designCapacityUah > 0\n"
      "                && maxCapacityUah != designCapacityUah) {\n" % MARK)

print("(027): " + (", ".join(done) + " patched" if done else "already"))
