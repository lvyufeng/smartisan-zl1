// LP64 MSM8996 MDP PCC v1.7, matching the M1 calibration library.
// The service only accepts bounded red/blue gains and cannot change brightness.
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <fcntl.h>
extern int __system_property_get(const char*,char*);
extern int __system_property_set(const char*,const char*);
struct rgb { uint32_t c,r,g,b,rg,gb,rb,rgb; };
struct request {
    uint32_t op,pad,version,block,flags;
    uint32_t legacy[3][12];
    struct rgb *payload;
    uint8_t tail[168];
};
_Static_assert(offsetof(struct request,payload)==168 && sizeof(struct request)==344,"MDP ABI");
static int parse(const char *s,int *r,int *b) {
    if(strlen(s)!=11||s[5]!=','||strspn(s,"0123456789,")!=11)return 0;
    return sscanf(s,"%5d,%5d",r,b)==2 && *r>=29000 && *r<=32768 && *b>=29000 && *b<=32768;
}
#ifndef HOST_TEST
extern int __android_log_print(int,const char*,const char*,...);
static int apply(int r,int b) {
    struct rgb rgb[3]={{.r=r},{.g=32768},{.b=b}};
    struct request cfg={.version=13,.block=16,.flags=5,.payload=rgb};
    cfg.legacy[0][1]=r; cfg.legacy[1][2]=32768; cfg.legacy[2][3]=b;
    int fd=open("/dev/graphics/fb0",O_RDWR|O_CLOEXEC);
    if(fd<0)return -errno;
    int rc=ioctl(fd,_IOWR('m',156,struct request),&cfg);
    int result=rc<0?-errno:rc;
    close(fd);return result;
}
int main(void) {
    char last[128]={0},s[128]={0},saved[128]={0};
    int r,b;
    __system_property_get("persist.sys.zl1.rgb",saved);
    int idle=0;
    while(idle<35) {
        if(!__system_property_get("sys.zl1.rgb",s))
            strcpy(s,saved[0]?saved:"32768,32768");
        if(strcmp(last,s)){
            if(!parse(s,&r,&b))return 2;
            int rc=apply(r,b);
            if(rc||!last[0])__android_log_print(4,"Zl1Pcc","apply %d,%d rc=%d",r,b,rc);
            if(rc){__system_property_set("sys.zl1.pcc","failed");return 1;}
            if(!last[0])__system_property_set("sys.zl1.pcc","ready");
            strcpy(last,s);idle=0;
        }
        usleep(16000);idle++;
    }
    if(strcmp(last,saved)&&__system_property_get("sys.zl1.rgb",s)&&!strcmp(last,s))
        __android_log_print(4,"Zl1Pcc","save %s rc=%d",last,__system_property_set("persist.sys.zl1.rgb",last));
    return 0;
}
#else
#include <assert.h>
int main(void) {
 int r,b;
 assert(parse("32768,29000",&r,&b)&&r==32768&&b==29000);
 assert(parse("29000,32768",&r,&b)&&r==29000&&b==32768);
 assert(!parse("00000,32768",&r,&b)&&!parse("32768,32769",&r,&b));
 assert(!parse("32768,12345X",&r,&b)&&!parse("32768,,9040",&r,&b));
 assert(_IOWR('m',156,struct request)==0xc1586d9cUL);
}
#endif
