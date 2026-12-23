#!/usr/bin/env python3
# fix028: USB cable sometimes not detected (no charging, no PC connection) until a replug
#
# What was wrong: at some boots the tablet ignored a plugged in cable, for more than half an hour.
# The stock charger driver (sc89890h) logged this every 1.5 s, awake or not:
#   sc89890h-charger 5-006a: [0b]: 0x0, [0c]: 0x0, [11]: 0x96, [13]: 0x8
#   sc89890h-charger 5-006a: no type detected!!! retry later.
# The charger chip sees 5 V but does not accept the input, and has lost its input voltage limit
# (REG0D is back at 0x12). The state can be made on purpose from OrangeFox by switching the chip's
# high impedance mode on and off. There, waiting did not help, and writing REG0D=0x96 (the value
# the driver uses) until the input was accepted brought USB back in 1-2 s, five times out of five.
#
# Fix: UsbPortManager tells UsbInputRecovery (overlay/fix028/) about cables; it checks the chip 3 s
# later and does the same when it is stuck. The nodes' owner and SELinux rules are in the device
# tree (init/init.tb310fu.rc, sepolicy/private).
import os, shutil, sys

MARK = "tb310fu fix028"
SRC = "/src"
HERE = os.path.dirname(os.path.abspath(__file__))
U = SRC + "/frameworks/base/services/usb/java/com/android/server/usb/"
done = []

dst, src = U + "UsbInputRecovery.java", os.path.join(HERE, "fix028", "UsbInputRecovery.java")
if not os.path.exists(dst) or open(dst).read() != open(src).read():
    shutil.copyfile(src, dst)
    done.append("UsbInputRecovery.java")

path = U + "UsbPortManager.java"
s = open(path).read()
if MARK not in s:
    for old, new in (
        ("    private final Context mContext;\n",
         "    private final Context mContext;\n"
         "    private final UsbInputRecovery mInputRecovery; // %s\n" % MARK),
        ("        mContext = context;\n",
         "        mContext = context;\n"
         "        mInputRecovery = new UsbInputRecovery(context);\n"),
        ("    private void handlePortLocked(PortInfo portInfo, IndentingPrintWriter pw) {\n",
         "    private void handlePortLocked(PortInfo portInfo, IndentingPrintWriter pw) {\n"
         "        // %s: the charger chip may not have accepted the cable\n"
         "        mInputRecovery.onPortChanged(portInfo.mUsbPortStatus != null\n"
         "                && portInfo.mUsbPortStatus.isConnected()\n"
         "                && portInfo.mUsbPortStatus.getCurrentPowerRole()\n"
         "                        == UsbPortStatus.POWER_ROLE_SINK);\n" % MARK)):
        n = s.count(old)
        if n != 1:
            sys.exit("!!! PATCH FAILED: (028) %d matches in %s" % (n, path))
        s = s.replace(old, new)
    open(path, "w").write(s)
    done.append("UsbPortManager.java")

print("(028): " + (", ".join(done) + " patched" if done else "already"))
