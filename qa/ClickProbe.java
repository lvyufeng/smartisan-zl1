import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;

/**
 * Reflection-only app_process probe for the audio service key click effect.
 *
 * Usage:
 *   ClickProbe          report whether the required methods are available
 *   ClickProbe click    play FX_KEY_CLICK once
 *   ClickProbe reference    play the system charging effect once
 *   ClickProbe candidate    play two staged UI clicks at the framework gain
 *   ClickProbe test30   temporarily raise stream 1 to 30, play three clicks, then restore 21
 */
public final class ClickProbe {
    private static final String AUDIO_SERVICE = "audio";
    private static final int FX_KEY_CLICK = 0;
    private static final int STREAM_SYSTEM = 1;
    private static final int EXPECTED_VOLUME = 21;
    private static final int TEST_VOLUME = 30;
    private static final int FLAGS_NONE = 0;
    private static final int CLICK_COUNT = 3;
    private static final long CLICK_INTERVAL_MS = 700L;
    private static final long FINAL_WAIT_MS = 600L;
    private static final String CALLING_PACKAGE = "com.android.shell";

    private ClickProbe() {
    }

    public static void main(String[] args) {
        if (args.length == 0) {
            reportAvailability();
        } else if (args.length == 1 && "click".equals(args[0])) {
            playClick();
        } else if (args.length == 1 && "reference".equals(args[0])) {
            reference(false);
        } else if (args.length == 1 && "candidate".equals(args[0])) {
            reference(true);
        } else if (args.length == 1 && "test30".equals(args[0])) {
            test30();
        } else {
            System.err.println("usage: ClickProbe [click|reference|candidate|test30]");
        }
    }

    private static void reference(final boolean candidate) {
        android.os.HandlerThread thread = new android.os.HandlerThread("reference");
        thread.start();
        final java.util.concurrent.CountDownLatch done = new java.util.concurrent.CountDownLatch(1);
        final android.media.SoundPool pool = new android.media.SoundPool(1, STREAM_SYSTEM, 0);
        try {
            new android.os.Handler(thread.getLooper()).post(new Runnable() {
                public void run() {
                    pool.setOnLoadCompleteListener(new android.media.SoundPool.OnLoadCompleteListener() {
                        public void onLoadComplete(android.media.SoundPool p, int id, int status) {
                            float gain = candidate ? 0.5011872f : 1f;
                            int stream = status == 0 ? p.play(id, gain, gain, 1, 0, 1f) : 0;
                            if (candidate && stream > 0) {
                                android.os.SystemClock.sleep(1000);
                                System.out.println("second stream=" + p.play(id, gain, gain, 1, 0, 1f));
                            }
                            System.out.println("reference load=" + status + " stream=" + stream);
                            done.countDown();
                        }
                    });
                    if (pool.load(candidate ? "/data/local/tmp/zl1-rc2-tick.ogg" : "/system/media/audio/ui/smartisan_power_connect.ogg", 1) == 0)
                        done.countDown();
                }
            });
            if (done.await(5, java.util.concurrent.TimeUnit.SECONDS)) Thread.sleep(2200);
            else System.err.println("Reference timeout");
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        } finally {
            thread.quit();
            pool.release();
        }
    }

    private static void reportAvailability() {
        try {
            Method getService = getServiceMethod();
            Method asInterface = asInterfaceMethod();
            Method playSoundEffect = playSoundEffectMethod();

            System.out.println("ServiceManager.getService(String): available");
            System.out.println("IAudioService$Stub.asInterface(IBinder): available");
            System.out.println("IAudioService.playSoundEffect(int): available");

            Object binder = getService.invoke(null, AUDIO_SERVICE);
            if (binder == null) {
                System.out.println("audio service: unavailable");
                return;
            }
            Object audioService = asInterface.invoke(null, binder);
            System.out.println("audio click: "
                    + (audioService == null ? "unavailable" : "available"));
        } catch (Exception e) {
            System.err.println("ClickProbe: availability check failed: " + describe(e));
        }
    }

    private static void playClick() {
        try {
            Object binder = getServiceMethod().invoke(null, AUDIO_SERVICE);
            if (binder == null) {
                System.err.println("ClickProbe: audio service unavailable");
                return;
            }
            Object audioService = asInterfaceMethod().invoke(null, binder);
            if (audioService == null) {
                System.err.println("ClickProbe: IAudioService unavailable");
                return;
            }
            playSoundEffectMethod().invoke(audioService, Integer.valueOf(FX_KEY_CLICK));
            System.out.println("ClickProbe: requested FX_KEY_CLICK once");
        } catch (Exception e) {
            System.err.println("ClickProbe: playback failed: " + describe(e));
        }
    }

