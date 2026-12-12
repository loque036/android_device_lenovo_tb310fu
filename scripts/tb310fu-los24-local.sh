#!/bin/bash
# tb310fu: numbered, idempotent fixes applied to the LineageOS tree before every build
set -e
cd /src
F=/jobs/tb310fu/los/overlay
for f in $(ls $F/fix*.py 2>/dev/null | sort); do echo ">> $(basename $f)"; python3 "$f"; done
echo "local fixes done"
