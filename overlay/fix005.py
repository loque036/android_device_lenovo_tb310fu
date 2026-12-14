#!/usr/bin/env python3
# fix005: load netd's traffic stats BPF programs on kernel 4.19 again
#
# What was missing: netd.c defines its cgroup ingress/egress stats programs once per
# kernel range and Android API range. The 4.19 variants stop at API 25Q2, and every newer
# variant needs kernel 5.4+, so on Android 17 (26Q2) nothing is loaded for 4.19.
# Exact problem (run03 + fix004 tested on the tablet, logcat from pstore):
#   NetdUpdatable: libnetd_updatable_init: Failed: Failed to get program from
#     /sys/fs/bpf/netd_shared/prog_netd_egress_stats: No such file or directory
#   libc: Fatal signal 6 (SIGABRT) ... (netd), Cmdline: /system/bin/netd oneshot
#   init: Service netd1shot has 'reboot_on_failure' option and failed, shutting down system.
# Fix: extend the 4.19-5.4 variants of ingress/stats and egress/stats to MAXAPI. They are
# the same programs Android 15/16 loaded on 4.19. netd@funcs.c is a symlink to netd.c.
import sys

BASE = "/src/packages/modules/Connectivity/bpf/progs/"
FILES = ["netd.c", "netd@funcs.c"]
PAIRS = [
    ("DEFINE_NETD_BPF_PROG_RANGES(ingress, stats, 4_19, 5_4, T, 25Q2)",
     "DEFINE_NETD_BPF_PROG_RANGES(ingress, stats, 4_19, 5_4, T, MAXAPI)  // tb310fu fix005"),
    ("DEFINE_NETD_BPF_PROG_RANGES(egress, stats, 4_19, 5_4, T, 25Q2)",
     "DEFINE_NETD_BPF_PROG_RANGES(egress, stats, 4_19, 5_4, T, MAXAPI)  // tb310fu fix005"),
]

changed = False
for name in FILES:
    path = BASE + name
    s = open(path).read()
    for old, new in PAIRS:
        if new in s:
            continue
        if s.count(old) != 1:
            print("!!! PATCH FAILED: (005) %s: '%s' not found exactly once" % (name, old))
            sys.exit(1)
        s = s.replace(old, new)
        changed = True
    open(path, "w").write(s)
print("(005): netd 4.19 stats programs -> MAXAPI" if changed else "(005): already")
