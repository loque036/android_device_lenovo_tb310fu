#!/usr/bin/env python3
# fix022: battery charging control (Settings > Battery > Charging control)
#
# What was wrong: LineageOS's Charging control needs the vendor.lineage.health HAL, which a
# system-only build cannot add (it would live on the stock vendor partition). Without it the
# feature is hidden ("Lineage Health HAL not found"), so the tablet always charges to 100 %.
# The stock Lenovo kernel has its own charge protection switch,
# /sys/devices/platform/battery/battery_protected. Tested from OrangeFox: writing 1 logs
# "charger_bpt_cap_check batt_protect_mode=1, bpt_status=1, stop charging" and the battery goes
# to Discharging; writing 0 starts charging again. On stock, Lenovo's code in system_server uses
# it, and the stock vendor SELinux policy allows system_server to write it.
#
# Fix:
#  1. lineage-sdk: when no HAL is declared, ChargingControlController uses SysfsChargingControl
#     (overlay/fix022/), an in-process IChargingControl that toggles that switch (TOGGLE mode).
#  2. ueventd.rc: the switch is root:root 0664; give it to system so system_server can write it.
#  3. LineageParts: the charge limit slider starts at 60 % instead of 70 %. The kernel's own
#     protection band tops out around 60 %, so lower limits would not hold.
#  4. lineage-sdk: the settings store only accepted limits of 70-100, so saving a lower one from the
#     slider threw IllegalArgumentException and closed the page (build 14). Accept 60-100.
#  The SELinux rule for the folder is in the device tree (sepolicy/private/system_server.te).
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

H = SRC + "/lineage-sdk/lineage/lib/main/java/org/lineageos/platform/internal/health/"

# 1a. the fallback class
dst = H + "SysfsChargingControl.java"
src = os.path.join(HERE, "fix022", "SysfsChargingControl.java")
if not os.path.exists(dst) or open(dst).read() != open(src).read():
    shutil.copyfile(src, dst)
    done.append("SysfsChargingControl.java")

# 1b. use it when the HAL is missing
patch(H + "ChargingControlController.java",
      "        mChargingControl = IChargingControl.Stub.asInterface(\n"
      "                ServiceManager.waitForDeclaredService(\n"
      "                        IChargingControl.DESCRIPTOR + \"/default\"));\n",
      "        // %s: no Lineage Health HAL on this system-only build, so fall back to the\n"
      "        // kernel charge protection switch (SysfsChargingControl)\n"
      "        IChargingControl chargingControl = IChargingControl.Stub.asInterface(\n"
      "                ServiceManager.waitForDeclaredService(\n"
      "                        IChargingControl.DESCRIPTOR + \"/default\"));\n"
      "        if (chargingControl == null) {\n"
      "            chargingControl = SysfsChargingControl.create();\n"
      "        }\n"
      "        mChargingControl = chargingControl;\n" % MARK,
      MARK)

# 2. ueventd: owner of the switch
U = SRC + "/system/core/rootdir/ueventd.rc"
s = open(U).read()
if MARK not in s:
    if not s.endswith("\n"):
        s += "\n"
    s += ("\n# %s: Lenovo kernel charge protection switch, written by system_server\n"
          "/sys/devices/platform/battery battery_protected 0664 system system\n" % MARK)
    open(U, "w").write(s)
    done.append("ueventd.rc")

# 3. charge limit slider from 60 %
patch(SRC + "/packages/apps/LineageParts/src/org/lineageos/lineageparts/health/ChargingLimitPreference.java",
      "        mSlider.setValueFrom(70);\n",
      "        mSlider.setValueFrom(60); // %s: the kernel protection band tops out at 60 %%\n" % MARK,
      MARK)

# 4. let the settings store accept what the slider offers
patch(SRC + "/lineage-sdk/sdk/src/java/lineageos/providers/LineageSettings.java",
      "        public static final Validator CHARGING_CONTROL_LIMIT_VALIDATOR =\n"
      "                new InclusiveIntegerRangeValidator(70, 100);\n",
      "        public static final Validator CHARGING_CONTROL_LIMIT_VALIDATOR =\n"
      "                new InclusiveIntegerRangeValidator(60, 100); // %s\n" % MARK,
      MARK)

print("(022): " + (", ".join(done) + " patched" if done else "already"))
