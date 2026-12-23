/*
 * SPDX-License-Identifier: Apache-2.0
 *
 * tb310fu fix028: recover from a USB cable the charger chip does not accept.
 *
 * Sometimes, mostly at boot, the SC89890H charger chip sees 5 V on USB but never reports the input
 * as good (REG0B bit 2). The stock kernel driver then repeats charger type detection for ever, so
 * the tablet neither charges nor connects to a PC until the cable is replugged. In that state the
 * chip has lost its input voltage limit (REG0D back at its default, 0x12), and drops it again each
 * time it marks the input as not good. Writing the limit the driver normally uses (0x96: 4.8 V)
 * until the input is accepted lets the driver's own detection finish.
 *
 * Runs only when the Type-C port reports a cable that powers the tablet, and gives up after
 * MAX_ATTEMPTS until the next port event.
 */
package com.android.server.usb;

import android.content.Context;
import android.os.Handler;
import android.os.HandlerThread;
import android.os.PowerManager;
import android.os.SystemClock;
import android.util.Slog;

import java.io.BufferedReader;
import java.io.FileOutputStream;
import java.io.FileReader;
import java.io.IOException;
import java.nio.charset.StandardCharsets;

final class UsbInputRecovery {
    private static final String TAG = "UsbInputRecovery";
    private static final String DIR = "/sys/devices/platform/11016000.i2c5/i2c-5/5-006a/";

    private static final int REG_STATUS = 0x0b;        // 7:5 input type, 2 power good
    private static final int REG_VINDPM = 0x0d;
    private static final int REG_VBUS = 0x11;          // 6:0 input voltage, 2.6 V + n * 0.1 V
    private static final int NUM_REGS = 0x15;
    private static final int POWER_GOOD = 0x04;
    private static final int TYPE_OTG = 7;
    private static final int VBUS_MIN = 0x0e;          // 4.0 V
    private static final int VINDPM = 0x96;            // absolute, 4.8 V: as set by the driver

    private static final int MAX_ATTEMPTS = 3;
    private static final long FIRST_CHECK_MS = 3_000;  // normal detection takes well under this
    private static final long NEXT_CHECK_MS = 5_000;
    private static final long ATTEMPT_MS = 10_000;
    private static final long POLL_MS = 50;
    private static final long WAKELOCK_MS = 60_000;

    private final Handler mHandler;
    private final PowerManager.WakeLock mWakeLock;
    private final Runnable mCheck = this::check;
    private int mAttempt;                              // handler thread only

    UsbInputRecovery(Context context) {
        HandlerThread thread = new HandlerThread(TAG);
        thread.start();
        mHandler = new Handler(thread.getLooper());
        mWakeLock = context.getSystemService(PowerManager.class)
                .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, TAG);
        mWakeLock.setReferenceCounted(false);
    }

    /** The Type-C port changed; powered is true when a cable is attached and powers the tablet. */
    void onPortChanged(boolean powered) {
        mHandler.removeCallbacks(mCheck);
        if (!powered) {
            mWakeLock.release();
            return;
        }
        // detection stops while the tablet sleeps, so stay awake until the cable is checked
        mWakeLock.acquire(WAKELOCK_MS);
        mHandler.post(() -> mAttempt = 0);
        mHandler.postDelayed(mCheck, FIRST_CHECK_MS);
    }

    private void check() {
        boolean again = false;
        try {
            int[] regs = readRegs();
            if (isStuck(regs)) {
                mAttempt++;
                Slog.w(TAG, "USB power present but not accepted, attempt " + mAttempt + ": "
                        + describe(regs));
                again = !recover() && mAttempt < MAX_ATTEMPTS;
            }
        } catch (IOException | NumberFormatException e) {
            Slog.e(TAG, "Cannot use the charger registers", e);
        }
        if (again) {
            mHandler.postDelayed(mCheck, NEXT_CHECK_MS);
        } else if (!mHandler.hasCallbacks(mCheck)) { // no newer port event waiting
            mWakeLock.release();
        }
    }

    private boolean recover() throws IOException {
        long start = SystemClock.elapsedRealtime();
        int writes = 0;
        int good = 0;
        int[] regs;
        do {
            regs = readRegs();
            if ((regs[REG_VBUS] & 0x7f) < VBUS_MIN) {
                Slog.i(TAG, "Cable gone: " + describe(regs));
                return true;
            }
            if (regs[REG_VINDPM] != VINDPM) {
                writeReg(REG_VINDPM, VINDPM);
                writes++;
            }
            good = isAccepted(regs) ? good + 1 : 0;
            if (good >= 3) {
                Slog.i(TAG, "Recovered in " + (SystemClock.elapsedRealtime() - start) + " ms, "
                        + writes + " writes: " + describe(regs));
                return true;
            }
            SystemClock.sleep(POLL_MS);
        } while (SystemClock.elapsedRealtime() - start < ATTEMPT_MS);
        Slog.w(TAG, "Not recovered, " + writes + " writes: " + describe(regs));
        return false;
    }

    private static boolean isStuck(int[] regs) {
        return (regs[REG_VBUS] & 0x7f) >= VBUS_MIN
                && (regs[REG_STATUS] & POWER_GOOD) == 0
                && (regs[REG_STATUS] >> 5) != TYPE_OTG;
    }

    private static boolean isAccepted(int[] regs) {
        return (regs[REG_STATUS] & POWER_GOOD) != 0 && (regs[REG_STATUS] >> 5) != 0;
    }

    private static String describe(int[] regs) {
        return String.format("0b=%02x 0d=%02x 11=%02x",
                regs[REG_STATUS], regs[REG_VINDPM], regs[REG_VBUS]);
    }

    /** The driver's register dump, one "0x0b: 0x34" line per register. */
    private static int[] readRegs() throws IOException {
        int[] regs = new int[NUM_REGS];
        int seen = 0;
        try (BufferedReader in = new BufferedReader(new FileReader(DIR + "dump"))) {
            for (String line = in.readLine(); line != null; line = in.readLine()) {
                String[] parts = line.trim().split(":\\s*");
                if (parts.length != 2) continue;
                int reg = Integer.decode(parts[0]);
                if (reg >= 0 && reg < NUM_REGS) {
                    regs[reg] = Integer.decode(parts[1]);
                    seen++;
                }
            }
        }
        if (seen != NUM_REGS) {
            throw new IOException("incomplete register dump (" + seen + ")");
        }
        return regs;
    }

    private static void writeReg(int reg, int value) throws IOException {
        try (FileOutputStream out = new FileOutputStream(DIR + "reg")) {
            out.write(String.format("%02x:%02x", reg, value).getBytes(StandardCharsets.US_ASCII));
        }
    }
}
