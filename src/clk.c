// clk <seconds> <out> : race the 32.768 kHz RTC (SMC CLKM) and SMC microsecond clock (CLKU) against the 24 MHz crystal and system wall time
#include "util.h"
#include <IOKit/IOKitLib.h>
#include <time.h>
#include <sys/timex.h>
typedef struct{uint32_t key;struct{uint8_t a,b,c,d;uint16_t e;}vers;struct{uint16_t v,l;uint32_t c,g,m;}pl;struct{uint32_t size,type;uint8_t attr;}info;uint8_t result,status,data8;uint32_t data32;uint8_t bytes[32];}P;
int main(int n,char**v){io_connect_t c;IOServiceOpen(IOServiceGetMatchingService(0,IOServiceMatching("AppleSMC")),mach_task_self(),0,&c);hi();FILE*f=fopen(v[2],"w");uint64_t e=now()+(uint64_t)(atof(v[1])*24e6);struct timex tx={0};ntp_adjtime(&tx);printf("ntp freq %.4f ppm status %x maxerr %ld us esterr %ld\n",tx.freq/65536.0,tx.status,tx.maxerror,tx.esterror);
 while(now()<e){for(int k=0;k<2;k++){P q={0},o={0};q.key=k?'CLKU':'CLKM';q.info.size=k?8:6;q.data8=5;size_t s=sizeof o;uint64_t a=now();IOConnectCallStructMethod(c,2,&q,sizeof q,&o,&s);uint64_t b=now();uint64_t x=0;memcpy(&x,o.bytes,k?8:6);struct timespec ts;clock_gettime(CLOCK_REALTIME,&ts);fprintf(f,"%d %llu %llu %llu %lld\n",k,a,b,x,ts.tv_sec*1000000000ll+ts.tv_nsec);}usleep(8000);}}
