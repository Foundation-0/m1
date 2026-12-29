#include <stdio.h>
#include <stdint.h>
#include <pthread.h>
#include <pthread/qos.h>
static inline uint64_t rd(void){uint64_t v;__asm__ volatile("mrs %0, cntvct_el0":"=r"(v));return v;}
static inline uint64_t rdi(void){uint64_t v;__asm__ volatile("isb\n\tmrs %0, cntvct_el0":"=r"(v)::"memory");return v;}
int main(void){
  pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);
  uint64_t frq; __asm__ volatile("mrs %0, cntfrq_el0":"=r"(frq));
  printf("cntfrq %llu\n",frq);
  for(int variant=0; variant<2; variant++)
  for(int rep=0;rep<3;rep++){
    static long h[256]; for(int i=0;i<256;i++)h[i]=0; long back=0, jumps[8]={0};
    uint64_t prev=rd(); long c=1; long total=0; uint64_t start=prev;
    while(prev-start < 24000000){
      uint64_t v= variant?rdi():rd(); total++;
      if(v==prev){c++;continue;}
      if(v<prev){back++;}
      uint64_t j=v-prev; jumps[j<7?j:7]++;
      h[c<255?c:255]++; prev=v; c=1;
    }
    printf("variant %s: reads %ld (%.2f ns/read) back %ld; jumps1=%ld j2=%ld j3=%ld j7+=%ld\n counts:",variant?"isb":"plain",total,1e9/(double)total,back,jumps[1],jumps[2],jumps[3],jumps[7]);
    for(int i=0;i<256;i++) if(h[i]>5) printf(" %d:%ld",i,h[i]); printf("\n");
  }
}