    private static void test30() {
        try {
            Object binder = getServiceMethod().invoke(null, AUDIO_SERVICE);
            if (binder == null) {
                System.err.println("ClickProbe: audio service unavailable");
                return;
            }
            Object audioService = asInterfaceMethod().invoke(null, binder);
            if (audioService == null) {
                System.err.println("ClickProbe: IAudioService unavailable");
                return;
            }

            Method getStreamVolume = getStreamVolumeMethod();
            Method setStreamVolume = setStreamVolumeMethod();
            Method playSoundEffect = playSoundEffectMethod();

            int initialVolume = ((Integer) getStreamVolume.invoke(
                    audioService, Integer.valueOf(STREAM_SYSTEM))).intValue();
            if (initialVolume != EXPECTED_VOLUME) {
                System.out.println("ClickProbe: stream " + STREAM_SYSTEM
                        + " volume=" + initialVolume + ", expected "
                        + EXPECTED_VOLUME + "; skipped");
                return;
            }

            try {
                setStreamVolume.invoke(audioService,
                        Integer.valueOf(STREAM_SYSTEM),
                        Integer.valueOf(TEST_VOLUME),
                        Integer.valueOf(FLAGS_NONE),
                        CALLING_PACKAGE);
                int changedVolume = ((Integer) getStreamVolume.invoke(
                        audioService, Integer.valueOf(STREAM_SYSTEM))).intValue();
                System.out.println("ClickProbe: stream " + STREAM_SYSTEM
                        + " volume after set=" + changedVolume);
                if (changedVolume != TEST_VOLUME) {
                    System.err.println("ClickProbe: expected stream "
                            + STREAM_SYSTEM + " volume " + TEST_VOLUME
                            + "; playback skipped");
                    return;
                }
                for (int i = 0; i < CLICK_COUNT; i++) {
                    playSoundEffect.invoke(audioService, Integer.valueOf(FX_KEY_CLICK));
                    System.out.println("ClickProbe: requested FX_KEY_CLICK "
                            + (i + 1) + "/" + CLICK_COUNT);
                    if (i + 1 < CLICK_COUNT) {
                        Thread.sleep(CLICK_INTERVAL_MS);
                    }
                }
                Thread.sleep(FINAL_WAIT_MS);
            } finally {
                try {
                    setStreamVolume.invoke(audioService,
                            Integer.valueOf(STREAM_SYSTEM),
                            Integer.valueOf(EXPECTED_VOLUME),
                            Integer.valueOf(FLAGS_NONE),
                            CALLING_PACKAGE);
                } finally {
                    int restoredVolume = ((Integer) getStreamVolume.invoke(
                            audioService, Integer.valueOf(STREAM_SYSTEM))).intValue();
                    System.out.println("ClickProbe: stream " + STREAM_SYSTEM
                            + " restored volume=" + restoredVolume);
                }
            }
        } catch (Exception e) {
            System.err.println("ClickProbe: test30 failed: " + describe(e));
        }
    }

    private static Method getServiceMethod() throws Exception {
        return Class.forName("android.os.ServiceManager")
                .getMethod("getService", String.class);
    }

    private static Method asInterfaceMethod() throws Exception {
        return Class.forName("android.media.IAudioService$Stub")
                .getMethod("asInterface", Class.forName("android.os.IBinder"));
    }

    private static Method playSoundEffectMethod() throws Exception {
        return Class.forName("android.media.IAudioService")
                .getMethod("playSoundEffect", int.class);
    }

    private static Method getStreamVolumeMethod() throws Exception {
        return Class.forName("android.media.IAudioService")
                .getMethod("getStreamVolume", int.class);
    }

    private static Method setStreamVolumeMethod() throws Exception {
        return Class.forName("android.media.IAudioService")
                .getMethod("setStreamVolume", int.class, int.class, int.class, String.class);
    }

    private static String describe(Throwable error) {
        Throwable cause = error;
        if (error instanceof InvocationTargetException
                && ((InvocationTargetException) error).getCause() != null) {
            cause = ((InvocationTargetException) error).getCause();
        }
        String message = cause.getMessage();
        return cause.getClass().getName() + (message == null ? "" : ": " + message);
    }
}