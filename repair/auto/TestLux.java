package com.android.server.power;
public class TestLux {
    static final int[] v=LuxWindow.values();
    static final int[][] b=LuxWindow.bands();
    static int step(LuxWindow w, long t, int lux, int i) {
        return w.sample(t,lux,v[i],b[i],v);
    }
    public static void main(String[] args) {
        for(int i=0;i<v.length;i++){
            assert b[i].length==v.length-1;
            assert LuxWindow.lows()[i]<=v[i] && v[i]<=LuxWindow.highs()[i];
            for(int j=1;j<b[i].length;j++)assert b[i][j]>b[i][j-1];
        }
        LuxWindow w=new LuxWindow();
        for(int t=0;t<800;t+=100) assert step(w,t,1800,1)==-1;
        assert step(w,800,200,1)==1800;
        for(int t=900;t<3300;t+=100) assert step(w,t,5,8)==-1;
        assert step(w,3300,5,8)==5;
        for(int t=3400;t<6000;t+=100)assert step(w,t,9+t/100%2,1)==-1;
        for(int t=6000;t<6800;t+=100)assert step(w,t,120,1)==-1;
        assert step(w,7600,120,1)==-1;
        for(int t=7700;t<9000;t+=100)assert step(w,t,t%200==0?2:1600,4)==-1;
        // Exercise every possible transition at the measured 120 ms event interval.
        int[] centers={0,5,16,40,95,225,500,1100,2400};
        for(int i=0;i<v.length;i++) for(int j=0;j<v.length;j++) {
            w.clear();
            int expected=i==j?-1:(j>i?840:2400);
            int fired=-1;
            for(int t=0;t<=3000;t+=120){
                if(step(w,t,centers[j],i)>=0){fired=t; break;}
            }
            assert fired==expected : i+" to "+j+" took "+fired;
        }
        System.out.println("OK: bands, steps, median, jitter, gaps and reversal");
    }
}
