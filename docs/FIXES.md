# Fixes

Numbered, idempotent changes to the LineageOS tree (`overlay/fixNNN.py`), applied by
`scripts/tb310fu-los24-local.sh` before every build.

| Fix | What | Why | Result |
|---|---|---|---|
| 1 | Build the `com.android.virt` APEX with an ext4 payload instead of erofs | The 4.19 kernel has no erofs; `apexd --bootstrap` failed to mount the APEX ("No such device") and init rebooted (`bootstrap-apexd-failed`) | ✅ run03: apexd bootstrap passes |
