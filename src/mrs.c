#include "util.h"
#include <signal.h>
#include <setjmp.h>
extern char stubs[];static sigjmp_buf J;static void h(int s){siglongjmp(J,s);}
int main(){signal(SIGILL,h);signal(SIGTRAP,h);signal(SIGBUS,h);signal(SIGSEGV,h);int ok=0;for(int i=0;i<2048;i++){int s=sigsetjmp(J,1);if(s)continue;uint64_t(*f)(void)=(void*)(stubs+8*i);uint64_t a=f();usleep(1000);uint64_t b=f();ok++;printf("s3_3_c%d_c%d_%d = %016llx %s\n",i>>7,(i>>3)&15,i&7,a,a!=b?"CHANGES":"");}printf("%d of 2048 readable\n",ok);}
