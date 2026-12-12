#!/bin/bash
# tb310fu: install the local manifest and sync only its projects into /src
set -e
cd /src
mkdir -p .repo/local_manifests
cp /jobs/tb310fu/los/local_manifests/tb310fu.xml .repo/local_manifests/
repo sync -c -j4 --force-sync --no-clone-bundle --no-tags hardware/mediatek device/mediatek/sepolicy_vndr
git -C hardware/mediatek log -1 --format="hardware/mediatek %h %cd"
git -C device/mediatek/sepolicy_vndr log -1 --format="sepolicy_vndr %h %cd"
