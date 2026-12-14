#!/usr/bin/env python3
# fix006: don't start the local network access ring buffer listener on kernel 4.19
#
# What was missing: since Android 16, ConnectivityService always creates a
# LocalNetEventListener. Its native side opens the BPF ring buffer
# map_netd_local_net_note_op_ringbuf with the aborting BpfRingbuf constructor. Ring buffer
# maps need kernel 5.8+, so on 4.19 the map is never created and system_server aborts.
# Exact problem (run04 on the tablet, boot animation loops, logcat over adb):
#   LocalNetEventHandler: BpfRingbuf init failed: failed to retrieve ringbuffer at
#     /sys/fs/bpf/netd_shared/map_netd_local_net_note_op_ringbuf: No such file or directory
#   libc: Fatal signal 6 (SIGABRT) ... (system_server), every ~5 s
# Fix: only create the listener when the pinned ring buffer map exists. ConnectivityService
# already handles a null listener (the pre-Android 16 path), so local network access
# metrics are simply off on this kernel. Kernels with ring buffers keep the stock behaviour.
import sys

PATH = "/src/packages/modules/Connectivity/service/src/com/android/server/ConnectivityService.java"
OLD = """        if (mDeps.isAtLeastB()) {
            mLocalNetEventListener = mDeps.getLocalNetEventListener("""
NEW = """        // tb310fu fix006: kernel 4.19 has no ring buffer maps, and the native listener
        // aborts system_server when the map is missing.
        if (mDeps.isAtLeastB() && new java.io.File(
                "/sys/fs/bpf/netd_shared/map_netd_local_net_note_op_ringbuf").exists()) {
            mLocalNetEventListener = mDeps.getLocalNetEventListener("""

s = open(PATH).read()
if NEW in s:
    print("(006): already")
    sys.exit(0)
if s.count(OLD) != 1:
    print("!!! PATCH FAILED: (006) ConnectivityService LocalNetEventListener block not found exactly once")
    sys.exit(1)
open(PATH, "w").write(s.replace(OLD, NEW))
print("(006): LocalNetEventListener -> only when the ring buffer map exists")
