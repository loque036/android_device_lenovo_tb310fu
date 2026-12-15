#!/usr/bin/env python3
# fix012: Bluetooth audio through MediaTek's vendor Bluetooth audio HAL
#
# What was missing: the stock Android 12 vendor has two Bluetooth audio providers in its audio
# HAL process: AOSP android.hardware.bluetooth.audio@2.1 and MediaTek's
# vendor.mediatek.hardware.bluetooth.audio@2.2. Its A2DP output (audio.bluetooth.default.so)
# only links MediaTek's session library (libbluetooth_audio_session_mediatek.so). The LineageOS
# Bluetooth stack opens the AOSP provider, so the A2DP session starts in the other library and
# the audio HAL never sees it. Stock's MediaTek-patched stack uses the MediaTek provider.
# Exact problem (run07, Bluetooth headphones connected, sound still on the speaker):
#   BTAudioProviderSession: OnSessionStarted - SessionType=A2DP_SOFTWARE_ENCODING_DATAPATH
#   BTAudioHalDeviceProxy: init_session_type: device=0x80,
#       session_type=A2DP_SOFTWARE_ENCODING_DATAPATH is not ready
#   BTAudioHalDeviceProxy: wait for session type timeout
#   AS.AudioDeviceInventory: APM failed to make available A2DP device ... error=1
# Fix: run LineageOS's MediaTek HIDL->AIDL adapter (hardware/mediatek/aidl/bluetooth_audio/
# hidl_adapter) inside the Bluetooth stack. The adapter is changed to send the A2DP and
# hearing aid software sessions to MediaTek's provider too (upstream it only forwards hardware
# offload sessions and serves software ones from the AOSP AIDL provider, for devices that
# replace the vendor audio HAL). The stack uses it as its AIDL provider factory when no AIDL
# factory is declared and MediaTek's HIDL factory is. The vendor SELinux policy already lets
# the bluetooth domain find mtk_hal_bluetooth_audio_hwservice, so no new service or policy.
import os, re, shutil, sys

SRC_ADAPTER = "/src/hardware/mediatek/aidl/bluetooth_audio/hidl_adapter"
BT = "/src/packages/modules/Bluetooth"
AHI = BT + "/system/audio_hal_interface"
DST = AHI + "/aidl/mtk"
MTK_HIDL = "/src/hardware/mediatek/interfaces/hardware/bluetooth/audio"
MARK = "tb310fu fix012"
changed = []


def fail(msg):
    print("!!! PATCH FAILED: (012) " + msg)
    sys.exit(1)


def read(p):
    return open(p).read()


def write(p, s, what):
    open(p, "w").write(s)
    changed.append(what)


# 1. MediaTek HIDL interface libraries: usable from the Bluetooth APEX
for v in ("2.1", "2.2"):
    p = "%s/%s/Android.bp" % (MTK_HIDL, v)
    s = read(p)
    if MARK in s:
        continue
    if s.count("    system_ext_specific: true,\n") != 1:
        fail("system_ext_specific not found once in " + p)
    s = s.replace("    system_ext_specific: true,\n",
                  "    // %s: also linked into the com.android.bt APEX\n"
                  "    apex_available: [\n"
                  "        \"//apex_available:platform\",\n"
                  "        \"com.android.bt\",\n"
                  "    ],\n" % MARK)
    write(p, s, "mtk hidl %s apex_available" % v)

# 2. Adapter sources, copied into the Bluetooth module and adjusted
os.makedirs(DST, exist_ok=True)
for f in ("HidlToAidlMiddleware.cpp", "HidlToAidlMiddleware_2_1.h", "MTKBluetoothAudioProvider.cpp",
          "MTKBluetoothAudioProvider.h", "MTKBluetoothAudioProviderFactory.cpp",
          "MTKBluetoothAudioProviderFactory.h"):
    d = DST + "/" + f
    if not os.path.exists(d):
        shutil.copyfile(SRC_ADAPTER + "/" + f, d)
        changed.append("copy " + f)

