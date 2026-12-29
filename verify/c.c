#include "common.h"
#include "smc.h"
#include <stdatomic.h>
#include <arm_neon.h>
static atomic_int go; static _Atomic int cond=-1; static _Atomic uint64_t iters[4];
static void*work(void*a){ int id=(intptr_t)a; pcore();
  while(atomic_load(&go)){ int c=atomic_load(&cond); if(c<0){usleep(2000);continue;}
    uint8x16_t z=vdupq_n_u8(0),o=vdupq_n_u8(255); uint8x16_t a0=z,a1=z,b0=z,b1=z;
    /* 0: zeros (A), 1: zeros again (A/A null), 2: groups alternate 0 / ones, 3: constant ones (weight, no switching) */
    if(c==2){b0=o;b1=z;} if(c==3){a0=a1=b0=b1=o;}
    uint64_t n=4096;
    __asm__ volatile(
     "1:\n"
     ".rept 8\n"
     "eor v4.16b,%1.16b,%2.16b\n eor v5.16b,%1.16b,%2.16b\n eor v6.16b,%1.16b,%2.16b\n eor v7.16b,%1.16b,%2.16b\n"
     "eor v16.16b,%3.16b,%4.16b\n eor v17.16b,%3.16b,%4.16b\n eor v18.16b,%3.16b,%4.16b\n eor v19.16b,%3.16b,%4.16b\n"
     ".endr\n subs %0,%0,#1\n b.ne 1b\n"
     :"+r"(n):"w"(a0),"w"(a1),"w"(b0),"w"(b1):"v4","v5","v6","v7","v16","v17","v18","v19","cc");
    atomic_fetch_add(&iters[id],4096);
  } return 0; }
static double now(void){return cnt()/24e6;}
int main(int argc,char**argv){
  int reps=atoi(argv[1]); unsigned seed=atoi(argv[2]); srand(seed); smc_open();
  int order[64],N=reps*4; for(int i=0;i<N;i++)order[i]=i%4; for(int i=N-1;i>0;i--){int j=rand()%(i+1),t=order[i];order[i]=order[j];order[j]=t;}
  go=1; pthread_t th[4]; for(int i=0;i<4;i++)pthread_create(&th[i],0,work,(void*)(intptr_t)i);
  cond=0; usleep(2000000);
  for(int b=0;b<N;b++){ cond=order[b]; usleep(1500000);
    uint64_t i0=iters[0]+iters[1]+iters[2]+iters[3]; double t0=now(); double p=0,z=0; int n=0;
    while(now()-t0<2.5){ p+=smc_read("PSVR"); z+=smc_read("PZC0"); n++; usleep(100000);} 
    uint64_t i1=iters[0]+iters[1]+iters[2]+iters[3];
    printf("%d %d %.5f %.5f %.4f\n",b,order[b],p/n,z/n,(i1-i0)*64/(now()-t0)/1e9); fflush(stdout); }
  go=0; for(int i=0;i<4;i++)pthread_join(th[i],0);
}
