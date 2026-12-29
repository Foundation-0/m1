/* Read-only AppleSMC client: key info (data8=9), read (data8=5), key by index (data8=8).
   usage: smc list | smc log <seconds> <outfile.csv> */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <signal.h>
#include <IOKit/IOKitLib.h>

typedef struct { uint8_t major, minor, build, reserved; uint16_t release; } vers_t;
typedef struct { uint16_t version, length; uint32_t cpu, gpu, mem; } plim_t;
typedef struct { uint32_t dataSize, dataType; uint8_t dataAttributes; } info_t;
typedef struct { uint32_t key; vers_t vers; plim_t plim; info_t info; uint8_t result, status, data8; uint32_t data32; uint8_t bytes[32]; } smc_t;
_Static_assert(sizeof(smc_t)==80,"struct size");

static io_connect_t conn;
static int call(smc_t *in, smc_t *out){ size_t n=sizeof(*out); memset(out,0,n);
  kern_return_t r=IOConnectCallStructMethod(conn,2,in,sizeof(*in),out,&n);
  return (r==KERN_SUCCESS && out->result==0)?0:-1; }
static uint32_t k4(const char*s){return ((uint32_t)(uint8_t)s[0]<<24)|((uint8_t)s[1]<<16)|((uint8_t)s[2]<<8)|(uint8_t)s[3];}
static void s4(uint32_t k,char*s){s[0]=k>>24;s[1]=k>>16;s[2]=k>>8;s[3]=k;s[4]=0;}
static int getinfo(uint32_t key, info_t *ki){ smc_t in={0},out; in.key=key; in.data8=9; if(call(&in,&out))return -1; *ki=out.info; return 0; }
static int readf(uint32_t key, const info_t *ki, float *v){ smc_t in={0},out; in.key=key; in.info.dataSize=ki->dataSize; in.data8=5; if(call(&in,&out))return -1; memcpy(v,out.bytes,4); return 0; }
static inline uint64_t rd(void){uint64_t v;__asm__ volatile("isb\n\tmrs %0, cntvct_el0":"=r"(v)::"memory");return v;}
static volatile sig_atomic_t stop=0; static void on(int s){(void)s;stop=1;}

int main(int argc,char**argv){
  io_service_t svc=IOServiceGetMatchingService(kIOMainPortDefault,IOServiceMatching("AppleSMC"));
  if(!svc){fprintf(stderr,"no AppleSMC\n");return 1;}
  if(IOServiceOpen(svc,mach_task_self(),0,&conn)!=KERN_SUCCESS){fprintf(stderr,"open failed\n");return 1;}
  info_t ci; float dummy; if(getinfo(k4("#KEY"),&ci)){fprintf(stderr,"#KEY info fail\n");return 1;}
  smc_t in={0},out; in.key=k4("#KEY"); in.info.dataSize=ci.dataSize; in.data8=5; if(call(&in,&out)){fprintf(stderr,"#KEY read fail\n");return 1;}
  uint32_t nkeys=((uint32_t)out.bytes[0]<<24)|(out.bytes[1]<<16)|(out.bytes[2]<<8)|out.bytes[3];
  static uint32_t keys[1024]; static info_t infos[1024]; int m=0;
  for(uint32_t i=0;i<nkeys && m<1024;i++){ smc_t a={0},b; a.data8=8; a.data32=i; if(call(&a,&b))continue;
    char s[5]; s4(b.key,s); if(s[0]!='T')continue; info_t ki; if(getinfo(b.key,&ki))continue;
    if(ki.dataType!=k4("flt ")||ki.dataSize!=4)continue; if(readf(b.key,&ki,&dummy))continue; keys[m]=b.key; infos[m]=ki; m++; }
  int tv=-1; for(int i=0;i<m;i++) if(keys[i]==k4("TVV0")) tv=i;
  if(argc<2||!strcmp(argv[1],"list")){ printf("total keys %u, float T keys %d, TVV0 index %d\n",nkeys,m,tv);
    for(int i=0;i<m;i++){char s[5];s4(keys[i],s);float v;readf(keys[i],&infos[i],&v);printf("%s=%.2f ",s,v);} printf("\n"); return 0; }
  if(argc<4||tv<0){fprintf(stderr,"usage: smc log seconds out.csv\n");return 2;}
  signal(SIGTERM,on); signal(SIGINT,on);
  double secs=atof(argv[2]); FILE*f=fopen(argv[3],"w"); if(!f){perror("out");return 1;}
  fprintf(f,"ticks,TVV0"); for(int i=0;i<m;i++){char s[5];s4(keys[i],s);fprintf(f,",%s",s);} fprintf(f,"\n");
  /* TVV0 every 100 ms; all T keys on every 5th row (500 ms), blank otherwise */
  uint64_t t0=rd(); long row=0;
  while(!stop && (rd()-t0)<(uint64_t)(secs*24e6)){
    float v; uint64_t t=rd(); if(readf(keys[tv],&infos[tv],&v)) v=-999; fprintf(f,"%llu,%.5f",(unsigned long long)t,v);
    if(row%5==0){ for(int i=0;i<m;i++){float w; if(readf(keys[i],&infos[i],&w)) w=-999; fprintf(f,",%.4f",w);} }
    fprintf(f,"\n"); row++;
    uint64_t next=t0+(uint64_t)row*2400000ull; uint64_t now=rd(); if(next>now) usleep((useconds_t)((next-now)/24));
  }
  fclose(f); IOServiceClose(conn); return 0;
}
