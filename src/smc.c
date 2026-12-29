// Dump every SMC key: name, type, size, attr, raw bytes (unprivileged)
#include <IOKit/IOKitLib.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
typedef struct{uint32_t key;struct{uint8_t a,b,c,d;uint16_t e;}vers;struct{uint16_t v,l;uint32_t c,g,m;}pl;struct{uint32_t size,type;uint8_t attr;}info;uint8_t result,status,data8;uint32_t data32;uint8_t bytes[32];}P;
static io_connect_t c;
static int call(P*i,P*o){size_t s=sizeof *o;return IOConnectCallStructMethod(c,2,i,sizeof *i,o,&s);}
static void f(uint32_t k,char*s){for(int i=0;i<4;i++){s[i]=k>>(24-8*i);if(s[i]<32||s[i]>126)s[i]='?';}s[4]=0;}
int main(int n,char**v){io_service_t s=IOServiceGetMatchingService(0,IOServiceMatching("AppleSMC"));if(IOServiceOpen(s,mach_task_self(),0,&c))return puts("open fail"),1;
 P i={0},o={0};i.key='#KEY';i.data8=9;call(&i,&o);i.info.size=o.info.size;i.data8=5;call(&i,&o);uint32_t N=o.bytes[0]<<24|o.bytes[1]<<16|o.bytes[2]<<8|o.bytes[3];fprintf(stderr,"keys %u\n",N);
 for(uint32_t k=0;k<N;k++){P a={0},b={0};a.data8=8;a.data32=k;if(call(&a,&b))continue;uint32_t key=b.key;P q={0},r={0};q.key=key;q.data8=9;call(&q,&r);uint32_t ty=r.info.type,sz=r.info.size;uint8_t at=r.info.attr;q.info.size=sz;q.data8=5;P z={0};int kr=call(&q,&z);
  char ks[5],ts[5];f(key,ks);f(ty,ts);printf("%s\t%s\t%u\t%02x\t%d/%02x\t",ks,ts,sz,at,kr,z.result);for(uint32_t j=0;j<sz&&j<32;j++)printf("%02x",z.bytes[j]);
  if(!strcmp(ts,"flt ")&&sz==4){float x;memcpy(&x,z.bytes,4);printf("\t%g",x);}puts("");}
}