p = DST + "/MTKBluetoothAudioProviderFactory.h"
s = read(p)
if MARK not in s:
    for old in ("#include <BluetoothAudioProviderFactory.h>\n",
                "    using BluetoothAudioProviderFactorySw =\n"
                "            ::aidl::android::hardware::bluetooth::audio::BluetoothAudioProviderFactory;\n",
                "    BluetoothAudioProviderFactorySw factory_sw;\n"):
        if s.count(old) != 1:
            fail("factory header: %r not found once" % old[:50])
        s = s.replace(old, "")
    s = s.replace("#pragma once\n", "#pragma once\n// %s: no AOSP software factory, all sessions go to MediaTek\n" % MARK, 1)
    write(p, s, "factory header")

p = DST + "/MTKBluetoothAudioProviderFactory.cpp"
s = read(p)
if MARK not in s:
    # sessions served by MediaTek's provider
    anchor = "const static std::unordered_map<SampleRate_2_2, int32_t> sample_rate_hidl_2_2_map{"
    if s.count(anchor) != 1:
        fail("factory: sample rate map anchor")
    s = s.replace(anchor, (
        "// %s: sessions that MediaTek's vendor audio HAL serves\n"
        "inline bool isMtkSessionType(const SessionType& session_type_aidl) {\n"
        "    switch (session_type_aidl) {\n"
        "        case SessionType::A2DP_SOFTWARE_ENCODING_DATAPATH:\n"
        "        case SessionType::A2DP_HARDWARE_OFFLOAD_ENCODING_DATAPATH:\n"
        "        case SessionType::HEARING_AID_SOFTWARE_ENCODING_DATAPATH:\n"
        "            return true;\n"
        "        default:\n"
        "            return false;\n"
        "    }\n"
        "}\n\n" % MARK) + anchor)

    old = ("    if (!isHardwareSessionType(session_type)) {\n"
           "        return factory_sw.openProvider(session_type, _aidl_return);\n"
           "    }\n"
           "    loadFactoriesIfNeeded();\n")
    if s.count(old) != 1:
        fail("factory: openProvider head")
    s = s.replace(old, (
        "    *_aidl_return = nullptr;\n"
        "    if (!isMtkSessionType(session_type)) {\n"
        "        return ndk::ScopedAStatus::fromExceptionCode(EX_UNSUPPORTED_OPERATION);\n"
        "    }\n"
        "    loadFactoriesIfNeeded();\n"
        "    if (factory_2_1 == nullptr) {\n"
        "        return ndk::ScopedAStatus::fromExceptionCode(EX_SERVICE_SPECIFIC);\n"
        "    }\n"))

    m = re.search(r"    if \(session_type != SessionType::A2DP_HARDWARE_OFFLOAD_ENCODING_DATAPATH &&\n"
                  r".*?return factory_sw\.getProviderCapabilities\(session_type, _aidl_return\);\n"
                  r"    \}\n    loadFactoriesIfNeeded\(\);\n", s, re.S)
    if not m:
        fail("factory: getProviderCapabilities head")
    s = s[:m.start()] + (
        "    _aidl_return->clear();\n"
        "    if (!isMtkSessionType(session_type)) {\n"
        "        return ndk::ScopedAStatus::ok();  // empty: not supported\n"
        "    }\n"
        "    loadFactoriesIfNeeded();\n"
        "    if (factory_2_1 == nullptr) {\n"
        "        return ndk::ScopedAStatus::ok();\n"
        "    }\n") + s[m.end():]

    m = re.search(r"ndk::ScopedAStatus MTKBluetoothAudioProviderFactory::getProviderInfo\(\n"
                  r".*?\n\}\n", s, re.S)
    if not m:
        fail("factory: getProviderInfo")
    s = s[:m.start()] + (
        "ndk::ScopedAStatus MTKBluetoothAudioProviderFactory::getProviderInfo(\n"
        "        SessionType /*session_type*/, std::optional<ProviderInfo>* _aidl_return) {\n"
        "    // No codec extensibility on this HAL.\n"
        "    *_aidl_return = std::nullopt;\n"
        "    return ndk::ScopedAStatus::ok();\n"
        "}\n") + s[m.end():]
    if "factory_sw" in s:
        fail("factory: factory_sw still used")
    write(p, s, "factory routing")

