import android.media.audiofx.AudioEffect;
public final class Effects {
    public static void main(String[] args) {
        AudioEffect.Descriptor[] list=AudioEffect.queryEffects();
        if(list==null)throw new IllegalStateException("no descriptors");
        int dap=0;
        for(AudioEffect.Descriptor x:list) {
            if("9d4921da-8225-4f29-aefa-39537a04bcaa".equalsIgnoreCase(x.uuid.toString())){
                System.out.println("DAP "+x.name+" / "+x.implementor);
                dap++;
            }
        }
        System.out.println("effects="+list.length+" dap="+dap);
    }
}
