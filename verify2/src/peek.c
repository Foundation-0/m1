/* exploratory: dump run lengths (reads per counter value) around predicted beat boundaries */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <pthread.h>
#include <pthread/qos.h>
static inline uint64_t rd(void){uint64_t v;__asm__ volatile("mrs %0, cntvct_el0":"=r"(v));return v;}
#define N 6000000
static uint64_t val[N]; static uint32_t len[N];
int main(void){
  pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);
  for(long i=0;i<N;i++){val[i]=0;len[i]=0;}
  uint64_t prev=rd(); uint32_t c=1; long k=0;
  while(k<N){ uint64_t v=rd(); if(v==prev){c++;continue;} val[k]=prev; len[k]=c; k++; prev=v; c=1; }
  /* index 100000.. : print rows around boundaries B=floor(n*46875/64) */
  long printed=0; long hist_off[9]={0}, hist_jump_off[9]={0};
  /* mean length by offset o = v - B, o in -4..4 */
  double sum[9]={0}; long cnt[9]={0};
  for(long i=10;i<N-10;i++){
    uint64_t v=val[i]; uint64_t n=(v*64+46875/2)/46875; uint64_t B=n*46875/64; long o=(long)v-(long)B;
    if(o>=-4&&o<=4){sum[o+4]+=len[i];cnt[o+4]++;}
  }
  printf("offset: mean_reads\n"); for(int o=0;o<9;o++) printf("%d: %.2f (n=%ld)\n",o-4,sum[o]/cnt[o],cnt[o]);
  uint64_t n0=(val[200000]*64)/46875+1;
  for(uint64_t n=n0;n<n0+90;n++){
    uint64_t B=n*46875/64, Bp=(n-1)*46875/64;
    long i=200000; static long j=200000; while(j<N-10 && val[j]<B-3) j++;
    printf("n=%llu len_prev=%llu :",(unsigned long long)(n%64),(unsigned long long)(B-Bp));
    for(long q=j;q<j+7;q++) printf(" %+ld:%u",(long)val[q]-(long)B,len[q]);
    printf("\n");
  }
}
