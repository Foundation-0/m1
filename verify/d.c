#include "common.h"
#include "smc.h"
#include <Accelerate/Accelerate.h>
#include <arm_neon.h>
#include <stdatomic.h>
static atomic_int stop; static int kind; static _Atomic long work_units; static _Atomic long cpuhist[10];
static void*th(void*a){ pcore();
  if(kind==0){ int n=512; double*A=malloc(n*n*8),*B=malloc(n*n*8),*C=malloc(n*n*8); for(int i=0;i<n*n;i++){A[i]=1.0+(i%7)*1e-3;B[i]=0.5;C[i]=0;}
    while(!stop){ cblas_dgemm(CblasRowMajor,CblasNoTrans,CblasNoTrans,n,n,n,1.0,A,n,B,n,0.0,C,n); work_units++; cpuhist[cpu()%10]++; } free(A);free(B);free(C);
  } else { float32x4_t x[8]; float32x4_t m=vdupq_n_f32(0.999999f),c=vdupq_n_f32(1e-6f); for(int i=0;i<8;i++)x[i]=vdupq_n_f32(i+1);
    while(!stop){ for(int k=0;k<200000;k++){ for(int i=0;i<8;i++) x[i]=vfmaq_f32(c,x[i],m); __asm__ volatile("":"+w"(x[0]),"+w"(x[1]),"+w"(x[2]),"+w"(x[3]),"+w"(x[4]),"+w"(x[5]),"+w"(x[6]),"+w"(x[7])); } work_units++; cpuhist[cpu()%10]++; } }
  return 0; }
static const char*K[]={"Tp08","Tp0S","Tp00","Tp04","Tp0C","Tp0G","Tp0K","Tp0O","Tp0W","Tp0a"};
static void temps(double*t){ for(int i=0;i<10;i++)t[i]=0; for(int r=0;r<3;r++){ for(int i=0;i<10;i++)t[i]+=smc_read(K[i])/3; usleep(350000);} }
int main(int argc,char**argv){ smc_open(); /* args: rep then condition order */
  const char*nm[]={"dgemm2","fma8","fma2","idle"};
  for(int a=2;a<argc;a++){ int c=atoi(argv[a]); sleep(11); double b[10],e[10]; temps(b);
    stop=0; work_units=0; memset(cpuhist,0,sizeof cpuhist); int nt=c==0?2:c==1?8:c==2?2:0; kind=c==0?0:1; pthread_t t[8]; for(int i=0;i<nt;i++)pthread_create(&t[i],0,th,0);
    usleep(4000000); temps(e); stop=1; for(int i=0;i<nt;i++)pthread_join(t[i],0);
    printf("%s %s %ld",argv[1],nm[c],(long)work_units); for(int i=0;i<10;i++)printf(" %.3f",e[i]-b[i]); for(int i=0;i<10;i++)printf(" %.2f",b[i]); printf(" cpus"); for(int i=0;i<10;i++)printf(" %ld",(long)cpuhist[i]); printf("\n"); fflush(stdout); }
}
