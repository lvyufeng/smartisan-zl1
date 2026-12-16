import android.media.*;
import android.os.SystemClock;
import java.nio.ByteBuffer;

// Decode the two synthetic tracks independently. No rendering or playback.
public final class PlayCheck {
    public static void main(String[] args) throws Exception {
        for (String path:args) {
            decode(path,"video/avc");
            decode(path,"audio/mp4a-latm");
        }
    }

    static void decode(String path,String mime) throws Exception {
        MediaExtractor src=new MediaExtractor();
        MediaCodec dec=null;
        try {
            src.setDataSource(path);
            int i=0;
            while (i<src.getTrackCount() && !mime.equals(src.getTrackFormat(i).getString(MediaFormat.KEY_MIME))) i++;
            if(i==src.getTrackCount()) throw new IllegalStateException("track missing");
            src.selectTrack(i);
            MediaFormat fmt=src.getTrackFormat(i);
            dec=MediaCodec.createDecoderByType(mime);
            dec.configure(fmt,null,null,0);
            dec.start();
            boolean sent=false,done=false;
            int frames=0,bytes=0;
            long until=SystemClock.elapsedRealtime()+15000;
            MediaCodec.BufferInfo info=new MediaCodec.BufferInfo();
            while(!done) {
                if(SystemClock.elapsedRealtime()>until) throw new IllegalStateException("timeout");
                if(!sent) {
                    int in=dec.dequeueInputBuffer(3000);
                    if(in>=0) {
                        ByteBuffer buf=dec.getInputBuffer(in);
                        buf.clear();
                        int n=src.readSampleData(buf,0);
                        if(n<0) {
                            dec.queueInputBuffer(in,0,0,0,MediaCodec.BUFFER_FLAG_END_OF_STREAM);
                            sent=true;
                        } else {
                            dec.queueInputBuffer(in,0,n,src.getSampleTime(),0);
                            src.advance();
                        }
                    }
                }
                int out=dec.dequeueOutputBuffer(info,4000);
                if(out>=0) {
                    done=(info.flags&MediaCodec.BUFFER_FLAG_END_OF_STREAM)!=0;
                    if(info.size>0) {
                        frames++;
                        bytes+=info.size;
                    }
                    dec.releaseOutputBuffer(out,false);
                }
            }
            System.out.println(dec.getName()+" decoded="+frames+" bytes="+bytes);
            if(mime.startsWith("video")?frames!=30:bytes<184320)
                throw new IllegalStateException("incomplete output");
        } finally {
            if(dec!=null) dec.release();
            src.release();
        }
    }
}
