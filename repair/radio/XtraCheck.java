import java.io.InputStream;
import java.net.URL;
import javax.net.ssl.HttpsURLConnection;

// No location API, redirects, file output, or changes to the system trust store.
public final class XtraCheck {
    public static void main(String[] args) {
        for (int i=4;i<=6;i++) {
            HttpsURLConnection conn=null;
            try {
                URL url=new URL("https://xtrapath"+i+".izatcloud.net/xtra3grc.bin");
                conn=(HttpsURLConnection)url.openConnection();
                conn.setConnectTimeout(4000);
                conn.setReadTimeout(4000);
                conn.setInstanceFollowRedirects(false);
                conn.setUseCaches(false);
                if(conn.getResponseCode()!=200) {
                    System.out.println(i+" HTTP "+conn.getResponseCode());
                    continue;
                }
                int n=0;
                byte[] buf=new byte[4096];
                try (InputStream in=conn.getInputStream()){
                    int r;
                    while((r=in.read(buf))!=-1){
                        if(n==0 && r>0 && buf[0]!=1)throw new java.io.IOException("unexpected prefix");
                        n+=r;
                        if(n>1000000)throw new java.io.IOException("oversize");
                    }
                }
                System.out.println(i+" HTTPS bytes="+n);
            } catch(Exception ex) {
                System.out.println(i+" "+ex.getClass().getSimpleName());
            } finally {if(conn!=null)conn.disconnect();}
        }
    }
}
