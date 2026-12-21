#!/bin/bash
# tb310fu: build the LineageOS 24.2 system image in /src (run inside rom-build:tb310fu-los24)
#   env: TARGET (default systemimage), VARIANT (default userdebug),
#        TB310FU_GAPPS=true for the GApps variant (needs vendor/gapps)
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
# GApps variant check
export TB310FU_GAPPS=${TB310FU_GAPPS:-false}
if [ "$TB310FU_GAPPS" = true ] && [ ! -f vendor/gapps/arm64/arm64-vendor.mk ]; then echo "!!! TB310FU_GAPPS=true but vendor/gapps is missing"; exit 1; fi
# release keys: vendor/lineage-priv/keys/keys.mk (not in git) sets PRODUCT_DEFAULT_DEV_CERTIFICATE
if [ -f vendor/lineage-priv/keys/keys.mk ]; then echo "signing: release keys"; else echo "signing: AOSP test keys"; fi
source build/envsetup.sh
breakfast tb310fu "$VARIANT"
echo "TARGET_PRODUCT=$TARGET_PRODUCT TARGET_RELEASE=$TARGET_RELEASE GAPPS=$TB310FU_GAPPS"
# installclean: the vanilla and GApps variants share out/, so drop the staged partitions to keep
# files of the other variant out of the image
m installclean
m -j4 $TARGET
O=out/target/product/tb310fu
ls -la $O/*.img 2>/dev/null || true
mkdir -p /out
for f in system.img; do [ -f "$O/$f" ] && cp -v "$O/$f" /out/; done
( cd /out && sha256sum *.img > SHA256SUMS )
date -u
