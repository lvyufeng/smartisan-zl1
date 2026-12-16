/* Android NDK one-shot sensor event counts. No coordinates or readings saved. */
typedef struct ASensorManager ASensorManager;
typedef struct ASensor ASensor;
typedef struct ASensorEventQueue ASensorEventQueue;
typedef struct ALooper ALooper;
extern ASensorManager *ASensorManager_getInstance(void);
extern const ASensor *ASensorManager_getDefaultSensor(ASensorManager *,int);
extern ALooper *ALooper_prepare(int);
extern ASensorEventQueue *ASensorManager_createEventQueue(ASensorManager*,ALooper*,int,void*,void*);
extern int ASensorEventQueue_enableSensor(ASensorEventQueue*,const ASensor*);
extern int ASensorEventQueue_disableSensor(ASensorEventQueue*,const ASensor*);
extern int ASensorEventQueue_setEventRate(ASensorEventQueue*,const ASensor*,int);
extern long ASensorEventQueue_getEvents(ASensorEventQueue*,void*,unsigned long);
extern int ASensorManager_destroyEventQueue(ASensorManager*,ASensorEventQueue*);
extern int ALooper_pollOnce(int,int*,int*,void**);
extern int printf(const char *,...);
extern int clock_gettime(int,void*);
static long tick(void){long t[2];clock_gettime(1,t);return 1000*t[0]+t[1]/1000000;}
int main(void){
 int nonzero=0,changed=0,forward=0;
 float last[3]={0};
 long long previous=0;
 int ids[]={1,2,4,5,6,8,9,10,11,12,13,15,19}, count[32]={0},rc[32]={0};
 const ASensor* devices[32]={0};
 ASensorManager *m=ASensorManager_getInstance();
 if(!m)return 2;
 ASensorEventQueue *q=ASensorManager_createEventQueue(m,ALooper_prepare(1),1,0,0);
 if(!q)return 3;
 for(unsigned i=0;i<sizeof(ids)/sizeof(int);i++){
  int n=ids[i];devices[n]=ASensorManager_getDefaultSensor(m,n);
  if(devices[n] && n!=19){rc[n]=ASensorEventQueue_enableSensor(q,devices[n]);if(!rc[n]&&n!=5&&n!=8)ASensorEventQueue_setEventRate(q,devices[n],50000);}
 }
 long end=tick()+4000;
 while(tick()<end){
  ALooper_pollOnce(150,0,0,0);
  long buf[32];
  while(ASensorEventQueue_getEvents(q,buf,1)>0){
   int type; __builtin_memcpy(&type,(char*)buf+8,4); if(type>0 && type<32)count[type]++;
   if(type==2){
    // Android ASensorEvent: int64 timestamp, then magnetic vector in microtesla.
    float xyz[3];long long stamp;
    __builtin_memcpy(&stamp,(char*)buf+16,sizeof(stamp));
    __builtin_memcpy(xyz,(char*)buf+24,sizeof(xyz));
    float norm2=xyz[0]*xyz[0]+xyz[1]*xyz[1]+xyz[2]*xyz[2];
    if(norm2>0 && __builtin_isfinite(norm2)){
     if(nonzero && (last[0]!=xyz[0] || last[1]!=xyz[1] || last[2]!=xyz[2]))changed++;
     if(stamp>previous)forward++;
     previous=stamp;nonzero++;
     __builtin_memcpy(last,xyz,sizeof(last));
    }
   }
  }
 }
 for(unsigned i=0;i<sizeof(ids)/sizeof(int);i++){
  int n=ids[i];if(devices[n] && n!=19 && !rc[n]) ASensorEventQueue_disableSensor(q,devices[n]);
  printf("type=%d present=%d rc=%d events=%d\n",n,!!devices[n],rc[n],count[n]);
 }
 printf("mag_valid=%d mag_changed=%d mag_forward=%d\n",nonzero,changed,forward);
 ASensorManager_destroyEventQueue(m,q);
 return 0;
}
