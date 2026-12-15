/* Android 6 LP64 lights HAL adapter for LeEco zl1. */
typedef struct module module;
typedef struct light light;
typedef struct {unsigned color; int flash,on,off,mode;} state;
typedef int (*setter)(light*,const state*);
typedef struct {int (*open)(const module*,const char*,light**);} methods;
struct module {
    unsigned tag; unsigned short version,hal;
    const char *id,*name,*author; methods *ops; void *dso;
    unsigned long reserved[25];
};
struct light { unsigned char common[120]; setter set; };
_Static_assert(sizeof(module)==248 && sizeof(light)==128,"expected 64-bit HAL");
extern void *dlopen(const char*,int);
extern void *dlsym(void*,const char*);
extern int strcmp(const char*,const char*);
static setter panel;
static int set_panel(light *l,const state *s){
    if(!s || !panel)return -22;
    state v=*s;
    unsigned level=s->color&255u;
    if(s->color>255u)
        level=(77*((s->color>>16)&255u)+150*((s->color>>8)&255u)+29*level)>>8;
    v.color=(level*4095u+127u)/255u;
    return panel(l,&v);
}
static int open_light(const module *unused,const char *name,light **out){
    (void)unused;
    if(!name||!out)return -22;
    void *d=dlopen("/system/lib64/hw/lights.zl1base.so",2);
    if(!d)return -2;
    module *m=dlsym(d,"HMI");
    if(!m||!m->ops||!m->ops->open)return -22;
    int rc=m->ops->open(m,name,out);
    if(!rc && !strcmp(name,"backlight")){
        if(!*out||!(*out)->set)return -22;
        panel=(*out)->set;
        (*out)->set=set_panel;
    }
    return rc;
}
static methods ops={open_light};
module HMI={0x48574d54,1,0,"lights","Le Pro3 panel adapter","zl1",&ops,0,{0}};
