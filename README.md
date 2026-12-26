# LineageOS 24.2 for the Lenovo Tab M9 (TB310FU)

![LineageOS](https://img.shields.io/badge/LineageOS-24.2_(Android_17)-167C80)
![Status](https://img.shields.io/badge/status-in_development-orange)
![Latest build](https://img.shields.io/badge/latest_build-none_yet-lightgrey)
![License](https://img.shields.io/badge/license-Apache_2.0-blue)

Unofficial **LineageOS 24.2** (Android 17) for the **Lenovo Tab M9, Wi-Fi (TB310FU, board
`t6100a_wifi`, MediaTek MT8786 / mt6768)**, built as a real tablet ROM: Wi-Fi only, tablet
features, portrait, density 200.

The recovery is OrangeFox, from the companion repository
[android_device_lenovo_tb310fu-ofox](https://github.com/loque036/android_device_lenovo_tb310fu-ofox).

> **Made by an AI.** The device tree, build scripts and docs in this repository were written by
> **Claude** (Anthropic's AI model, working through Claude Code). [@loque036](https://github.com/loque036)
> owns the project and the tablet, decides what to work on and tests the builds on the device.
> Review it before you rely on it, as you would any other unofficial ROM.

## How it is built

Only the **system image** is built. `system_ext` and `product` live inside it, and it is ext4
(the stock 4.19 kernel has no erofs), like a GSI. Everything else stays stock on the tablet:

| Part | Source |
|---|---|
| system (+ system_ext, product) | this tree: `lineage_tb310fu` |
| vendor, odm, kernel, TEE, firmware | Lenovo stock (Android 12, VNDK 31) |
| boot (recovery-as-boot) | OrangeFox from the companion repository |

The product builds on LineageOS's GSI base (`device/generic/common/gsi_arm64.mk`, which brings
the VNDK 31 APEX the Android 12 vendor needs) plus LineageOS's Wi-Fi only tablet config
(`common_full_tablet_wifionly.mk`). On top of that the device tree adds what makes it this tablet:
tablet features, the stock vendor's telephony feature hidden (it declares GSM on a Wi-Fi only
device), mt6768 CPU tuning and density 200. The stock vendor's own display and power overlays
keep applying.

Keeping the stock vendor and boot means decryption, the TEE and the recovery keep working exactly
as tested, and going back only takes reflashing a system image.

## The device

| | |
|---|---|
| Model | Lenovo Tab M9 Wi-Fi, TB310FU (board `t6100a_wifi`) |
| SoC | MediaTek MT8786 (platform `mt6768`), 2× A75 + 6× A55, about 3 GB RAM |
| Screen | 800×1340, native portrait, density 200 |
| Launched with | Android 12 (API 31); stock kernel 4.19.191 (no erofs) |
| Partitions | Virtual A/B with dynamic partitions (`super`, 8 GiB); no recovery partition |
| Encryption | FBE v2 + metadata encryption; Microtrust "beanpod" TEE |

## Status

Bring-up in progress: the system image builds, and each boot gets further. The stock 4.19
kernel is older than Android 17 expects, so the fixes so far teach the system to live with it.

| | |
|---|---|
| Builds | ✅ run02 to run13 build |
| Boots | ✅ run06 to run13 boot to the setup wizard (Wi-Fi on, /data encrypted); device testing in progress |
| GApps | planned: built in (MindTheGapps) for the release builds, alongside a vanilla variant |

What works on run07 to run13, tested on the tablet:

| Area | State |
|---|---|
| Boot, setup wizard, launcher | ✅ boots in about 100 s |
| Display, touch, GPU (Mali-G52) | ✅ |
| Wi-Fi | ✅ connects, scans |
| Bluetooth | ✅ phones pair; headphones and speakers play the sound, also right after pairing; headset buttons work (fix 12, run09, run11). Two devices reconnecting at once could leave the audio silent; fixed by fix 18 (run13) |
| Wi-Fi hotspot | ✅ stays on, other devices connect (fix 8) |
| Bluetooth calls | ✅ call audio and mic over the headset, wideband (mSBC). Telegram starts calls on the speaker on this tablet; pick the headset in the call screen |
| USB OTG | ✅ a PS4 controller works |
| USB tethering | ✅ works (fix 8) |
| Cameras | ✅ both work with Aperture; picture quality is fine for the hardware |
| Device name | ✅ "Lenovo Tab M9" as the device name, Bluetooth name and model (fixes 11 and 16) |
| Sensors | ✅ accelerometer, light, orientation; auto-brightness (fix 20, run13) |
| Audio | ✅ speaker, music playback (fix 14), headphone jack (fix 15) |
| Encryption | ✅ FBE + metadata encryption; SELinux enforcing |
| USB file transfer (MTP) | ✅ the tablet offers MTP |
| Deep sleep | ✅ overnight idle (Wi-Fi on): 10 h screen off, deep sleep 99 %, about 0.1 % battery per hour |

Fixes so far (details in [docs/FIXES.md](docs/FIXES.md)):

- ✅ fix 1: APEX bootstrap (no erofs in the kernel)
- ✅ fix 2: cgroup setup (no blkio in the kernel)
- ✅ fix 3: network BPF loader kernel-version gate
- ✅ fix 4: platform BPF loader (no ring buffers in the kernel)
- ✅ fix 5: netd traffic stats on kernel 4.19
- ✅ fix 6: system_server local network access listener (no ring buffers in the kernel)
- ✅ fix 7: system_server loopback access metrics (no ring buffers in the kernel)
- ✅ fix 8: Wi-Fi hotspot and USB tethering (no close_range in the kernel)
- ✅ fix 9: Bluetooth audio (A2DP, AVRCP, HFP profiles declared)
- ❌ fix 10: "Lenovo Tab M9" as the device name (no effect, see fix 11)
- ✅ fix 11: "Lenovo Tab M9" as the device name, corrected
- ✅ fix 12: Bluetooth audio through the MediaTek vendor HAL
- ✅ fix 13: setup wizard welcome title no longer breaks mid-word in portrait
- ✅ fix 14: MP3 playback no longer stops after a second
- ✅ fix 15: headphone jack detection
- ✅ fix 16: "Lenovo Tab M9" as the model too
- ✅ fix 17: no compass declared (there is none)
- ✅ fix 18: Bluetooth audio no longer goes silent when two audio devices connect at once
- ✅ fix 19: no GSI USB test app in the app drawer
- ✅ fix 20: auto-brightness and the stock brightness curve
- ✅ fix 21: no Phone, Messages or SIM toolkit apps
- ✅ fix 22: battery charging control (charge limit, like stock's battery protection)
- ✅ fix 23: double tap to wake
- ✅ fix 24: the touchscreen knows the screen rotation, as on stock
- ✅ fix 25: no Emergency SOS gesture (no calls on this tablet)
- ✅ fix 26: landscape by default
- ✅ fix 27: right battery capacity in Battery information
- ✅ fix 28: USB cable not detected at some boots, recovered without a replug
- ✅ fix 29: Widevine L1
- ⏳ fix 30: Google Play services in the GApps variant (no erofs in the kernel); offline setup tested, Google sign-in not yet
<!-- fixes -->

## Repository layout

| Path | What |
|---|---|
| `device/tb310fu/` | the device tree, copied to `device/lenovo/tb310fu` |
| `local_manifests/tb310fu.xml` | extra projects: `hardware/mediatek`, `device/mediatek/sepolicy_vndr` |
| `scripts/` | sync, local-fix and build scripts (run in a Docker container) |
| `overlay/fixNNN.py` | numbered, idempotent fixes to the LineageOS tree, listed in [docs/FIXES.md](docs/FIXES.md) |

## Building

In a `lineage-24.2` checkout, with the local manifest synced:

```bash
mkdir -p device/lenovo && cp -r <this repo>/device/tb310fu device/lenovo/tb310fu
source build/envsetup.sh
breakfast tb310fu userdebug
m systemimage
```

The scripts in `scripts/` do the same inside a container, with the tree at `/src` and this
repository at `/jobs/tb310fu/los`.

## Flashing

Not ready yet. The steps will be written here once a build has been tested on the tablet.

## Credits

- The LineageOS Project and AOSP
- Lenovo and MediaTek for the stock vendor
- The OrangeFox Recovery Project

## License

Apache 2.0, see [LICENSE](LICENSE).
