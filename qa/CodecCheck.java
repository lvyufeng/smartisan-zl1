import android.media.*;
import java.nio.ByteBuffer;
import java.util.Arrays;

// In-memory synthetic frames only. No camera, microphone or filesystem access.
public class CodecCheck {
    static final String MIME = "video/avc";
    static final int W=1920, H=1080, N=30;
    static final int EOS=MediaCodec.BUFFER_FLAG_END_OF_STREAM;
    static final int CONFIG=MediaCodec.BUFFER_FLAG_CODEC_CONFIG;

    public static void main(String[] args) throws Exception {
        for (int i=0; i<2; i++) {
            System.out.println("camera "+i+" 1080p profile="+
                CamcorderProfile.hasProfile(i,CamcorderProfile.QUALITY_1080P));
        }
        MediaCodec enc=MediaCodec.createEncoderByType(MIME);
        MediaCodec dec=MediaCodec.createDecoderByType(MIME);
        try {
            System.out.println(enc.getName()+" -> "+dec.getName());
            MediaFormat fmt=MediaFormat.createVideoFormat(MIME,W,H);
            fmt.setInteger(MediaFormat.KEY_BIT_RATE,4000000);
            fmt.setInteger(MediaFormat.KEY_FRAME_RATE,30);
            fmt.setInteger(MediaFormat.KEY_I_FRAME_INTERVAL,1);
            fmt.setInteger(MediaFormat.KEY_COLOR_FORMAT,
                MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420SemiPlanar);
            enc.configure(fmt,null,null,MediaCodec.CONFIGURE_FLAG_ENCODE);
            enc.start();
            int sent=0, encoded=0, decoded=0;
            boolean ready=false, done=false;
            byte[] frame=new byte[W*H*3/2];
            Arrays.fill(frame,(byte)128);
            MediaCodec.BufferInfo info=new MediaCodec.BufferInfo();
            long until=android.os.SystemClock.elapsedRealtime()+12000;
            while (android.os.SystemClock.elapsedRealtime()<until) {
                if (sent<=N) {
                    int i=enc.dequeueInputBuffer(2000);
                    if (i>=0) {
                        if (sent<N) {
                            Arrays.fill(frame,0,W*H,(byte)(30+sent*5));
                            enc.getInputBuffer(i).put(frame);
                        }
                        enc.queueInputBuffer(i,0,sent==N?0:frame.length,sent*33333L,sent==N?EOS:0);
                        sent++;
                    }
                }
                int o=done?-1:enc.dequeueOutputBuffer(info,3000);
                if (o==MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    MediaFormat input=MediaFormat.createVideoFormat(MIME,W,H);
                    MediaFormat out=enc.getOutputFormat();
                    for(String key:new String[]{"csd-0","csd-1"})
                        if(out.containsKey(key)) input.setByteBuffer(key,out.getByteBuffer(key));
                    dec.configure(input,null,null,0);
                    dec.start();
                    ready=true;
                } else if(o>=0) {
                    if((info.flags&CONFIG)==0) {
                        int i=dec.dequeueInputBuffer(500000);
                        if (i<0) throw new IllegalStateException("decoder input timeout");
                        if(info.size>0) {
                            ByteBuffer data=enc.getOutputBuffer(o);
                            dec.getInputBuffer(i).put(data);
                            encoded++;
                        }
                        dec.queueInputBuffer(i,0,info.size,info.presentationTimeUs,info.flags&EOS);
                        done=(info.flags&EOS)!=0;
                    }
                    enc.releaseOutputBuffer(o,false);
                }
                if(ready) {
                    int d=dec.dequeueOutputBuffer(info,done?20000:3000);
                    if(d>=0) {
                        if(info.size>0) decoded++;
                        dec.releaseOutputBuffer(d,false);
                        if((info.flags&EOS)!=0) break;
                    }
                }
            }
            System.out.println("encoded="+encoded+" decoded="+decoded);
            if(encoded!=N || decoded!=N) throw new IllegalStateException("frame count");
        } finally {
            enc.release();
            dec.release();
        }
    }
}
