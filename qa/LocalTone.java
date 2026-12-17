package qa;

import android.media.AudioManager;
import android.media.ToneGenerator;

public final class LocalTone {
    private LocalTone() {
    }

    public static void main(String[] args) throws InterruptedException {
        if (args == null || args.length != 1) {
            return;
        }

        if ("dtmf".equals(args[0])) {
            ToneGenerator generator = null;
            boolean started = false;
            try {
                generator = new ToneGenerator(AudioManager.STREAM_DTMF, 60);
                started = generator.startTone(ToneGenerator.TONE_DTMF_5, 200);
                Thread.sleep(500);
            } finally {
                if (generator != null) {
                    generator.release();
                }
            }
            System.out.println(started);
        } else if ("compare".equals(args[0])) {
            ToneGenerator systemGenerator = null;
            boolean systemStarted = false;
            try {
                systemGenerator = new ToneGenerator(AudioManager.STREAM_SYSTEM, 56);
                systemStarted = systemGenerator.startTone(ToneGenerator.TONE_DTMF_5, 150);
                Thread.sleep(500);
            } finally {
                if (systemGenerator != null) {
                    systemGenerator.release();
                }
            }

            Thread.sleep(1500);

            ToneGenerator dtmfGenerator = null;
            boolean dtmfStarted = false;
            try {
                dtmfGenerator = new ToneGenerator(AudioManager.STREAM_DTMF, 56);
                dtmfStarted = dtmfGenerator.startTone(ToneGenerator.TONE_DTMF_5, 150);
                Thread.sleep(500);
            } finally {
                if (dtmfGenerator != null) {
                    dtmfGenerator.release();
                }
            }
            System.out.println(systemStarted + " " + dtmfStarted);
        }
    }
}
