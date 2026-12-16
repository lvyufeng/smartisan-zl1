import android.media.MediaCodec;
import android.media.MediaCodecInfo;
import android.media.MediaFormat;
import java.nio.ByteBuffer;

/** Encoder-only AAC LC check fed with zero PCM. No playback, microphone, or files. */
public final class AacCheck {
    private static final String MIME = MediaFormat.MIMETYPE_AUDIO_AAC;
    private static final int TIMEOUT_US = 10000;
    private static final int MAX_ITERATIONS = 2000;
    private static final int CHUNK_BYTES = 4096;
    private static final int INPUT_BYTES = CHUNK_BYTES * 32;
    private static final int CHANNELS = 2;
    private static final int BIT_RATE = 156000;
    private static final byte[] ZEROS = new byte[CHUNK_BYTES];

    private AacCheck() {
    }

    public static void main(String[] args) throws Exception {
        check(44100);
        check(48000);
    }

    private static void check(int rate) throws Exception {
        MediaFormat format = MediaFormat.createAudioFormat(MIME, rate, CHANNELS);
        format.setInteger(MediaFormat.KEY_AAC_PROFILE,
                          MediaCodecInfo.CodecProfileLevel.AACObjectLC);
        format.setInteger(MediaFormat.KEY_BIT_RATE, BIT_RATE);
        format.setInteger(MediaFormat.KEY_MAX_INPUT_SIZE, CHUNK_BYTES);

        MediaCodec codec = MediaCodec.createEncoderByType(MIME);
        try {
            codec.configure(format, null, null, MediaCodec.CONFIGURE_FLAG_ENCODE);
            codec.start();

            MediaCodec.BufferInfo info = new MediaCodec.BufferInfo();
            int fed = 0;
            boolean inputDone = false;
            boolean outputDone = false;
            boolean sawFormat = false;
            boolean sawConfig = false;
            boolean sawNonZeroData = false;
            int dataBuffers = 0;
            long dataBytes = 0;
            int iterations = 0;

            while (!outputDone && iterations < MAX_ITERATIONS) {
                iterations++;
                if (!inputDone) {
                    int inIndex = codec.dequeueInputBuffer(TIMEOUT_US);
                    if (inIndex >= 0) {
                        ByteBuffer in = codec.getInputBuffer(inIndex);
                        if (in == null) {
                            throw new IllegalStateException("rate " + rate + " null input buffer");
                        }
                        int remaining = INPUT_BYTES - fed;
                        if (remaining > 0) {
                            int n = Math.min(remaining, Math.min(ZEROS.length, in.capacity()));
                            if (n <= 0) {
                                throw new IllegalStateException("rate " + rate + " input capacity " + in.capacity());
                            }
                            in.clear();
                            in.put(ZEROS, 0, n);
                            codec.queueInputBuffer(inIndex, 0, n, fed*1000000L/(CHANNELS*2*rate), 0);
                            fed += n;
                        } else {
                            codec.queueInputBuffer(inIndex, 0, 0, fed*1000000L/(CHANNELS*2*rate),
                                                   MediaCodec.BUFFER_FLAG_END_OF_STREAM);
                            inputDone = true;
                        }
                    }
                }

                int outIndex = codec.dequeueOutputBuffer(info, TIMEOUT_US);
                if (outIndex >= 0) {
                    ByteBuffer out = codec.getOutputBuffer(outIndex);
                    boolean config = (info.flags & MediaCodec.BUFFER_FLAG_CODEC_CONFIG) != 0;
                    boolean eos = (info.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0;
                    if (config) {
                        sawConfig = true;
                    }
                    if (info.size > 0) {
                        if (out == null) {
                            throw new IllegalStateException("rate " + rate + " null output buffer");
                        }
                        if (info.offset < 0 || info.size < 0
                                || info.offset + info.size > out.capacity()) {
                            throw new IllegalStateException("rate " + rate + " output range "
                                + info.offset + "+" + info.size + " capacity " + out.capacity());
                        }
                        boolean nonZero = false;
                        int end = info.offset + info.size;
                        for (int i = info.offset; i < end; i++) {
                            if (out.get(i) != 0) {
                                nonZero = true;
                                break;
                            }
                        }
                        if (!config) {
                            dataBuffers++;
                            dataBytes += info.size;
                            if (nonZero) {
                                sawNonZeroData = true;
                            }
                        }
                    }
                    if (eos) {
                        outputDone = true;
                    }
                    codec.releaseOutputBuffer(outIndex, false);
                } else if (outIndex == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    MediaFormat outFormat = codec.getOutputFormat();
                    sawFormat = true;
                    String mime = outFormat.getString(MediaFormat.KEY_MIME);
                    if (mime == null || !MIME.equals(mime)) {
                        throw new IllegalStateException("rate " + rate + " output mime " + mime);
                    }
                    if (outFormat.containsKey(MediaFormat.KEY_SAMPLE_RATE)
                            && outFormat.getInteger(MediaFormat.KEY_SAMPLE_RATE) != rate) {
                        throw new IllegalStateException("rate " + rate + " output rate "
                            + outFormat.getInteger(MediaFormat.KEY_SAMPLE_RATE));
                    }
                    if (outFormat.containsKey(MediaFormat.KEY_CHANNEL_COUNT)
                            && outFormat.getInteger(MediaFormat.KEY_CHANNEL_COUNT) != CHANNELS) {
                        throw new IllegalStateException("rate " + rate + " output channels "
                            + outFormat.getInteger(MediaFormat.KEY_CHANNEL_COUNT));
                    }
                    if (outFormat.containsKey("csd-0")) {
                        sawConfig = true;
                    }
                } else if (outIndex != MediaCodec.INFO_TRY_AGAIN_LATER) {
                    throw new IllegalStateException("rate " + rate + " dequeue output " + outIndex);
                }
            }

            if (!inputDone) {
                throw new IllegalStateException("rate " + rate + " EOS not queued");
            }
            if (!outputDone) {
                throw new IllegalStateException("rate " + rate + " EOS not received");
            }
            if (!sawFormat) {
                throw new IllegalStateException("rate " + rate + " no output format");
            }
            if (dataBuffers == 0 || dataBytes == 0) {
                throw new IllegalStateException("rate " + rate + " no encoded data");
            }
            if (!sawNonZeroData) {
                throw new IllegalStateException("rate " + rate + " encoded data all zero");
            }
            System.out.println("AAC LC rate=" + rate + " channels=" + CHANNELS
                + " buffers=" + dataBuffers + " bytes=" + dataBytes
                + " config=" + sawConfig);
        } finally {
            try {
                codec.stop();
            } catch (Exception ignored) {
            }
            codec.release();
        }
    }
}
