import java.lang.reflect.Method;

/**
 * Read-only reflection smoke test for framework APIs used by Zl1KeyClick.
 */
public class ArtSmoke {
    public static void main(String[] args) {
        try {
            ClassLoader loader = ArtSmoke.class.getClassLoader();
            Class<?> audioManagerClass = Class.forName(
                    "android.media.AudioManager", false, loader);
            Class<?> keyClickClass = Class.forName(
                    "com.android.server.policy.Zl1KeyClick", false, loader);
            Class<?> policyClass = Class.forName(
                    "com.android.server.policy.PhoneWindowManager", false, loader);

            Method querySoundEffectsEnabled = audioManagerClass.getDeclaredMethod(
                    "querySoundEffectsEnabled", int.class);
            requireReturnType(querySoundEffectsEnabled, boolean.class,
                    "querySoundEffectsEnabled");

            Method post = keyClickClass.getDeclaredMethod("post", policyClass, int.class);
            requireReturnType(post, void.class, "post");

            if (!Runnable.class.isAssignableFrom(keyClickClass)) {
                throw new IllegalStateException("Zl1KeyClick does not implement Runnable");
            }

            System.out.println("ArtSmoke: OK");
        } catch (Throwable t) {
            System.err.println("ArtSmoke: FAILED: " + t);
            System.exit(1);
        }
    }

    private static void requireReturnType(Method method, Class<?> expected, String name) {
        if (method.getReturnType() != expected) {
            throw new IllegalStateException(
                    name + " must return " + expected.getName());
        }
    }
}
