import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioTrack;

/** Output-only routing test. Sends zero-valued samples, never opens a microphone. */
public final class SilentRoute {
    public static void main(String[] args) throws Exception {
        int rate=48000;
        int channels=AudioFormat.CHANNEL_OUT_STEREO;
        int format=AudioFormat.ENCODING_PCM_16BIT;
        int min=AudioTrack.getMinBufferSize(rate,channels,format);
        if(min<=0)throw new IllegalStateException("buffer size "+min);
        AudioTrack track=new AudioTrack(AudioManager.STREAM_MUSIC,rate,channels,format,
                                        Math.max(19200,min),AudioTrack.MODE_STREAM);
        try {
            if(track.getState()!=AudioTrack.STATE_INITIALIZED)throw new IllegalStateException("init");
            byte[] zeros=new byte[4800*4];
            track.play();
            for(int i=0;i<32;i++){
                int offset=0;
                while(offset<zeros.length){
                    int n=track.write(zeros,offset,zeros.length-offset);
                    if(n<=0)throw new IllegalStateException("write "+n);
                    offset+=n;
                }
            }
            System.out.println("stereo rate="+track.getSampleRate()+" channels="+track.getChannelCount()
                +" frames="+track.getPlaybackHeadPosition());
            track.stop();
        } finally {track.release();}
    }
}