# 3. Glue used by the stack
GLUE_H = """// %s: MediaTek Bluetooth audio HAL glue for the Bluetooth stack.
#pragma once

#include <aidl/android/hardware/bluetooth/audio/IBluetoothAudioProviderFactory.h>

#include <memory>
#include <string>

namespace bluetooth {
namespace audio {
namespace mtk {

// True when an AIDL factory is declared, or MediaTek's HIDL factory is (served in-process).
bool IsFactoryDeclared(const std::string& name);
// Same, but for a declared AIDL factory it must also be running.
bool IsFactoryAvailable(const std::string& name);
// The AIDL factory: the declared service, else the in-process MediaTek adapter, else null.
std::shared_ptr<::aidl::android::hardware::bluetooth::audio::IBluetoothAudioProviderFactory>
GetProviderFactory(const std::string& name);

}  // namespace mtk
}  // namespace audio
}  // namespace bluetooth
""" % MARK

GLUE_CC = """// %s: MediaTek Bluetooth audio HAL glue for the Bluetooth stack.
#define LOG_TAG "BTAudioMtkGlue"

#include "mtk_factory_glue.h"

#include <android/binder_manager.h>
#include <android/hidl/manager/1.2/IServiceManager.h>
#include <hidl/ServiceManagement.h>
#include <log/log.h>

#include "MTKBluetoothAudioProviderFactory.h"

namespace bluetooth {
namespace audio {
namespace mtk {

using ::aidl::android::hardware::bluetooth::audio::IBluetoothAudioProviderFactory;
using ::android::hardware::hidl_string;
using ::android::hardware::hidl_vec;

static bool MtkHidlDeclared() {
  static const bool declared = [] {
    auto sm = ::android::hardware::defaultServiceManager1_2();
    if (sm == nullptr) return false;
    size_t count = 0;
    for (const char* fq : {"vendor.mediatek.hardware.bluetooth.audio@2.2::IBluetoothAudioProvidersFactory",
                           "vendor.mediatek.hardware.bluetooth.audio@2.1::IBluetoothAudioProvidersFactory"}) {
      auto ret = sm->listManifestByInterface(
          fq, [&count](const hidl_vec<hidl_string>& names) { count += names.size(); });
      if (!ret.isOk()) ALOGE("listManifestByInterface(%%s): %%s", fq, ret.description().c_str());
      if (count > 0) break;
    }
    ALOGI("MediaTek Bluetooth audio HAL %%s", count > 0 ? "declared: using the in-process adapter"
                                                     : "not declared");
    return count > 0;
  }();
  return declared;
}

bool IsFactoryDeclared(const std::string& name) {
  return AServiceManager_isDeclared(name.c_str()) || MtkHidlDeclared();
}

bool IsFactoryAvailable(const std::string& name) {
  if (AServiceManager_isDeclared(name.c_str())) {
    return AServiceManager_checkService(name.c_str()) != nullptr;
  }
  return MtkHidlDeclared();
}

std::shared_ptr<IBluetoothAudioProviderFactory> GetProviderFactory(const std::string& name) {
  if (AServiceManager_isDeclared(name.c_str())) {
    return IBluetoothAudioProviderFactory::fromBinder(
        ::ndk::SpAIBinder(AServiceManager_waitForService(name.c_str())));
  }
  if (!MtkHidlDeclared()) return nullptr;
  static std::shared_ptr<IBluetoothAudioProviderFactory> factory = ::ndk::SharedRefBase::make<
      ::vendor::mediatek::hardware::bluetooth::audio::adapter::MTKBluetoothAudioProviderFactory>();
  return factory;
}

}  // namespace mtk
}  // namespace audio
}  // namespace bluetooth
""" % MARK

GLUE_BP = """// %s: MediaTek HIDL -> AIDL Bluetooth audio adapter, run inside the Bluetooth stack.
// Adapter sources from hardware/mediatek/aidl/bluetooth_audio/hidl_adapter (LineageOS).
package {
    default_applicable_licenses: ["system_bt_license"],
}

cc_library_static {
    name: "libbt-mtk-audio-adapter",
    defaults: ["latest_android_hardware_bluetooth_audio_ndk_android_shared"],
    srcs: [
        "HidlToAidlMiddleware.cpp",
        "MTKBluetoothAudioProvider.cpp",
        "MTKBluetoothAudioProviderFactory.cpp",
        "mtk_factory_glue.cc",
    ],
    export_include_dirs: ["."],
    header_libs: ["libhardware_headers"],
    cflags: [
        "-Wall",
        "-Wno-error",
        "-Wno-unused-parameter",
    ],
    shared_libs: [
        "android.hardware.audio.common@5.0",
        "libbase",
        "libbinder_ndk",
        "libcutils",
        "libfmq",
        "libhidlbase",
        "liblog",
        "libutils",
        "//hardware/mediatek:vendor.mediatek.hardware.bluetooth.audio@2.1",
        "//hardware/mediatek:vendor.mediatek.hardware.bluetooth.audio@2.2",
    ],
    apex_available: ["com.android.bt"],
    min_sdk_version: "36",
}
""" % MARK

