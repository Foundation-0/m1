// How fast do SMC float keys refresh? Poll each key N times in a tight loop, count distinct changes and intervals.
#include <math.h>
#include <IOKit/IOKitLib.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <mach/mach_time.h>
typedef struct{uint32_t key;struct{uint8_t a,b,c,d;uint16_t e;}vers;struct{uint16_t v,l;uint32_t c,g,m;}pl;struct{uint32_t size,type;uint8_t attr;}info;uint8_t result,status,data8;uint32_t data32;uint8_t bytes[32];}P;
static io_connect_t c;static int call(P*i,P*o){size_t s=sizeof *o;return IOConnectCallStructMethod(c,2,i,sizeof *i,o,&s);}
static int cmp(const void*a,const void*b){double x=*(double*)a,y=*(double*)b;return x<y?-1:x>y;}
int main(int n,char**v){IOServiceOpen(IOServiceGetMatchingService(0,IOServiceMatching("AppleSMC")),mach_task_self(),0,&c);
 for(int a=1;a<n;a++){P q={0},o={0};q.key=v[a][0]<<24|v[a][1]<<16|v[a][2]<<8|v[a][3];uint32_t sz=4;q.info.size=sz;q.data8=5;float last=NAN;uint64_t t0=mach_absolute_time(),tl=t0;int ch=0,N=0;double iv[4096];double mn=1e9,mx=-1e9;
  while(mach_absolute_time()-t0<24000000ull*3){call(&q,&o);N++;float x;memcpy(&x,o.bytes,4);if(x!=last){uint64_t t=mach_absolute_time();if(ch<4096)iv[ch]=(t-tl)/24e3;ch++;tl=t;last=x;if(x<mn)mn=x;if(x>mx)mx=x;}}
  int m=ch<4096?ch:4096;
  qsort(iv,m,8,cmp);printf("%s reads=%d (%.1f us/read) changes=%d median_interval=%.2f ms p10=%.2f range %.4g..%.4g\n",v[a],N,3e6/N,ch,m?iv[m/2]:0,m?iv[m/10]:0,mn,mx);}
}
