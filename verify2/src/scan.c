/* Full-coverage scan: every tick in each block is checked, with no assumption about where events fall.
   usage: scan <blocks> <out_prefix> <mode>   mode: single | pp (two P-core observers) | pe (P + E)
   Output <prefix>.<obs>.ev : records {uint64 v, uint32 kind, uint32 ratio_x1000}; kind 1 = value v seen >=1.6x as long as neighbours,
   2 = value v never seen (jump of exactly 2). <prefix>.<obs>.cov : records {uint64 first, uint64 last} of cleanly analysed stretches. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include <pthread/qos.h>
#include "cnt.h"
#define N (1u<<23)
typedef struct{uint64_t v; uint32_t kind, ratio;} ev_t;
typedef struct{int id, qos, blocks; const char*prefix; uint64_t start0;} arg_t;
static int cmpu(const void*a,const void*b){return (int)(*(const uint32_t*)a)-(int)(*(const uint32_t*)b);}
static void*run(void*p){
  arg_t*A=p; pthread_set_qos_class_self_np(A->qos,0);
  uint32_t*buf=malloc((size_t)N*4); memset(buf,1,(size_t)N*4);
  uint64_t*V=malloc(sizeof(uint64_t)*N/4); uint32_t*L=malloc(4*(size_t)N/4);
  char nm[512]; snprintf(nm,sizeof nm,"%s.%d.ev",A->prefix,A->id); FILE*fe=fopen(nm,"wb");
  snprintf(nm,sizeof nm,"%s.%d.cov",A->prefix,A->id); FILE*fc=fopen(nm,"wb");
  if(!fe||!fc){perror("open");exit(1);}
  for(int b=0;b<A->blocks;b++){
    /* all observers start block b at the same counter value */
    uint64_t go=A->start0+(uint64_t)b*4800000ull; while(rd()<go){}
    uint64_t hi=rd(); capture(buf,buf+N);
    size_t k=0,s=0; uint32_t prev=buf[0];
    for(size_t i=1;i<N;i++) if(buf[i]!=prev){ int32_t d=(int32_t)(prev-(uint32_t)hi); V[k]=hi+(int64_t)d; L[k]=(uint32_t)(i-s); k++; s=i; prev=buf[i]; if(k>=N/4)break; }
    if(k<100) continue;
    /* drop first (partial) run; analyse in stretches free of disturbances */
    uint64_t first=0,last=0; int open=0;
    for(size_t q=12;q+12<k;q++){
      uint32_t w[16]; int m=0; for(int r=-8;r<=8;r++) if(r) w[m++]=L[q+r];
      qsort(w,16,4,cmpu); double med=(w[7]+w[8])/2.0; double ratio=L[q]/med;
      uint64_t jump=V[q]-V[q-1];
      int bad = jump>2 || jump<1 || ratio>2.4 || ratio<0.6 || (V[q+8]-V[q-8])>18 || med<8;
      if(bad){ if(open){uint64_t c[2]={first,last}; fwrite(c,8,2,fc); open=0;} continue; }
      if(!open){first=V[q];open=1;} last=V[q];
      if(jump==2){ double a=L[q-1]/med, c=L[q]/med, mn=a<c?a:c; ev_t e={V[q]-1,2,(uint32_t)(mn*1000)}; fwrite(&e,sizeof e,1,fe); }
      if(ratio>=1.6){ ev_t e={V[q],1,(uint32_t)(ratio*1000)}; fwrite(&e,sizeof e,1,fe); }
    }
    if(open){uint64_t c[2]={first,last}; fwrite(c,8,2,fc);}
  }
  fclose(fe); fclose(fc); return 0;
}
int main(int argc,char**argv){
  if(argc<4){fprintf(stderr,"usage\n");return 2;}
  int blocks=atoi(argv[1]); int two=strcmp(argv[3],"single");
  arg_t A[2]; pthread_t t[2]; uint64_t st=rd()+24000000ull;
  for(int i=0;i<(two?2:1);i++){ A[i]=(arg_t){i,QOS_CLASS_USER_INTERACTIVE,blocks,argv[2],st}; if(i==1&&!strcmp(argv[3],"pe"))A[i].qos=QOS_CLASS_BACKGROUND; pthread_create(&t[i],0,run,&A[i]); }
  for(int i=0;i<(two?2:1);i++) pthread_join(t[i],0);
  return 0;
}
