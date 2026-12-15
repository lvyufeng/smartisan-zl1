import android.content.res.Resources;
import java.util.Arrays;
public class AreaCheck {
    public static void main(String[] args) {
        Resources r = Resources.getSystem();
        int id = r.getIdentifier("text_boom_trigger_area", "array", "android");
        System.out.println(Integer.toHexString(id) + " " + Arrays.toString(r.getStringArray(id)));
    }
}
