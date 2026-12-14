#!/usr/bin/env python3
# fix001: build the com.android.virt APEX with an ext4 payload instead of erofs
#
# What was missing: the TB310FU kernel (4.19) has no erofs support (/proc/filesystems lists
# only ext4 and f2fs).
# Exact problem (run02 on the tablet): init rebooted with 'bootloader,bootstrap-apexd-failed'.
# Running `apexd --bootstrap` from the flashed system in a chroot showed:
#   "Mounting failed for package /system/apex/com.android.virt.apex: No such device"
# In Android 17, com.android.virt is a bootstrap APEX, and it is the only APEX whose
# payload is erofs (packages/modules/Virtualization/apex/Android.bp sets
# payload_fs_type: "erofs"); the other 43 use the product default, ext4.
# Fix: switch that APEX to payload_fs_type "ext4" and drop its erofs-only options.
import sys

P = "/src/packages/modules/Virtualization/apex/Android.bp"
TAG = "(001)"
OLD = '''    payload_fs_type: "erofs",
    erofs: {
        pcluster_size: 32768,
    },
'''
NEW = '''    // tb310fu fix001: kernel 4.19 has no erofs
    payload_fs_type: "ext4",
'''

s = open(P, encoding="utf-8").read()
if NEW in s:
    print(f"{TAG}: already")
    sys.exit(0)
if s.count(OLD) != 1:
    print(f"!!! PATCH FAILED: {TAG} erofs block not found exactly once in {P}")
    sys.exit(1)
open(P, "w", encoding="utf-8").write(s.replace(OLD, NEW))
print(f"{TAG}: com.android.virt payload -> ext4")
