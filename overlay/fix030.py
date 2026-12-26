#!/usr/bin/env python3
# fix030: install Google Play services as a normal app instead of from its APEX (GApps variant)
#
# What was missing: the TB310FU kernel (4.19) has no erofs support (see fix001).
# Exact problem (run17-gapps on the tablet): the Google setup wizard got stuck after the PIN page
# (offline) or at "Getting your tablet ready..." (online). For Android 17, MindTheGapps ships
# Google Play services (com.google.android.gms) inside the com.google.android.gmssystem.prodvic
# APEX, whose payload is erofs. The kernel cannot mount it, so Play services was not there at all.
# Fix: take the APK (untouched, still signed by Google) and its two config files out of the APEX,
# and install them on the product partition, as MindTheGapps does for x86_64. The APEX and the file
# that lets the Play Store update it are left out; Play services updates like any other app.
# Nothing to do when vendor/gapps is not there (vanilla builds without it).
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

TAG = "(030)"
G = "/src/vendor/gapps"
A = f"{G}/arm64"
APEX = f"{A}/proprietary/product/apex/com.google.android.gmssystem.prodvic.apex"
FSCK = "/src/prebuilts/kernel-build-tools/linux-x86/bin/fsck.erofs"
PERM = "privapp_allowlist_com.google.android.gmssystem.xml"
SYSC = "preinstalled_packages_com.google.android.gmssystem.xml"
# file inside the APEX (pattern) -> file in the tree (relative to arm64/)
FILES = {
    "priv-app/PrebuiltGmsCoreVic*/PrebuiltGmsCoreVic.apk":
        "proprietary/product/priv-app/GmsCore/GmsCore.apk",
    f"etc/permissions/{PERM}": f"proprietary/product/etc/permissions/{PERM}",
    f"etc/sysconfig/{SYSC}": f"proprietary/product/etc/sysconfig/{SYSC}",
}
BP = f'''
// tb310fu fix030: Play services from the gmssystem APEX, as a normal app
android_app_import {{
    name: "GmsCore",
    owner: "gapps",
    apk: "proprietary/product/priv-app/GmsCore/GmsCore.apk",
    preprocessed: true,
    presigned: true,
    dex_preopt: {{
        enabled: false,
    }},
    privileged: true,
    product_specific: true,
}}

prebuilt_etc {{
    name: "{PERM}",
    src: "proprietary/product/etc/permissions/{PERM}",
    relative_install_path: "permissions",
    filename_from_src: true,
    product_specific: true,
}}

prebuilt_etc {{
    name: "{SYSC}",
    src: "proprietary/product/etc/sysconfig/{SYSC}",
    relative_install_path: "sysconfig",
    filename_from_src: true,
    product_specific: true,
}}
'''


def fail(msg):
    print(f"!!! PATCH FAILED: {TAG} {msg}")
    sys.exit(1)


def edit(path, old, new):
    s = open(path, encoding="utf-8").read()
    if old not in s and (not new or new in s):
        return False
    if s.count(old) != 1:
        fail(f"{old.strip()!r} not found exactly once in {path}")
    open(path, "w", encoding="utf-8").write(s.replace(old, new))
    return True


if not os.path.isdir(G):
    print(f"{TAG}: no vendor/gapps, nothing to do")
    sys.exit(0)

changed = False
if not all(os.path.isfile(f"{A}/{d}") for d in FILES.values()):
    if not os.path.isfile(APEX):
        fail(f"{APEX} is missing (git lfs?)")
    with tempfile.TemporaryDirectory() as t:
        with zipfile.ZipFile(APEX) as z:
            img = z.extract("apex_payload.img", t)
        r = subprocess.run([FSCK, f"--extract={t}/x", "--no-preserve", img],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if r.returncode != 0:
            fail(f"fsck.erofs: {r.stdout}")
        for pat, dst in FILES.items():
            m = glob.glob(f"{t}/x/{pat}")
            if len(m) != 1:
                fail(f"{pat}: {len(m)} matches in the APEX, expected 1")
            dst = f"{A}/{dst}"
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            # full copy first, then rename, so a stopped run never leaves half a file
            shutil.copyfile(m[0], dst + ".tmp")
            os.replace(dst + ".tmp", dst)
    changed = True

bp = f"{A}/Android.bp"
if "tb310fu fix030" not in open(bp, encoding="utf-8").read():
    with open(bp, "a", encoding="utf-8") as f:
        f.write(BP)
    changed = True
changed |= edit(f"{A}/arm64-vendor.mk",
                "    com.google.android.gmssystem.prodvic\n",
                f"    GmsCore \\\n    {PERM} \\\n    {SYSC}\n")
changed |= edit(f"{G}/common/common-vendor.mk",
                "    allowed_apex_com.google.android.gmssystem.xml \\\n", "")
print(f"{TAG}: " + ("Play services -> product/priv-app/GmsCore" if changed else "already"))
