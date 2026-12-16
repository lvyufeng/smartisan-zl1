import android.os.Bundle;
import android.os.IBinder;
import android.location.LocationManager;
import java.lang.reflect.Method;

// Android 6 shell probe. Request one assistance refresh without a location fix.
// The service enforces the caller's permissions. Acceptance is not injection success.
public final class AssistCheck {
    public static void main(String[] args) throws Exception {
        IBinder binder = (IBinder)Class.forName("android.os.ServiceManager")
            .getMethod("getService",String.class).invoke(null,"location");
        Object service = Class.forName("android.location.ILocationManager$Stub")
            .getMethod("asInterface",IBinder.class).invoke(null,binder);
        Method send = Class.forName("android.location.ILocationManager")
            .getMethod("sendExtraCommand",String.class,String.class,Bundle.class);
        System.out.println("force_xtra_injection accepted="+send.invoke(
            service,LocationManager.GPS_PROVIDER,"force_xtra_injection",null));
    }
}
