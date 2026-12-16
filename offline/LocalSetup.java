package org.zl1.localsetup;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.provider.Settings;
import android.util.Log;

public final class LocalSetup extends Activity {
    @Override protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        try {
            if (!Intent.ACTION_MAIN.equals(getIntent().getAction()) ||
                !getIntent().hasCategory(Intent.CATEGORY_HOME)) return;
            Intent home = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME)
                .setClassName("com.smartisanos.launcher", "com.smartisanos.launcher.Launcher")
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            if (home.resolveActivityInfo(getPackageManager(), 0) == null) return;
            boolean device = Settings.Global.putInt(getContentResolver(), Settings.Global.DEVICE_PROVISIONED, 1);
            boolean user = Settings.Secure.putInt(getContentResolver(), "user_setup_complete", 1);
            Log.i("ZL1Setup", "Local provisioning device=" + device + " user=" + user);
            if (device && user) {
                try {
                    String key = "device_idle_constants";
                    if (Settings.Global.getString(getContentResolver(), key) == null) {
                        Settings.Global.putString(getContentResolver(), key,
                            "inactive_to=900000,idle_after_inactive_to=600000");
                    }
                } catch (RuntimeException e) {
                    Log.w("ZL1Setup", "Could not set idle defaults", e);
                }
                startActivity(home);
                getPackageManager().setComponentEnabledSetting(getComponentName(),
                    PackageManager.COMPONENT_ENABLED_STATE_DISABLED, PackageManager.DONT_KILL_APP);
            }
        } finally { finish(); }
    }
}
