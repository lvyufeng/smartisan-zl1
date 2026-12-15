package org.zl1.remote;
import android.app.*;
import android.content.*;
import android.os.*;
import android.view.*;
import android.widget.*;
import android.util.Log;
import java.io.*;
import java.util.concurrent.*;
public class Remote extends Activity implements ServiceConnection {
 final File gate=new File("/sys/remote/enable");
 volatile IBinder sdk; boolean bound; volatile boolean busy;
 final ExecutorService worker=Executors.newSingleThreadExecutor();
 TextView status; Spinner tv;
 boolean setupBound; volatile boolean active;
 final ServiceConnection setup=new ServiceConnection(){
  public void onServiceConnected(ComponentName n, IBinder b){
   if(!active)return;
   Intent i=new Intent("com.uei.control.IControl").setClassName("com.uei.quicksetsdk.letv","com.uei.control.Service");
   try{if(!bound)bound=bindService(i,Remote.this,BIND_AUTO_CREATE);}catch(SecurityException e){bound=false;}
   if(!bound)say("未能连接原厂服务");
  }
  public void onServiceDisconnected(ComponentName n){sdk=null;}
 };
 void say(final String s){Log.i("Zl1Remote",s);runOnUiThread(new Runnable(){public void run(){status.setText(s);}});}
 public void onServiceConnected(ComponentName n,IBinder b){
  if(!active)return;
  try{if(!"com.uei.control.IControl".equals(b.getInterfaceDescriptor())){say("服务接口不匹配");return;}}
  catch(Exception ex){say("服务异常");return;}
  sdk=b;say(gate.canWrite()?"红外服务已连接 · 等待按键":"已连接，红外供电不可用");
 }
 public void onServiceDisconnected(ComponentName n){sdk=null;say("服务断开，请重新打开");}
 void power(int value)throws IOException{FileOutputStream f=new FileOutputStream(gate);try{f.write(48+value);}finally{f.close();}}
 static int[] pulse(boolean samsung,int cmd){
  if(cmd<0)return new int[]{800,800,800,800,800,800,800,800,800,800,800,800,800,800,800,800,800};
  int code=(samsung?0xe0e00000:0x20df0000)|(cmd<<8)|(255-cmd);
  int[] p=new int[67];p[0]=samsung?4500:9000;p[1]=4500;
  for(int i=0;i<32;i++){p[2+i*2]=560;p[3+i*2]=(code&(1<<(31-i)))==0?560:1690;}
  p[66]=560;return p;
 }
 void send(final int[] p){
  final IBinder b=sdk;if(b==null||busy)return;busy=true;
  worker.execute(new Runnable(){public void run(){
   Parcel data=Parcel.obtain(),out=Parcel.obtain();boolean on=false;
   try{power(1);on=true;Thread.sleep(180);
    data.writeInterfaceToken("com.uei.control.IControl");data.writeInt(38000);data.writeIntArray(p);
    if(!b.transact(18,data,out,0))throw new IOException();
    out.readException();int rc=out.readInt();Thread.sleep(180);say(rc==0?"指令已提交，请看设备反应":"服务返回 "+rc);
   }catch(Exception ex){say("发送失败 "+ex.getClass().getSimpleName());}
   finally{if(on&&!active)try{power(0);}catch(IOException e){say("供电关闭异常");}data.recycle();out.recycle();busy=false;}
  }});
 }
 Button key(String text,final int lg,final int sam){
  Button b=new Button(this);b.setText(text);b.setTextSize(18);b.setAllCaps(false);
  b.setOnClickListener(new View.OnClickListener(){public void onClick(View v){boolean s=tv.getSelectedItemPosition()==1;send(pulse(s,s?sam:lg));}});return b;
 }
 TextView line(String t,int size){TextView v=new TextView(this);v.setText(t);v.setTextSize(size);v.setPadding(0,18,0,18);return v;}
 public void onCreate(Bundle state){
  super.onCreate(state);ScrollView scroll=new ScrollView(this);LinearLayout l=new LinearLayout(this);l.setOrientation(1);int a=(int)(22*getResources().getDisplayMetrics().density);l.setPadding(a,a,a,a);scroll.addView(l);setContentView(scroll);
  l.addView(line("红外遥控",30));status=line("正在连接红外服务…",16);status.setTextColor(0xff00695c);l.addView(status);
  tv=new Spinner(this);tv.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"LG 电视","三星电视"}));l.addView(tv);
  l.addView(key("电源",0x10,0x40));l.addView(key("静音",0x90,0xf0));
  l.addView(key("音量 ＋",0x40,0xe0));l.addView(key("音量 －",0xc0,0xd0));
  l.addView(key("频道 ＋",0x00,0x48));l.addView(key("频道 －",0x80,0x08));
  l.addView(line("用另一台手机的相机对准本机顶部，观察红外灯。部分相机会滤掉红外光。",15));
  l.addView(key("发光测试 · 38 kHz",-1,-1));
 }
 public void onStart(){
  super.onStart();
  active=true;
  try{power(1);}catch(IOException e){say("红外供电失败");return;}
  status.postDelayed(new Runnable(){public void run(){if(!active||setupBound)return;
  Intent i=new Intent("com.uei.control.ISetup").setClassName("com.uei.quicksetsdk.letv","com.uei.control.Service");
  i.putExtra("Port","/dev/ttyHSL1").putExtra("Baudrate",230400);
  try{setupBound=bindService(i,setup,BIND_AUTO_CREATE);}catch(SecurityException e){setupBound=false;}
  if(!setupBound)say("未能连接原厂服务");
  }},220);
 }
 public void onStop(){
  active=false;sdk=null;
  if(bound)unbindService(this);if(setupBound)unbindService(setup);
  setupBound=bound=false;
  if(!busy)try{power(0);}catch(IOException e){say("关闭红外供电失败");}
  super.onStop();
 }
 public void onDestroy(){worker.shutdown();super.onDestroy();}
}
