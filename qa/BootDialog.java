import android.content.Context;
import android.os.Bundle;
import android.os.Looper;
import java.lang.reflect.*;

public final class BootDialog {
    public static void main(String[] args) {
        try {
            Looper.prepareMainLooper();
            Class<?> at = Class.forName("android.app.ActivityThread");
            Object thread = at.getMethod("systemMain").invoke(null);
            Context ctx = (Context) at.getMethod("getSystemContext").invoke(thread);
            android.content.res.Resources res=ctx.getResources();
            Object am=ctx.getAssets();
            Method get=am.getClass().getDeclaredMethod("getPooledStringForCookie",int.class,int.class);
            get.setAccessible(true);
            for (int id : new int[]{0x206006b,0x202032d,0x202032e,0x1080721}) {
                android.util.TypedValue v = new android.util.TypedValue();
                res.getValue(id, v, true);
                String pooled=String.valueOf(get.invoke(am,v.assetCookie,v.data));
                if (!pooled.contentEquals(v.string)) throw new IllegalStateException("mismatch "+id);
                System.out.println("id="+Integer.toHexString(id)+" cookie="+v.assetCookie+" data="+v.data+" match");
            }
            System.out.println("POOL PASS");
            System.out.println("Doze="+res.getBoolean(0x1120017));
            for(int id:new int[]{0x1040027,0x1040029,0x104002a})
                System.out.println("provider="+res.getString(id));
            for(String name:new String[]{"config_autoBrightnessLcdBacklightValues","text_boom_trigger_area"}) {
                int id=res.getIdentifier(name,"array","android");
                System.out.println(name+"="+(name.startsWith("config") ?
                    java.util.Arrays.toString(res.getIntArray(id)):java.util.Arrays.toString(res.getStringArray(id))));
            }
            // A shell process is not a registered UI app. Boot is the authoritative test.
            if(args.length==0 || !"--dialog".equals(args[0])) return;
            Class<?> cls = Class.forName("smartisanos.app.SmartisanProgressDialog");
            Constructor<?> ctor = cls.getDeclaredConstructor(Context.class);
            ctor.setAccessible(true);
            Object dialog = ctor.newInstance(ctx);
            Method onCreate = findOnCreate(cls);
            onCreate.invoke(dialog, (Bundle) null);
            System.out.println("DIALOG PASS");
        } catch (Throwable t) {
            while (t.getCause() != null) { System.out.println(t.getClass().getName()); t=t.getCause(); }
            System.out.println(t);
            StackTraceElement[] st = t.getStackTrace();
            for (int i = 0; i < st.length && i < 8; i++) System.out.println("\tat " + st[i]);
            System.exit(1);
        }
    }

    private static Method findOnCreate(Class<?> c) throws NoSuchMethodException {
        for (; c != null; c = c.getSuperclass()) {
            try {
                Method m = c.getDeclaredMethod("onCreate", Bundle.class);
                m.setAccessible(true);
                return m;
            } catch (NoSuchMethodException ignored) {}
        }
        throw new NoSuchMethodException("onCreate(Bundle)");
    }
}
