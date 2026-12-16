import android.media.*;
import android.os.SystemClock;
import java.io.File;
import java.nio.ByteBuffer;
import java.util.Arrays;
import java.util.Locale;

// Synthetic frames only. Muxes into args[0] and verifies it in place; never deletes it.
public class VideoMux {
    static final String MIME = "video/avc";
    static final int N=30, FRAME_US=33333;
    static final int EOS=MediaCodec.BUFFER_FLAG_END_OF_STREAM;
    static final int CONFIG=MediaCodec.BUFFER_FLAG_CODEC_CONFIG;
    static final long TIMEOUT_MS=15000;

    static String findQualcommEncoder() {
        for (int i=0; i<MediaCodecList.getCodecCount(); i++) {
            MediaCodecInfo ci=MediaCodecList.getCodecInfoAt(i);
            if(!ci.isEncoder()) continue;
            String name=ci.getName().toLowerCase(Locale.US);
            if(!name.contains("qcom") && !name.contains("qti")) continue;
            for (String type: ci.getSupportedTypes()) {
                if(!MIME.equalsIgnoreCase(type)) continue;
                for (int color: ci.getCapabilitiesForType(type).colorFormats) {
                    if(color==MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420SemiPlanar)
                        return ci.getName();
                }
            }
        }
        throw new IllegalStateException("no Qualcomm AVC semi-planar encoder");
    }

    public static void main(String[] args) throws Exception {
        // Smartisan MediaMuxer.release() expects an app event handler.
        if(android.os.Looper.getMainLooper()==null) android.os.Looper.prepareMainLooper();
        if(args.length!=1 || args[0].length()==0)
            throw new IllegalArgumentException("usage: VideoMux <unused-mp4-path>");
        String path=args[0];
        int W=path.endsWith("-4k.mp4")?3840:1920, H=W*9/16;
        if(new File(path).exists())
            throw new IllegalArgumentException("output already exists: "+path);

        MediaCodec enc=null;
        MediaMuxer muxer=null;
        boolean muxStarted=false;
        long durationUs;
        String codec;
        try {
            codec=findQualcommEncoder();
            enc=MediaCodec.createByCodecName(codec);
            MediaFormat fmt=MediaFormat.createVideoFormat(MIME,W,H);
            fmt.setInteger(MediaFormat.KEY_BIT_RATE,W==3840?42000000:20000000);
            fmt.setInteger(MediaFormat.KEY_FRAME_RATE,30);
            fmt.setInteger(MediaFormat.KEY_I_FRAME_INTERVAL,1);
            fmt.setInteger(MediaFormat.KEY_COLOR_FORMAT,
                MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420SemiPlanar);
            enc.configure(fmt,null,null,MediaCodec.CONFIGURE_FLAG_ENCODE);
            enc.start();

            muxer=new MediaMuxer(path,MediaMuxer.OutputFormat.MUXER_OUTPUT_MPEG_4);
            int track=-1, sent=0, encoded=0, muxed=0;
            boolean done=false;
            byte[] frame=new byte[W*H*3/2];
            Arrays.fill(frame,(byte)128);
            MediaCodec.BufferInfo info=new MediaCodec.BufferInfo();
            long until=SystemClock.elapsedRealtime()+TIMEOUT_MS;
            while(!done) {
                if(SystemClock.elapsedRealtime()>=until)
                    throw new IllegalStateException("encode timeout sent="+sent+" encoded="+encoded);
                if(sent<=N) {
                    int i=enc.dequeueInputBuffer(2000);
                    if(i>=0) {
                        if(sent<N) {
                            Arrays.fill(frame,0,W*H,(byte)(30+sent*5));
                            enc.getInputBuffer(i).put(frame);
                        }
                        enc.queueInputBuffer(i,0,sent==N?0:frame.length,
                            sent*FRAME_US,sent==N?EOS:0);
                        sent++;
                    }
                }
                int o=enc.dequeueOutputBuffer(info,2000);
                if(o==MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    if(muxStarted) throw new IllegalStateException("format changed twice");
                    MediaFormat out=enc.getOutputFormat();
                    if(!out.containsKey("csd-0"))
                        throw new IllegalStateException("encoder format missing csd-0");
                    track=muxer.addTrack(out);
                    muxer.start();
                    muxStarted=true;
                } else if(o>=0) {
                    boolean config=(info.flags&CONFIG)!=0;
                    if(!config && info.size>0) {
                        if(!muxStarted) throw new IllegalStateException("sample before format");
                        ByteBuffer data=enc.getOutputBuffer(o);
                        if(data==null) throw new IllegalStateException("null output buffer");
                        data.position(info.offset);
                        data.limit(info.offset+info.size);
                        muxer.writeSampleData(track,data,info);
                        encoded++;
                        muxed++;
                    }
                    enc.releaseOutputBuffer(o,false);
                    if((info.flags&EOS)!=0) done=true;
                }
            }
            if(encoded!=N || muxed!=N)
                throw new IllegalStateException("encoded="+encoded+" muxed="+muxed);
            if(!muxStarted) throw new IllegalStateException("no muxer track");
            muxer.stop();
            muxStarted=false;

            MediaExtractor ex=new MediaExtractor();
            try {
                ex.setDataSource(path);
                int trackIndex=-1;
                for(int i=0; i<ex.getTrackCount(); i++) {
                    if(MIME.equals(ex.getTrackFormat(i).getString(MediaFormat.KEY_MIME))) {
                        trackIndex=i;
                        break;
                    }
                }
                if(trackIndex<0) throw new IllegalStateException("no AVC track");
                ex.selectTrack(trackIndex);
                MediaFormat tf=ex.getTrackFormat(trackIndex);
                String mime=tf.getString(MediaFormat.KEY_MIME);
                if(!MIME.equals(mime)) throw new IllegalStateException("mime="+mime);
                if(!tf.containsKey(MediaFormat.KEY_DURATION))
                    throw new IllegalStateException("track missing duration");
                durationUs=tf.getLong(MediaFormat.KEY_DURATION);
                if(tf.getInteger(MediaFormat.KEY_WIDTH)!=W || tf.getInteger(MediaFormat.KEY_HEIGHT)!=H || Math.abs(durationUs-N*FRAME_US)>FRAME_US) throw new IllegalStateException("duration="+durationUs);
                int maxSize=tf.containsKey(MediaFormat.KEY_MAX_INPUT_SIZE)
                    ? tf.getInteger(MediaFormat.KEY_MAX_INPUT_SIZE) : 0;
                ByteBuffer buf=ByteBuffer.allocate(maxSize>0?maxSize:4*1024*1024);
                int samples=0;
                long prev=-1;
                while(ex.readSampleData(buf,0)>=0) {
                    if(samples>=N) throw new IllegalStateException("more than "+N+" samples");
                    long pts=ex.getSampleTime();
                    if(pts<=prev)
                        throw new IllegalStateException("non-monotonic sample "+samples+" pts="+pts);
                    prev=pts;
                    samples++;
                    if(!ex.advance()) break;
                }
                if(samples!=N) throw new IllegalStateException("samples="+samples);
            } finally {
                ex.release();
            }
            System.out.println("codec="+codec+" mime="+MIME+
                " width="+W+" samples="+N+" durationUs="+durationUs);
        } finally {
            if(enc!=null) {
                try { enc.stop(); } catch(Exception ignored) {}
                enc.release();
            }
            if(muxer!=null) {
                if(muxStarted) {
                    try { muxer.stop(); } catch(Exception ignored) {}
                }
                muxer.release();
            }
        }
    }
}
