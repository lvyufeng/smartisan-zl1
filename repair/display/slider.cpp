// Android 6 Smartisan display calibration. Keep neutral colors on hardware composition.
#include <jni.h>
#include <binder/IServiceManager.h>
#include <binder/Parcel.h>
#include <android/log.h>
#include <stdio.h>
#include <string.h>
extern "C" int __system_property_get(const char*,char*);
extern "C" int __system_property_set(const char*,const char*);
using namespace android;
extern "C" JNIEXPORT void JNICALL Java_com_android_settings_Calibration_setColorTemperature(JNIEnv*,jobject,jint r,jint b){
    if(!r&&!b)r=b=32768;
    if(r<29000||b<29000||r>32768||b>32768)return;
    char mode[128]={},value[32],old[128]={};
    __system_property_get("sys.zl1.pcc",mode);
    if(!strcmp(mode,"ready")){
        snprintf(value,sizeof(value),"%d,%d",r,b);
        __system_property_get("sys.zl1.rgb",old);
        if(!strcmp(value,old)||!__system_property_set("sys.zl1.rgb",value))return;
    }
    sp<IBinder> sf=defaultServiceManager()->checkService(String16("SurfaceFlinger"));
    if(!sf.get())return;
    Parcel data,reply;
    data.writeInterfaceToken(String16("android.ui.ISurfaceComposer"));
    bool use=r!=32768||b!=32768;
    data.writeInt32(use);
    if(use)for(int i=0;i<16;i++)data.writeFloat(i==0?r/32768.f:i==10?b/32768.f:(i==5||i==15)?1.f:0.f);
    int rc=sf->transact(1015,data,&reply);
    __android_log_print(4,"ZL1Color","r=%d b=%d rc=%d",r,b,rc);
}
