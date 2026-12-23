#!/usr/bin/env python3
# fix022: battery charging control (Settings > Battery > Charging control)
#
# What was wrong: LineageOS's Charging control needs the vendor.lineage.health HAL, which a
# system-only build cannot add (it would live on the stock vendor partition). Without it the
# feature is hidden ("Lineage Health HAL not found"), so the tablet always charges to 100 %.
#
# Fix:
#  1. lineage-sdk: when no HAL is declared, ChargingControlController uses SysfsChargingControl
#     (overlay/fix022/), an in-process IChargingControl that toggles MediaTek's charging switch,
#     /proc/mtk_battery_cmd/current_cmd (TOGGLE mode). Tested from OrangeFox: "0 1" takes the
#     battery current to about 0 with USB power and data still up, "0 0" charges again.
#     The first version (build 14) used Lenovo's battery_protected; in Android that one also cut
#     USB data until the cable was replugged (see SysfsChargingControl.java).
#  2. LineageParts: the charge limit slider starts at 60 % instead of 70 %.
#  3. lineage-sdk: the settings store only accepted limits of 70-100, so saving a lower one from the
#     slider threw IllegalArgumentException and closed the page (build 14). Accept 60-100.
#  The switch's owner and SELinux rules are in the device tree (init/init.tb310fu.rc,
#  sepolicy/private).
import os, shutil, sys

MARK = "tb310fu fix022"
SRC = "/src"
HERE = os.path.dirname(os.path.abspath(__file__))
done = []

def patch(path, old, new, check):
    s = open(path).read()
    if check in s:
        return
    n = s.count(old)
    if n != 1:
        sys.exit("!!! PATCH FAILED: (022) %d matches in %s" % (n, path))
    open(path, "w").write(s.replace(old, new))
    done.append(os.path.basename(path))

def cleanup(path, old, new):
    # undo or update what the build 14 version of this script left in the tree
    s = open(path).read()
    if old in s:
        open(path, "w").write(s.replace(old, new))
        done.append(os.path.basename(path) + " (old version)")

H = SRC + "/lineage-sdk/lineage/lib/main/java/org/lineageos/platform/internal/health/"

# 1a. the fallback class
dst = H + "SysfsChargingControl.java"
src = os.path.join(HERE, "fix022", "SysfsChargingControl.java")
if not os.path.exists(dst) or open(dst).read() != open(src).read():
    shutil.copyfile(src, dst)
    done.append("SysfsChargingControl.java")

# 1b. use it when the HAL is missing
cleanup(H + "ChargingControlController.java",
        "        // kernel charge protection switch (SysfsChargingControl)\n",
        "        // kernel's charging switch (SysfsChargingControl)\n")
patch(H + "ChargingControlController.java",
      "        mChargingControl = IChargingControl.Stub.asInterface(\n"
      "                ServiceManager.waitForDeclaredService(\n"
      "                        IChargingControl.DESCRIPTOR + \"/default\"));\n",
      "        // %s: no Lineage Health HAL on this system-only build, so fall back to the\n"
      "        // kernel's charging switch (SysfsChargingControl)\n"
      "        IChargingControl chargingControl = IChargingControl.Stub.asInterface(\n"
      "                ServiceManager.waitForDeclaredService(\n"
      "                        IChargingControl.DESCRIPTOR + \"/default\"));\n"
      "        if (chargingControl == null) {\n"
      "            chargingControl = SysfsChargingControl.create();\n"
      "        }\n"
      "        mChargingControl = chargingControl;\n" % MARK,
      MARK)

cleanup(SRC + "/system/core/rootdir/ueventd.rc",
        "\n# %s: Lenovo kernel charge protection switch, written by system_server\n"
        "/sys/devices/platform/battery battery_protected 0664 system system\n" % MARK, "")

# 2. charge limit slider from 60 %
P = SRC + "/packages/apps/LineageParts/src/org/lineageos/lineageparts/health/ChargingLimitPreference.java"
cleanup(P, "(60); // %s: the kernel protection band tops out at 60 %%\n" % MARK,
        "(60); // %s\n" % MARK)
patch(P,
      "        mSlider.setValueFrom(70);\n",
      "        mSlider.setValueFrom(60); // %s\n" % MARK,
      MARK)

# 3. let the settings store accept what the slider offers
patch(SRC + "/lineage-sdk/sdk/src/java/lineageos/providers/LineageSettings.java",
      "        public static final Validator CHARGING_CONTROL_LIMIT_VALIDATOR =\n"
      "                new InclusiveIntegerRangeValidator(70, 100);\n",
      "        public static final Validator CHARGING_CONTROL_LIMIT_VALIDATOR =\n"
      "                new InclusiveIntegerRangeValidator(60, 100); // %s\n" % MARK,
      MARK)

print("(022): " + (", ".join(done) + " patched" if done else "already"))
