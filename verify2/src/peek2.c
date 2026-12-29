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

  /* duration histograms in units of the local mean tick (reads at offsets -20..-5) */
  long H[2][4][25]={{{0}}}; long tot[2]={0}, skip[2]={0}, other=0;
  uint64_t n0=(val[1000]*64)/46875+2; long j=900;
  for(uint64_t n=n0;;n++){
    uint64_t B=n*46875/64, Bp=(n-1)*46875/64; int L=(B-Bp)==733;
    while(j<N-40 && val[j]<B-22) j++; if(j>=N-40) break;
    long q=j; double s=0; int m=0; while(val[q]<B-4){ s+=len[q]; m++; q++; }
    double mu=s/m; if(m<10) continue;
    long idx[4]={-1,-1,-1,-1}; for(long r=q;r<q+8;r++){ long o=(long)val[r]-(long)B; if(o>=-2&&o<=1) idx[o+2]=r; }
    tot[L]++; if(idx[1]<0) skip[L]++;
    for(int o=0;o<4;o++) if(idx[o]>=0){ int b=(int)(len[idx[o]]/mu*10+0.5); if(b>24)b=24; H[L][o][b]++; }
  }
  for(int L=0;L<2;L++){ printf("beat length %d: beats %ld, B-1 absent %ld\n",732+L,tot[L],skip[L]);
    for(int o=0;o<4;o++){ printf("  offset %+d dur(x0.1 tick):",o-2); for(int b=0;b<25;b++) printf(" %ld",H[L][o][b]); printf("\n"); } }
}
