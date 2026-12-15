#!/usr/bin/env python3
# fix013: setup wizard welcome title breaks mid-word in portrait
#
# What was wrong: LineageOS's setup wizard has a wide welcome layout (layout-w600dp) that puts
# the title in one row with the accessibility and Start buttons. The tablet is 640dp wide in
# portrait, so it gets that layout, and after the margins and both buttons the title column is
# only about 170dp wide. With the tablet title size (57sp) "LineageOS" does not fit on a line:
#   Welco / me to / Linea / geOS
# Fix: use the wide layout only from 840dp (landscape on this tablet, 1072dp wide, where the
# title column is about 600dp). Narrower screens get the stacked layout the phones use: logo,
# full-width title, then the buttons. Both layouts have the same view ids, so the code is
# unchanged.
import os, sys

RES = "/src/packages/apps/SetupWizard/app/src/main/res"
OLD = RES + "/layout-w600dp/welcome_activity.xml"
NEW = RES + "/layout-w840dp/welcome_activity.xml"

if not os.path.isdir(RES):
    sys.exit("(013): FAIL no SetupWizard res dir " + RES)
if os.path.exists(NEW) and not os.path.exists(OLD):
    print("(013): already")
    sys.exit(0)
if not os.path.exists(OLD):
    sys.exit("(013): FAIL wide welcome layout not found " + OLD)
os.makedirs(os.path.dirname(NEW), exist_ok=True)
os.replace(OLD, NEW)
try:
    os.rmdir(os.path.dirname(OLD))
except OSError:
    pass
print("(013): wide welcome layout moved to layout-w840dp")
