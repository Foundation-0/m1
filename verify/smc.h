#include <IOKit/IOKitLib.h>
typedef struct{ uint8_t major,minor,build,res; uint16_t rel; } V;
typedef struct{ uint16_t ver,len; uint32_t c,g,m; } PL;
typedef struct{ uint32_t size,type; uint8_t attr; } KI;
typedef struct{ uint32_t key; V v; PL p; KI ki; uint8_t result,status,data8; uint32_t data32; uint8_t bytes[32]; } KD;
_Static_assert(sizeof(KD)==80,"size");
static io_connect_t conn;
static void smc_open(void){ io_service_t s=IOServiceGetMatchingService(0,IOServiceMatching("AppleSMC")); if(IOServiceOpen(s,mach_task_self(),0,&conn)){fprintf(stderr,"smc open fail\n");exit(1);} IOObjectRelease(s); }
static double smc_read(const char*k){ KD in={0},out={0}; size_t n=80; in.key=((uint32_t)k[0]<<24)|(k[1]<<16)|(k[2]<<8)|k[3]; in.data8=9;
  if(IOConnectCallStructMethod(conn,2,&in,80,&out,&n)||out.result) return 0.0/0.0; 
  in.ki.size=out.ki.size; uint32_t ty=out.ki.type; in.data8=5; n=80; memset(&out,0,80);
  if(IOConnectCallStructMethod(conn,2,&in,80,&out,&n)||out.result) return 0.0/0.0;
  if(ty==0x666c7420){float f;memcpy(&f,out.bytes,4);return f;} return 0.0/0.0; }
