# Fixes

Numbered, idempotent changes to the LineageOS tree (`overlay/fixNNN.py`), applied by
`scripts/tb310fu-los24-local.sh` before every build. Fixes marked "device tree" are changes in
`device/tb310fu/` instead of a script.

| Fix | What | Why | Result |
|---|---|---|---|
| 1 | Build the `com.android.virt` APEX with an ext4 payload instead of erofs | The 4.19 kernel has no erofs; `apexd --bootstrap` failed to mount the APEX ("No such device") and init rebooted (`bootstrap-apexd-failed`) | ✅ run03: apexd bootstrap passes |
| 2 | Mark the blkio cgroup controller optional | The 4.19 kernel has no blkio controller; Android 17 stops cgroup setup at the first failing controller, so no service could start | ✅ run03: cgroups set up, services start |
| 3 | Let NetBpfLoad and netd continue on kernels older than 5.4/5.10 | Android 17 refuses kernels below 5.4 by policy ("Android 25Q2 requires kernel 5.4."), and init rebooted (`bpfloader-failed`) | ✅ run03: NetBpfLoad passes |
| 4 | Make the ring buffer test program non-critical in the platform BPF loader | BPF ring buffers need kernel 5.8+; bpfloader-rs panicked on `bpfRingbufProg.bpf` and init rebooted (`bpfloader-failed`) | ✅ run04: both BPF loaders finish |
| 5 | Load netd's 4.19 traffic stats BPF programs on Android 17 | The 4.19 variants of the ingress/egress stats programs stop at API 25Q2, so nothing loaded and `netd oneshot` aborted (`netd1shot-fail`) | ✅ run04: netd starts, the boot animation shows |
| 6 | Only start the local network access listener when its BPF ring buffer exists | ConnectivityService opens the `local_net_note_op` ring buffer with a constructor that aborts on error; 4.19 has no ring buffers, so system_server aborted every ~5 s on the boot animation | ✅ run05: system_server gets past it (Wi-Fi and system UI start) |
| 7 | Open the loopback access ring buffer without aborting | Android 17's `LoopbackEventHandler` opens `loopback_access` with the same aborting constructor; system_server aborted right after fix 6's listener | ✅ run06: boot completes in ~100 s and reaches the setup wizard |
| 8 | Fall back when `close_range()` is missing in bionic's `posix_spawn` | `POSIX_SPAWN_CLOEXEC_DEFAULT` uses `close_range` (kernel 5.9+), so on 4.19 the child exits before exec. netd starts `dnsmasq` this way: tethering failed with "Failed to send update command to dnsmasq (Broken pipe)" and the Wi-Fi hotspot switched itself off right away; USB tethering uses the same path | ✅ run07: the hotspot stays on and dnsmasq runs; USB tethering not tested yet |
| 9 | Declare the Bluetooth profiles (device tree: `bluetooth.profile.*.enabled` in `device.mk`) | Android 13+ only starts the profiles a device declares; the Android 12 vendor declares none, so A2DP, AVRCP and HFP were off: phones paired, but headphones and speakers failed to connect. Same list as the stock Android 13 product | ✅ run07: A2DP, AVRCP and HEADSET start; connecting headphones not tested yet |
| 10 | Show "Lenovo Tab M9" as the device name (device tree: SettingsProvider overlay and `bluetooth.device.default_name`) | Settings > About and the Bluetooth name showed the model number "TB310FU"; stock shows the marketing name. `ro.product.model` stays TB310FU, the real model number | ❌ run07: no effect, corrected by fix 11 |
| 11 | Correct fix 10 (device tree: `PRODUCT_PACKAGE_OVERLAYS` and a `product.prop`) | `DEVICE_PACKAGE_OVERLAYS` builds a vendor overlay, and only the system image is flashed, so the name overlay never reached the tablet. Make also splits `PRODUCT_PRODUCT_PROPERTIES` on spaces, so the Bluetooth name became "Lenovo". Use a product overlay, and set `bluetooth.device.default_name` in a prop file | ⏳ in build 8, not tested yet |
