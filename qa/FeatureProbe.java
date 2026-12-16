import android.os.IBinder;
import java.lang.reflect.InvocationTargetException;

// Read-only API 23 shell probe. Queries capabilities only; no camera/IR use.
public final class FeatureProbe {
    public static void main(String[] args) {
        System.out.println("hasIrEmitter=" + ir());
        for (int id=0; id<2; id++)
            for (int api=1; api<=2; api++)
                System.out.println("supportsCameraApi("+id+","+api+")=" + camera(id,api));
    }

    static String ir() {
        try {
            return String.valueOf(Class.forName("android.hardware.IConsumerIrService")
                .getMethod("hasIrEmitter").invoke(service(
                    "android.hardware.IConsumerIrService$Stub", "consumer_ir")));
        } catch (Throwable t) {
            return fail(t);
        }
    }

    static String camera(int id, int api) {
        try {
            return String.valueOf(Class.forName("android.hardware.ICameraService")
                .getMethod("supportsCameraApi", int.class, int.class)
                .invoke(service("android.hardware.ICameraService$Stub", "media.camera"),
                    id, api));
        } catch (Throwable t) {
            return fail(t);
        }
    }

    static Object service(String stub, String name) throws Exception {
        IBinder b = (IBinder)Class.forName("android.os.ServiceManager")
            .getMethod("getService", String.class).invoke(null, name);
        return Class.forName(stub).getMethod("asInterface", IBinder.class)
            .invoke(null, b);
    }

    static String fail(Throwable t) {
        while (t instanceof InvocationTargetException && t.getCause() != null)
            t = t.getCause();
        return t.getClass().getName();
    }
}
