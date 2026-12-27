# Changelog

Every LineageOS build that boots on the tablet (Lenovo Tab M9, TB310FU), newest first. Build
numbers are the build runs (run01, run02, ...); runs that did not boot are listed under the build
that fixed them.

## 2026-12-26 build18 (vanilla: run17, GApps: run18)

First release: LineageOS 24.0 (Android 17), security patch 2026-12-01.

- First device tree: system-only `lineage_tb310fu` on the GSI base, Wi-Fi only tablet config,
  tablet features, telephony feature hidden, mt6768 CPU tuning, density 200.
- Set `BUILDING_LINEAGE_GSI` so AOSP's `aosp_system_image` (which needs AOSP Calendar, not in
  LineageOS) stays disabled; run01 stopped in Soong analysis on it.


- fix 1: `com.android.virt` APEX payload is ext4 (the kernel has no erofs), so apexd bootstrap
  no longer fails. Tested in run03.
- fix 2: blkio cgroup controller is optional (the kernel has none), so cgroup setup and
  service start no longer fail. Tested in run03.
- fix 3: the network BPF loader and netd only warn about the old kernel instead of stopping the
  boot. Tested in run03.
- fix 4: the platform BPF loader no longer panics on the ring buffer test program (needs kernel
  5.8+). Tested in run04.
- fix 5: netd's traffic stats BPF programs load on kernel 4.19 again, so the netd self-test no
  longer aborts. Tested in run04: the boot reaches the LineageOS boot animation.
- fix 6: system_server only starts the local network access listener when its BPF ring buffer
  exists, so it no longer aborts on kernel 4.19. Tested in run05.
- fix 7: the loopback access metrics poller opens its BPF ring buffer without aborting, so
  system_server no longer aborts on kernel 4.19. Tested in run06: first full boot, to the setup
  wizard.
- fix 8: processes started with posix_spawn and POSIX_SPAWN_CLOEXEC_DEFAULT work on kernels
  without close_range, so tethering starts dnsmasq and the Wi-Fi hotspot stays on. Tested in
  run07 (hotspot) and later by hand (USB tethering).
- fix 9: the Bluetooth audio profiles (A2DP, AVRCP, HFP) and the other stock profiles are
  declared, so Bluetooth headphones and speakers can connect. Tested in run07: the profiles
  start. Sound over Bluetooth also needed fix 12.
- fix 10: the default device name (Settings > About, Bluetooth name) is "Lenovo Tab M9". The
  model number stays TB310FU. Had no effect in run07, see fix 11.
- fix 11: corrects fix 10. The name overlay is now built into the product partition (it was
  built for vendor, which is not flashed), and the Bluetooth name is set from a prop file so
  the space in "Lenovo Tab M9" is kept. Tested in run08.
- fix 12: Bluetooth headphones and speakers play the sound. The Bluetooth stack now talks to
  MediaTek's vendor Bluetooth audio HAL, through LineageOS's MediaTek adapter, instead of the
  AOSP one the vendor audio output does not listen to. Tested in run09.
- fix 13: the setup wizard's welcome title ("Welcome to LineageOS") no longer breaks mid-word
  in portrait. The wide welcome layout, with the title beside the buttons, is only used from
  840dp wide (landscape). Tested in run11.
- fix 14: MP3s play to the end. Music stopped about a second in because MediaTek's MP3
  decoder, which the vendor ranks first, runs in a vendor service that its seccomp filter kills
  under Android 17. Android's own MP3 decoder is now ranked first. Tested in run11.
- fix 15: wired headphones are detected. The jack is reported as an input device (ACCDET),
  and Android now listens to it instead of a switch node the kernel does not have. Tested in
  run11.
- fix 16: the model is "Lenovo Tab M9" too, so the name shows everywhere (Settings > About,
  USB, other devices), as on stock. The model number TB310FU stays in the codename and vendor
  props. Tested in run13.
- fix 17: the tablet no longer claims a compass. It has no magnetometer, but AOSP's generic
  tablet feature list declared one. Tested in run13.
- fix 18: Bluetooth audio no longer goes silent when two Bluetooth audio devices connect at
  about the same time. The Bluetooth stack ignored a failed re-open of the audio channel, kept
  the device as connected and never answered the start request. Tested in run13.
- fix 19: the GSI USB test app ("UsbDisableDebugger", a Google tool that can turn USB data
  off) is no longer installed. Tested in run13.
- fix 20: auto-brightness is back, with stock's brightness curve and light zones, and unplugging
  the charger turns the screen on, as on stock. Tested in run13.
- fix 21: no Phone, Messages or SIM toolkit apps on this Wi-Fi only tablet. Checked in run14.
- fix 22: Settings > Battery > Charging control works: a charge limit (60 to 100 %) and the Auto and Custom schedules, through the MediaTek kernel charging switch. In run14 it used Lenovo's battery_protected switch, which also cut USB data until a replug, and limits below 70 % closed the page; both fixed. Tested in run16.
- fix 23: double tap to wake (Settings > Display > Tap to wake), as on stock. Checked in run14.
- fix 24: the touch controller is told the screen rotation, as on stock (edge and palm rejection in landscape). Checked in run14.
- fix 25: five power button presses no longer start Emergency SOS; the tablet cannot call. Off on stock too. Checked in run14.
- fix 26: landscape is the default orientation (boot animation, setup, rotation lock), with the front camera on top. Boot animation checked in run14, the fresh install default in run18.
- fix 27: Battery information shows the right design capacity (5100 mAh, was 510), and no made-up maximum capacity (was 1000 %). Tested in run16.
- fix 28: a USB cable that is not detected at boot (no charging, no PC connection until a replug) is now recovered automatically. Tested in run16.
- fix 29: Widevine L1 (was L3), by reporting the device name as TB310FU like stock, so the stock TEE installs the factory Widevine key. Tested in run18. HD in streaming apps also depends on each app.
- fix 30 (GApps variant): Google Play services is installed as a normal app. MindTheGapps ships it in an erofs APEX, which the kernel cannot mount, so the Google setup got stuck after the PIN page or at "Getting your tablet ready...". Offline setup and signing in to Google both tested in run18.
