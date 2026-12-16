package com.android.server.power;

/** The ZL1 LTR579 produces samples roughly every 120 ms while the display is on. */
public final class LuxWindow {
    public static int[] levels() { return new int[]{2,9,26,60,140,320,700,1500}; }
    public static int[] values() { return new int[]{18,32,48,72,99,130,166,207,255}; }
    public static int[] lows()   { return new int[]{15,18,32,48,72,99,130,166,207}; }
    public static int[] highs()  { return new int[]{32,48,72,99,130,166,207,255,255}; }

    public static int[][] bands() {
        int[][] result = new int[values().length][];
        for (int i=0; i<result.length; i++) {
            int[] bounds = levels();
            if (i>0) bounds[i-1] = bounds[i-1]*82/100;
            if (i<bounds.length) bounds[i] += Math.max(1,bounds[i]*18/100);
            result[i]=bounds;
        }
        return result;
    }

    private int direction, count;
    private long since, last;
    private final int[] recent = new int[3];

    public void clear() { direction=0; count=0; }

    public int sample(long now, int lux, int current, int[] bounds, int[] values) {
        if (lux<0 || bounds==null || values==null || values.length!=bounds.length+1) {
            clear();
            return -1;
        }
        int index=0;
        while (index<bounds.length && lux>bounds[index]) index++;
        int delta=values[index]-current;
        if (delta==0) { clear(); return -1; }
        int sign=delta>0?1:-1;
        // Do not count gaps caused by a covered proximity sensor or suspend.
        if (direction!=sign || now<last || now-last>500) {
            clear();
            direction=sign;
            since=now;
        }
        last=now;
        recent[count++%3]=lux;
        if (count<3 || now-since<(sign>0?800:2400)) return -1;
        int a=recent[0], b=recent[1], c=recent[2];
        clear();
        return Math.max(Math.min(a,b),Math.min(Math.max(a,b),c));
    }

    public int accept(int lux, int current, int[] bounds, int[] values) {
        return sample(System.nanoTime()/1000000L,lux,current,bounds,values);
    }
}
