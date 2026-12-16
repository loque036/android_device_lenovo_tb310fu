#!/bin/bash
# tb310fu: build the LineageOS 24.2 system image in /src (run inside rom-build:tb310fu-los24)
#   env: TARGET (default systemimage), VARIANT (default userdebug)
set -e
TARGET=${TARGET:-systemimage}; VARIANT=${VARIANT:-userdebug}
cd /src
date -u
# neutral build user and host in ro.build.user/host and the fingerprint (no account names)
export BUILD_USERNAME=lineageos BUILD_HOSTNAME=builder
# device tree: always the copy from the job folder
mkdir -p device/lenovo
rsync -a --delete /jobs/tb310fu/los/device/tb310fu/ device/lenovo/tb310fu/
# local fixes (numbered, idempotent)
bash /jobs/tb310fu/los/scripts/tb310fu-los24-local.sh
source build/envsetup.sh
breakfast tb310fu "$VARIANT"
echo "TARGET_PRODUCT=$TARGET_PRODUCT TARGET_RELEASE=$TARGET_RELEASE"
m -j4 $TARGET
O=out/target/product/tb310fu
ls -la $O/*.img 2>/dev/null || true
mkdir -p /out
for f in system.img; do [ -f "$O/$f" ] && cp -v "$O/$f" /out/; done
( cd /out && sha256sum *.img > SHA256SUMS )
date -u
