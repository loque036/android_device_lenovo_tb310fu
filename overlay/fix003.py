#!/usr/bin/env python3
# fix003: let the network BPF loader and netd run on kernel 4.19
#
# What was missing: Android 17's Connectivity module refuses kernels older than 5.4/5.10
# by policy. The TB310FU only has Lenovo's 4.19 kernel (no source released).
# Exact problem (run02 + fix001/fix002 tested on the tablet, kernel log):
#   NetBpfLoad: Android 25Q2 requires kernel 5.4.
#   init: Service 'bpfloader' (pid 819) exited with status 6
#   reboot: Restarting system with command 'bpfloader-failed'
# netd's BpfHandler has the same gate ("25Q2+ platform with kernel version < 5.4.0 is
# unsupported"). Both files still keep their per-feature kernel checks (programs and maps
# declare their own minimum kernel and are skipped when it is too old, and the 4.19 code
# paths are still there), so only the release-wide gates are turned into warnings here.
import sys

TAG = "(003)"
EDITS = [
    ("/src/packages/modules/Connectivity/bpf/loader/NetBpfLoad.cpp", [
        ('''        ALOGE("Android 25Q2 requires kernel 5.4.");
        return 6;''',
         '''        ALOGW("Android 25Q2 requires kernel 5.4 (tb310fu fix003: continuing).");'''),
        ('''        ALOGE("Android 25Q4 requires kernel 5.10.");
        return 7;''',
         '''        ALOGW("Android 25Q4 requires kernel 5.10 (tb310fu fix003: continuing).");'''),
        ('''        ALOGE("Android 26Q4 requires kernel 5.15.");
        return 7;''',
         '''        ALOGW("Android 26Q4 requires kernel 5.15 (tb310fu fix003: continuing).");'''),
    ]),
    ("/src/packages/modules/Connectivity/bpf/netd/BpfHandler.cpp", [
        ('''        return Error() << "25Q2+ platform with kernel version < 5.4.0 is unsupported";''',
         '''        ALOGW("25Q2+ platform with kernel version < 5.4.0 is unsupported (tb310fu fix003: continuing)");'''),
    ]),
]

for path, pairs in EDITS:
    s = open(path, encoding="utf-8").read()
    n = s
    for old, new in pairs:
        if new in n:
            continue
        if n.count(old) != 1:
            print(f"!!! PATCH FAILED: {TAG} expected text not found exactly once in {path}:\n{old}")
            sys.exit(1)
        n = n.replace(old, new)
    if n == s:
        print(f"{TAG}: already {path}")
    else:
        open(path, "w", encoding="utf-8").write(n)
        print(f"{TAG}: patched {path}")
