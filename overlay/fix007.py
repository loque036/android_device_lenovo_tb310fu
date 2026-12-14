#!/usr/bin/env python3
# fix007: don't abort system_server when the loopback access ring buffer is missing
#
# What was missing: LoopbackEventHandler (Android 17 loopback usage metrics) opens
# map_netd_loopback_access_ringbuf with the BpfRingbuf constructor that aborts on error.
# Ring buffer maps need kernel 5.8+, so on 4.19 the map is never created.
# Exact problem (run05 on the tablet, after fix006 got system_server further):
#   LoopbackEventHandler: BpfRingbuf init failed: failed to retrieve ringbuffer at
#     /sys/fs/bpf/netd_shared/map_netd_loopback_access_ringbuf: No such file or directory
#   libc: Fatal signal 6 (SIGABRT) ... (system_server)
# Fix: open the ring buffer with BpfRingbuf::Create, which returns an error instead of
# aborting, and return no poller on failure. Start() and Stop() already handle a missing
# poller, so loopback metrics are simply off on this kernel.
import sys

PATH = "/src/packages/modules/Connectivity/service/native/libs/libeventpolling/LoopbackEventHandler.cpp"
OLD = """        auto rb = std::make_unique<BpfRingbuf<LoopbackAccessEvent>>(
            LOOPBACK_ACCESS_RINGBUF_NETD_PATH);
"""
NEW = """        // tb310fu fix007: kernel 4.19 has no ring buffer maps; don't abort on it.
        auto rbResult = BpfRingbuf<LoopbackAccessEvent>::Create(
            LOOPBACK_ACCESS_RINGBUF_NETD_PATH);
        if (!rbResult.ok()) {
            ALOGE("Loopback access ring buffer unavailable: %s",
                  rbResult.error().message().c_str());
            return nullptr;
        }
        auto rb = std::move(rbResult.value());
"""

s = open(PATH).read()
if NEW in s:
    print("(007): already")
    sys.exit(0)
if s.count(OLD) != 1:
    print("!!! PATCH FAILED: (007) LoopbackEventHandler ring buffer construction not found exactly once")
    sys.exit(1)
open(PATH, "w").write(s.replace(OLD, NEW))
print("(007): LoopbackEventHandler -> BpfRingbuf::Create, no abort")
