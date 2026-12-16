import android.bluetooth.BluetoothAdapter;
import android.os.SystemClock;

public final class BtCheck {
    private static boolean waitState(BluetoothAdapter b,int wanted,int limit) {
        long end=SystemClock.elapsedRealtime()+limit;
        int last=-1;
        do {
            int state=b.getState();
            if(last!=state)System.out.println("adapter state="+state);
            if(state==wanted)return true;
            last=state;
            SystemClock.sleep(300);
        } while(SystemClock.elapsedRealtime()<end);
        return false;
    }
    public static void main(String[] args) {
        BluetoothAdapter b=BluetoothAdapter.getDefaultAdapter();
        if(b==null||b.getState()!=BluetoothAdapter.STATE_OFF){System.out.println("not initially off");return;}
        if(args.length!=1||!"--cycle".equals(args[0]))return;
        try {
            if(!b.enable()){System.out.println("enable rejected");return;}
            try {
                if(waitState(b,BluetoothAdapter.STATE_ON,12000)){
                    SystemClock.sleep(3000);
                    System.out.println("stable="+b.isEnabled());
                }
            } finally {
                if(b.getState()!=BluetoothAdapter.STATE_OFF)b.disable();
                System.out.println("restored="+waitState(b,BluetoothAdapter.STATE_OFF,10000));
            }
        } catch(SecurityException ex) { System.out.println("system UI required"); }
    }
}
