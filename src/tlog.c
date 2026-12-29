// tlog <seconds> <key>... : SMC temperatures twice a second, stamped with CNTVCT. Read-only.
#include <IOKit/IOKitLib.h>
#include "util.h"
typedef struct{uint32_t key;struct{uint8_t a,b,c,d;uint16_t e;}vers;struct{uint16_t v,l;uint32_t c,g,m;}pl;struct{uint32_t size,type;uint8_t attr;}info;uint8_t result,status,data8;uint32_t data32;uint8_t bytes[32];}P;
int main(int n,char**v){io_connect_t c;IOServiceOpen(IOServiceGetMatchingService(0,IOServiceMatching("AppleSMC")),mach_task_self(),0,&c);uint64_t end=now()+(uint64_t)(atof(v[1])*24e6);setvbuf(stdout,0,_IOFBF,1<<20);
 printf("cntvct");for(int a=2;a<n;a++)printf(",%s",v[a]);puts("");
 while(now()<end){printf("%llu",(unsigned long long)now());for(int a=2;a<n;a++){P q={0},o={0};q.key=v[a][0]<<24|v[a][1]<<16|v[a][2]<<8|v[a][3];q.info.size=4;q.data8=5;size_t s=sizeof o;IOConnectCallStructMethod(c,2,&q,sizeof q,&o,&s);float x;memcpy(&x,o.bytes,4);printf(",%.3f",x);}puts("");usleep(500000);}}
