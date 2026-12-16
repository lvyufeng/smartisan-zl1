import android.media.CamcorderProfile;
public final class Profiles {
    public static void main(String[] ignored) {
        for(int id=0;id<=1;id++) {
            for(int q:new int[]{1,5,6,8,1001,1006,1008}) {
                if(!CamcorderProfile.hasProfile(id,q)) continue;
                CamcorderProfile p=CamcorderProfile.get(id,q);
                System.out.println("camera="+id+" q="+q+" "+p.videoFrameWidth+"x"+p.videoFrameHeight+
                    " fps="+p.videoFrameRate+" bps="+p.videoBitRate+" audio="+p.audioSampleRate+
                    "/"+p.audioChannels+"/"+p.audioBitRate);
            }
        }
    }
}
