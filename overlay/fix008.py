#!/usr/bin/env python3
# fix008: posix_spawn with POSIX_SPAWN_CLOEXEC_DEFAULT on kernels without close_range
#
# What was missing: bionic implements POSIX_SPAWN_CLOEXEC_DEFAULT with
# close_range(3, ~0U, CLOSE_RANGE_CLOEXEC). close_range needs kernel 5.9+ (the CLOEXEC flag
# 5.11+), so on 4.19 the call fails and the spawned child exits with status 127 before exec.
# netd starts dnsmasq this way, so tethering never gets its DNS/DHCP helper.
# Exact problem (run06 on the tablet, Wi-Fi hotspot and USB tethering):
#   netd: tetherStartWithConfiguration(TetherConfigParcel{usingLegacyDnsProxy: true, ...})
#   netd: Failed to send update command to dnsmasq (Broken pipe)
#   Tethering: ERROR setting DNS forwarders failed ... Remote I/O error (code 121)
#   -> tethering stops and the hotspot turns itself off again right away
# Fix: when close_range is missing (ENOSYS) or lacks CLOSE_RANGE_CLOEXEC (EINVAL), mark the
# fds close-on-exec one by one, up to RLIMIT_NOFILE. Newer kernels keep the stock path.
import sys

PATH = "/src/bionic/libc/bionic/spawn.cpp"
OLD = """    if (close_range(3, ~0U, CLOSE_RANGE_CLOEXEC)) _exit(127);
"""
NEW = """    if (close_range(3, ~0U, CLOSE_RANGE_CLOEXEC)) {
      // tb310fu fix008: kernel 4.19 has no close_range (5.9+, CLOEXEC flag 5.11+).
      // Fall back to marking the fds close-on-exec one at a time.
      if (errno != ENOSYS && errno != EINVAL) _exit(127);
      struct rlimit rl;
      int max_fd = 65536;
      if (getrlimit(RLIMIT_NOFILE, &rl) == 0 && rl.rlim_cur != RLIM_INFINITY &&
          rl.rlim_cur < 1048576) {
        max_fd = static_cast<int>(rl.rlim_cur);
      }
      for (int fd = 3; fd < max_fd; ++fd) {
        int fd_flags = fcntl(fd, F_GETFD);
        if (fd_flags != -1 && (fd_flags & FD_CLOEXEC) == 0) {
          if (fcntl(fd, F_SETFD, fd_flags | FD_CLOEXEC) == -1) _exit(127);
        }
      }
    }
"""

s = open(PATH).read()
if NEW in s:
    print("(008): already")
    sys.exit(0)
if s.count(OLD) != 1:
    print("!!! PATCH FAILED: (008) spawn.cpp close_range call not found exactly once")
    sys.exit(1)
open(PATH, "w").write(s.replace(OLD, NEW))
print("(008): posix_spawn CLOEXEC_DEFAULT -> fallback without close_range")
