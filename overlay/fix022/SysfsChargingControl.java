/*
 * SPDX-License-Identifier: Apache-2.0
 *
 * tb310fu fix022: charging control without a Lineage Health HAL.
 *
 * This system-only build cannot add the vendor.lineage.health HAL (it would have to live on the
 * stock vendor partition, with vendor SELinux rules). The MediaTek charger driver has its own
 * switch instead, /proc/mtk_battery_cmd/current_cmd ("<current unlimited> <stop charging>"):
 * "0 1" stops charging and "0 0" lets it charge again. The tablet keeps running from USB power.
 *
 * Do not use Lenovo's /sys/devices/platform/battery/battery_protected for this. In Android it also
 * puts the charger chip in high impedance mode; the driver then takes the cable for a new one and
 * repeats charger type detection on D+/D- in a tight loop, which cuts USB data until a replug.
 *
 * This class gives ChargingControlController the switch as an in-process IChargingControl with
 * the TOGGLE mode, so LineageOS's Charging control (Settings > Battery) works: Limit, Auto and
 * Custom schedule are all done by the framework toggling charging on and off.
 */
package org.lineageos.platform.internal.health;

import android.util.Log;

import vendor.lineage.health.ChargingControlSupportedMode;
import vendor.lineage.health.ChargingLimitInfo;
import vendor.lineage.health.IChargingControl;

import java.io.BufferedReader;
import java.io.File;
import java.io.FileOutputStream;
import java.io.FileReader;
import java.io.IOException;
import java.nio.charset.StandardCharsets;

public final class SysfsChargingControl extends IChargingControl.Stub {
    private static final String TAG = "SysfsChargingControl";
    private static final String PATH = "/proc/mtk_battery_cmd/current_cmd";
    private static final String CHARGING_ENABLED = "0 0";
    private static final String CHARGING_DISABLED = "0 1";

    /** The switch, or null when this kernel has none (or it is not writable). */
    static IChargingControl create() {
        File f = new File(PATH);
        if (!f.exists() || !f.canWrite()) {
            Log.i(TAG, PATH + " is missing or not writable, no charging control");
            return null;
        }
        Log.i(TAG, "Charging control through " + PATH);
        return new SysfsChargingControl();
    }

    private SysfsChargingControl() {}

    @Override
    public boolean getChargingEnabled() {
        try (BufferedReader in = new BufferedReader(new FileReader(PATH))) {
            String v = in.readLine();
            return v == null || !v.trim().endsWith(" 1");
        } catch (IOException e) {
            Log.e(TAG, "Failed to read " + PATH, e);
            return true;
        }
    }

    @Override
    public void setChargingEnabled(boolean enabled) {
        try (FileOutputStream out = new FileOutputStream(PATH)) {
            out.write((enabled ? CHARGING_ENABLED : CHARGING_DISABLED)
                    .getBytes(StandardCharsets.US_ASCII));
        } catch (IOException e) {
            Log.e(TAG, "Failed to write " + PATH, e);
        }
    }

    @Override
    public int getSupportedMode() {
        return ChargingControlSupportedMode.TOGGLE;
    }

    // DEADLINE and LIMIT are not supported (getSupportedMode), so these are never used.
    @Override
    public void setChargingDeadline(long deadline) {}

    @Override
    public long getChargingDeadline() {
        return 0;
    }

    @Override
    public ChargingLimitInfo getChargingLimit() {
        return new ChargingLimitInfo();
    }

    @Override
    public void setChargingLimit(ChargingLimitInfo limit) {}

    // Stable AIDL interfaces need these; report the version this stub was generated from.
    @Override
    public int getInterfaceVersion() {
        return IChargingControl.VERSION;
    }

    @Override
    public String getInterfaceHash() {
        return IChargingControl.HASH;
    }
}
