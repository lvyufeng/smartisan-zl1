import android.content.ContentResolver;
import android.content.Context;
import android.content.ContextWrapper;
import android.media.AudioManager;
import android.os.Bundle;
import android.provider.Settings;
import android.test.mock.MockContentProvider;
import android.test.mock.MockContentResolver;

import java.lang.reflect.Constructor;
import java.lang.reflect.Method;

/**
 * Standalone, in-memory Android 6 check of AudioManager's private
 * querySoundEffectsEnabled(int) result. It uses a local mock provider so no
 * real system settings are read or modified.
 */
public final class ClickSettingCheck {
    private static final String PACKAGE_NAME = "org.zl1.qa";

    private ClickSettingCheck() {
    }

    public static void main(String[] args) {
        try {
            if (args == null || args.length != 1) {
                throw new IllegalArgumentException(
                        "expected exactly one argument: 0, 1, or null");
            }
            String arg = args[0];
            String settingValue;
            if ("0".equals(arg)) {
                settingValue = "0";
            } else if ("1".equals(arg)) {
                settingValue = "1";
            } else if ("null".equals(arg)) {
                settingValue = null;
            } else {
                throw new IllegalArgumentException(
                        "expected argument 0, 1, or null: " + arg);
            }

            TestContext context = new TestContext();
            SoundEffectsProvider provider =
                    new SoundEffectsProvider(context, settingValue);
            context.getMockContentResolver().addProvider(Settings.AUTHORITY, provider);

            Constructor<AudioManager> audioManagerConstructor =
                    AudioManager.class.getDeclaredConstructor(Context.class);
            audioManagerConstructor.setAccessible(true);
            AudioManager audioManager = audioManagerConstructor.newInstance(context);

            Method querySoundEffectsEnabled =
                    AudioManager.class.getDeclaredMethod("querySoundEffectsEnabled", int.class);
            querySoundEffectsEnabled.setAccessible(true);
            boolean queried = ((Boolean) querySoundEffectsEnabled.invoke(
                    audioManager, Integer.valueOf(0))).booleanValue();

            System.out.println("queried=" + queried);
            System.out.println("reads=" + provider.getReads());
        } catch (Throwable t) {
            t.printStackTrace(System.err);
            System.exit(1);
        }
    }

    private static final class TestContext extends ContextWrapper {
        private final MockContentResolver contentResolver =
                new MockContentResolver(this);

        public android.content.res.Resources getResources() { return android.content.res.Resources.getSystem(); }
        public String getOpPackageName() { return PACKAGE_NAME; }
        public String getBasePackageName() { return PACKAGE_NAME; }
        TestContext() {
            super(null);
        }

        MockContentResolver getMockContentResolver() {
            return contentResolver;
        }

        @Override
        public Context getApplicationContext() {
            return this;
        }

        @Override
        public ContentResolver getContentResolver() {
            return contentResolver;
        }

        @Override
        public String getPackageName() {
            return PACKAGE_NAME;
        }
    }

    private static final class SoundEffectsProvider extends MockContentProvider {
        private final String value;
        private int reads;

        SoundEffectsProvider(Context context, String value) {
            super(context);
            this.value = value;
        }

        @Override
        public Bundle call(String method, String arg, Bundle extras) {
            // Android 6 passes the setting key as arg or in extras "name".
            String key = arg;
            if (extras != null) {
                String extraKey = extras.getString(Settings.NameValueTable.NAME);
                if (extraKey != null) {
                    key = extraKey;
                }
            }
            if (!Settings.System.SOUND_EFFECTS_ENABLED.equals(key)) {
                throw new AssertionError("Unexpected setting key: " + key);
            }
            reads++;
            Bundle result = new Bundle();
            result.putString(Settings.NameValueTable.VALUE, value);
            return result;
        }

        int getReads() {
            return reads;
        }
    }
}
