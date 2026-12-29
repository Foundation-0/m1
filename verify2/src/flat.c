/* branch-free recorder: store every counter read, analyse run lengths afterwards */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include <pthread/qos.h>
#define N (1u<<25)
int main(void){
  pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);
  uint32_t *a=malloc((size_t)N*4); memset(a,1,(size_t)N*4);
  long F[61]={0}; double tickreads=0; long nt=0, nskip=0, nbound=0; long Bm1=0;
  for(int rep=0;rep<12;rep++){
    uint32_t *p=a, *e=a+N; uint64_t hi;
    __asm__ volatile("mrs %0, cntvct_el0":"=r"(hi));
    __asm__ volatile(
      "1:\n mrs x9, cntvct_el0\n mrs x10, cntvct_el0\n mrs x11, cntvct_el0\n mrs x12, cntvct_el0\n"
      " stp w9,w10,[%0],#8\n stp w11,w12,[%0],#8\n cmp %0,%1\n b.lo 1b\n"
      :"+r"(p):"r"(e):"x9","x10","x11","x12","cc","memory");
    /* run lengths */
    uint64_t base=hi & ~0xffffffffull; uint32_t prev=a[0]; size_t s=0; static uint64_t V[2000000]; static uint32_t L[2000000]; size_t k=0;
    for(size_t i=1;i<N;i++){ if(a[i]!=prev){ uint64_t v=base|prev; if(v+0x80000000ull<hi) v+=1ull<<32; V[k]=v; L[k]=(uint32_t)(i-s); k++; s=i; prev=a[i]; if(k>=2000000)break; } }
    for(size_t q=30;q+30<k;q++){
      uint64_t v=V[q]; uint64_t n=(v*64+46875/2)/46875; uint64_t B=n*46875/64;
      if(v!=B) continue;
      double m=0; for(int r=5;r<25;r++) m+=L[q-r]; m/=20; if(V[q]-V[q-25]>28) continue;
      int len733 = (B-(n-1)*46875/64)==733; nbound++;
      if(V[q-1]==B-2){ nskip++; if(!len733) Bm1++; continue; }
      if(len733) continue;
      int f=(int)(L[q]/m*20+0.5); if(f>60)f=60; F[f]++; tickreads+=m; nt++;
    }
  }
  printf("boundaries %ld, skips %ld (of which in 732-beats %ld), mean reads/tick %.2f\n",nbound,nskip,Bm1,tickreads/nt);
  printf("duration of B in 732-beats (ticks):"); for(int f=0;f<=60;f++) if(F[f]) printf(" %.2f:%ld",f/20.0,F[f]); printf("\n");
}
