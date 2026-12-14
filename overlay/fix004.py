#!/usr/bin/env python3
# fix004: do not let the ring buffer test program stop the platform BPF loader
#
# What was missing: BPF ring buffer maps (BPF_MAP_TYPE_RINGBUF) need kernel 5.8+; the
# TB310FU kernel is 4.19.
# Exact problem (run03 on the tablet, kernel log from pstore):
#   BpfLoader-rs: panicked at system/bpf/loader/bpfloader.rs:736:17:
#   Error when loading /system/etc/bpf/bpfRingbufProg.bpf: Invalid argument (os error 22)
#   init: Service bpfloader has 'reboot_on_failure' option and failed, shutting down system.
# bpfloader-rs marks bpfRingbufProg.bpf as critical, so one failed load panics the loader
# and init reboots ('bpfloader-failed'). It is only a test program: it is already skipped
# on user builds (skip_on_user), but these builds are userdebug.
# Fix: mark it non-critical. A failed load is then logged and the loader carries on.
# Tested: with the program skipped (ro.build.type=user test edit on the tablet), both BPF
# loaders finish ('NetBpfLoad: success.').
import sys

P = "/src/system/bpf/loader/bpfloader.rs"
OLD = '''        filename: "/system/etc/bpf/bpfRingbufProg.bpf",
        critical: true,'''
NEW = '''        filename: "/system/etc/bpf/bpfRingbufProg.bpf",
        // tb310fu fix004: kernel 4.19 has no ringbuf maps
        critical: false,'''

s = open(P).read()
if NEW in s:
    print("(004): already")
    sys.exit(0)
if s.count(OLD) != 1:
    print("!!! PATCH FAILED: (004) ringbuf entry not found exactly once")
    sys.exit(1)
open(P, "w").write(s.replace(OLD, NEW))
print("(004): bpfRingbufProg.bpf -> non-critical")