for name, body in (("mtk_factory_glue.h", GLUE_H), ("mtk_factory_glue.cc", GLUE_CC), ("Android.bp", GLUE_BP)):
    p = DST + "/" + name
    if not os.path.exists(p) or read(p) != body:
        write(p, body, "write " + name)

# 4. libbt-audio-hal-interface links the adapter
p = AHI + "/Android.bp"
s = read(p)
if MARK not in s:
    old = ("            shared_libs: [\n"
           "                \"libbinder_ndk\",\n"
           "                \"libfmq\",\n"
           "            ],\n"
           "            srcs: [\n"
           "                \"a2dp_encoding.cc\",\n")
    if s.count(old) != 1:
        fail("audio_hal_interface Android.bp target.android block")
    s = s.replace(old, old.replace(
        "            srcs: [\n",
        "            // %s: MediaTek Bluetooth audio HAL adapter\n"
        "            static_libs: [\"libbt-mtk-audio-adapter\"],\n"
        "            srcs: [\n" % MARK))
    write(p, s, "audio_hal_interface Android.bp")

# 5. libbluetooth_jni (the APEX library) links the MediaTek HIDL interfaces statically,
#    like the AOSP ones
p = BT + "/android/app/Android.bp"
s = read(p)
if MARK not in s:
    old = "        \"android.hardware.bluetooth.audio@2.1\",\n"
    if s.count(old) != 1:
        fail("jni Android.bp audio@2.1 entry")
    s = s.replace(old, old + (
        "        // %s: MediaTek Bluetooth audio HAL adapter\n"
        "        \"libbt-mtk-audio-adapter\",\n"
        "        \"//hardware/mediatek:vendor.mediatek.hardware.bluetooth.audio@2.1\",\n"
        "        \"//hardware/mediatek:vendor.mediatek.hardware.bluetooth.audio@2.2\",\n" % MARK))
    write(p, s, "jni Android.bp")

# 6. The stack gets its AIDL factory through the glue
FETCH = re.compile(r"IBluetoothAudioProviderFactory::fromBinder\(\s*::ndk::SpAIBinder\(\s*"
                   r"AServiceManager_waitForService\(kDefaultAudioProviderFactoryInterface\.c_str\(\)\)\)\)")
DECL = "AServiceManager_isDeclared(kDefaultAudioProviderFactoryInterface.c_str())"
CHECK = "AServiceManager_checkService(kDefaultAudioProviderFactoryInterface.c_str()) != nullptr"
INC = '#include "audio_hal_interface/aidl/mtk/mtk_factory_glue.h"  // %s\n' % MARK
for rel, want_fetch in (("hal_version_manager.cc", 1), ("aidl/client_interface_aidl.cc", 3),
                        ("aidl/a2dp/client_interface_aidl.cc", 3)):
    p = AHI + "/" + rel
    s = read(p)
    if MARK in s:
        continue
    s, n = FETCH.subn("::bluetooth::audio::mtk::GetProviderFactory(kDefaultAudioProviderFactoryInterface)", s)
    if n != want_fetch:
        fail("%s: %d factory fetches, expected %d" % (rel, n, want_fetch))
    s = s.replace(DECL, "::bluetooth::audio::mtk::IsFactoryDeclared(kDefaultAudioProviderFactoryInterface)")
    s = s.replace(CHECK, "::bluetooth::audio::mtk::IsFactoryAvailable(kDefaultAudioProviderFactoryInterface)")
    if "AServiceManager_" in s.replace("#include <android/binder_manager.h>", ""):
        fail("%s: AServiceManager call left" % rel)
    i = s.find("#include <android/binder_manager.h>\n")
    if i < 0:
        fail("%s: binder_manager include" % rel)
    s = s[:i] + INC + s[i:]
    write(p, s, rel)

if changed:
    print("(012): MediaTek Bluetooth audio adapter in the Bluetooth stack: " + ", ".join(changed))
else:
    print("(012): already")
