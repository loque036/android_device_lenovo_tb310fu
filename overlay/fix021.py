#!/usr/bin/env python3
# fix021: no Phone, Messages or SIM toolkit apps on the Wi-Fi only tablet
#
# What was wrong: the TB310FU product inherits the GSI product (device/generic/common/
# gsi_arm64.mk), whose gsi_product.mk adds the AOSP Dialer and messaging apps for CTS on GSIs,
# and generic_system.mk adds Stk (SIM toolkit). This tablet has no modem or SIM, so Phone and
# Messages showed up in the app drawer for nothing; LineageOS leaves them out of its own Wi-Fi
# only tablets. Make merges inherited product variables after our own makefile, so they
# cannot be filtered out in lineage_tb310fu.mk.
# Fix: drop those three entries. The telephony framework (Telecom, TeleService, the contacts
# and telephony providers) stays: VoIP apps place their calls through Telecom.
import re, sys

MARK = "tb310fu fix021"
EDITS = [
    # (file, entry, comment)
    ("/src/device/generic/common/gsi_product.mk", "Dialer", "Phone"),
    ("/src/device/generic/common/gsi_product.mk", "messaging", "Messages"),
    ("/src/build/make/target/product/generic_system.mk", "Stk", "SIM toolkit"),
]

done = []
for f, entry, what in EDITS:
    s = open(f).read()
    note = "# %s: %s (%s) not installed\n" % (MARK, entry, what)
    if note in s:
        continue
    line = re.compile(r"^    %s \\\n" % re.escape(entry), re.M)
    n = len(line.findall(s))
    if n != 1:
        sys.exit("(021): FAIL '%s' found %d times in %s" % (entry, n, f))
    # Delete the entry; a comment inside a backslash-continued list would end the list early,
    # so the note goes at the end of the file.
    s = line.sub("", s, count=1)
    if not s.endswith("\n"):
        s += "\n"
    open(f, "w").write(s + note)
    done.append(entry)
print("(021): " + (", ".join(done) + " removed" if done else "already"))
