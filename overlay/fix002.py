#!/usr/bin/env python3
# fix002: make the blkio cgroup controller optional
#
# What was missing: the TB310FU kernel (4.19) has no blkio cgroup controller
# (/proc/cgroups lists cpuset, cpu, cpuacct, schedtune, memory and freezer only).
# Exact problem (run02, kernel log with printk.devkmsg=on):
#   libprocessgroup: Failed to mount controller blkio: No such file or directory
#   init: Command 'SetupCgroups' ... failed: Failed to setup cgroups
#   libprocessgroup: Failed to make and chown /sys/fs/cgroup/system/uid_0
#   init: ... createProcessGroup(0, 361, 0) failed for service 'apexd-bootstrap'
# Android 17 stops cgroup setup at the first controller that fails, so no service
# (ueventd, apexd-bootstrap, ...) can start and init reboots ('bootstrap-apexd-failed').
# Fix: mark blkio "Optional": true in the system cgroups.json, the same way the stock
# vendor already marks schedtune.
import sys

P = "/src/system/core/libprocessgroup/profiles/cgroups.json"
TAG = "(002)"
OLD = '''      "Controller": "blkio",
      "Path": "/dev/blkio",
'''
NEW = '''      "Controller": "blkio",
      "Path": "/dev/blkio",
      "Optional": true,
'''

s = open(P, encoding="utf-8").read()
if NEW in s:
    print(f"{TAG}: already")
    sys.exit(0)
if s.count(OLD) != 1:
    print(f"!!! PATCH FAILED: {TAG} blkio entry not found exactly once in {P}")
    sys.exit(1)
open(P, "w", encoding="utf-8").write(s.replace(OLD, NEW))
print(f"{TAG}: blkio cgroup -> Optional")
