/* Reconcile the Smartisan zygote-to-installer contract with zl1's policy. */
#include <stdio.h>
#include <assert.h>
#include <sepol/policydb/policydb.h>
static void io_policy(policydb_t *p,const char *path,int write){
 policy_file_t f;
 policy_file_init(&f);
 f.type=PF_USE_STDIO;
 f.fp=fopen(path,write?"wb":"rb");
 assert(f.fp);
 if(!write) assert(!policydb_init(p));
 int rc=write?policydb_write(p,&f):policydb_read(p,&f,0);
 assert(!rc);
 assert(fclose(f.fp)==0);
}
static int access_bit(policydb_t *p,char *target,char *cls,char *perm,int apply){
 type_datum_t *s=hashtab_search(p->p_types.table,"zygote");
 type_datum_t *t=hashtab_search(p->p_types.table,target);
 class_datum_t *c=hashtab_search(p->p_classes.table,cls);
 assert(s&&t&&c);
 perm_datum_t *v=hashtab_search(c->permissions.table,perm);
 if (!v && c->comdatum) v=hashtab_search(c->comdatum->permissions.table,perm);
 assert(v && v->s.value<=32);
 unsigned bit=1U<<(v->s.value-1);
 avtab_key_t k={s->s.value,t->s.value,c->s.value,AVTAB_ALLOWED};
 avtab_datum_t *d=avtab_search(&p->te_avtab,&k);
 if(apply){
    if(!d){avtab_datum_t a={.data=bit};assert(!avtab_insert(&p->te_avtab,&k,&a));}
    else d->data|=bit;
    return 1;
 }
 return d && (d->data & bit);
}
int main(void){
 policydb_t m,x,y;
 io_policy(&m,"audit/m1.normal",0);
 io_policy(&x,"audit/x720.normal",0);
 char *rules[][3]={{"installd_socket","sock_file","write"},{"installd","unix_stream_socket","connectto"}};
 for(int i=0;i<2;i++){
    char **r=rules[i];
    int src=access_bit(&m,r[0],r[1],r[2],0), dst=access_bit(&x,r[0],r[1],r[2],0);
    printf("%s %s %s M1=%d X720=%d\n",r[0],r[1],r[2],src,dst);
    if(src&&!dst) access_bit(&x,r[0],r[1],r[2],1);
 }
 io_policy(&x,"audit/merged.normal",1);
 io_policy(&y,"audit/merged.normal",0);
 for(int i=0;i<2;i++) assert(access_bit(&y,rules[i][0],rules[i][1],rules[i][2],0));
 return 0;
}
