import android.media.*;
import android.os.Looper;
import android.os.SystemClock;
import java.io.File;
import java.nio.ByteBuffer;

// Re-mux only the synthetic VideoMux test movie. No microphone or camera.
public final class AvMux {
    private static final int RATE=48000, EOS=MediaCodec.BUFFER_FLAG_END_OF_STREAM;
    private static final String AAC="audio/mp4a-latm";

    public static void main(String[] args) throws Exception {
        if (args.length!=2 || new File(args[1]).exists()) throw new IllegalArgumentException();
        if (Looper.getMainLooper()==null) Looper.prepareMainLooper();
        MediaExtractor src=new MediaExtractor();
        MediaCodec enc=MediaCodec.createEncoderByType(AAC);
        MediaMuxer mux=null;
        try {
            src.setDataSource(args[0]);
            src.selectTrack(0);
            mux=new MediaMuxer(args[1], MediaMuxer.OutputFormat.MUXER_OUTPUT_MPEG_4);
            int video=mux.addTrack(src.getTrackFormat(0)), audio=-1;
            MediaFormat f=MediaFormat.createAudioFormat(AAC,RATE,2);
            f.setInteger(MediaFormat.KEY_BIT_RATE,156000);
            f.setInteger(MediaFormat.KEY_AAC_PROFILE,MediaCodecInfo.CodecProfileLevel.AACObjectLC);
            enc.configure(f,null,null,MediaCodec.CONFIGURE_FLAG_ENCODE);
            enc.start();
            byte[] zeros=new byte[4096];
            ByteBuffer frame=ByteBuffer.allocateDirect(2048*1024);
            MediaCodec.BufferInfo info=new MediaCodec.BufferInfo();
            MediaCodec.BufferInfo vi=new MediaCodec.BufferInfo();
            long deadline=SystemClock.elapsedRealtime()+15000;
            boolean done=false;
            int sent=0;
            while (!done) {
                if (SystemClock.elapsedRealtime()>deadline) throw new IllegalStateException("timeout");
                if (sent<=RATE) {
                    int i=enc.dequeueInputBuffer(5000);
                    if (i>=0) {
                        int n=Math.min(1024,RATE-sent);
                        if (n>0) enc.getInputBuffer(i).put(zeros,0,n*4);
                        enc.queueInputBuffer(i,0,n*4,sent*1000000L/RATE,n==0?EOS:0);
                        sent+=n==0?1:n;
                    }
                }
                int o=enc.dequeueOutputBuffer(info,5000);
                if (o==MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    audio=mux.addTrack(enc.getOutputFormat());
                    mux.start();
                } else if (o>=0) {
                    done=(info.flags&EOS)!=0;
                    if (info.size>0 && (info.flags&MediaCodec.BUFFER_FLAG_CODEC_CONFIG)==0) {
                        while(src.getSampleTime()>=0 && (done || src.getSampleTime()<=info.presentationTimeUs)) {
                            frame.clear();
                            int n=src.readSampleData(frame,0);
                            vi.set(0,n,src.getSampleTime(),src.getSampleFlags()&MediaExtractor.SAMPLE_FLAG_SYNC);
                            mux.writeSampleData(video,frame,vi);
                            if(!src.advance()) break;
                        }
                        mux.writeSampleData(audio,enc.getOutputBuffer(o),info);
                    }
                    enc.releaseOutputBuffer(o,false);
                }
            }
            mux.stop();
        } finally {
            src.release();
            enc.release();
            if (mux!=null) mux.release();
        }
        long v=verify(args[1],"video/avc"), a=verify(args[1],AAC);
        System.out.println("duration gap us="+Math.abs(v-a));
        if (Math.abs(v-a)>100000) throw new IllegalStateException("duration gap");
    }

    static long verify(String path,String mime) throws Exception {
        MediaExtractor ex=new MediaExtractor();
        try {
            ex.setDataSource(path);
            for (int i=0;i<ex.getTrackCount();i++) {
                MediaFormat f=ex.getTrackFormat(i);
                if(!mime.equals(f.getString(MediaFormat.KEY_MIME))) continue;
                ex.selectTrack(i);
                int count=0;
                long prev=-1;
                while(ex.getSampleTime()>=0) {
                    if(ex.getSampleTime()<=prev || ++count>100) throw new IllegalStateException("PTS");
                    prev=ex.getSampleTime();
                    if(!ex.advance()) break;
                }
                long d=f.getLong(MediaFormat.KEY_DURATION);
                System.out.println(mime+" count="+count+" durationUs="+d);
                if ((mime.equals(AAC)?count<46:count!=30) || Math.abs(d-1000000)>100000)
                    throw new IllegalStateException("track");
                return d;
            }
            throw new IllegalStateException("missing "+mime);
        } finally { ex.release(); }
    }
}
