/* Contiguous transition recorder on two P cores at once: every counter value and its read count, no gaps by design.
   usage: full <blocks> <prefix> ; each block is 6e6 transitions (0.25 s). Output <prefix>.<block>.<obs>: uint64 first value, then records {uint32 value-first, uint32 reads}. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <pthread.h>
#include <pthread/qos.h>
#include "cnt.h"
#define N 6000000
typedef struct{uint32_t v,c;} rec_t;
typedef struct{int obs; uint64_t go; rec_t*r; uint64_t first; long n;} arg_t;
static void*run(void*p){ arg_t*A=p; pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);
  while(rd()<A->go){}
  /* branch-free run lengths: every read does the same work, so long ticks are timed fairly */
  uint64_t first=rd(); A->first=first; uint32_t *dst=(uint32_t*)A->r;
  __asm__ volatile(
    "mov x10, %[first]\n mov w11, #0\n mov w12, #1\n mov x13, #0\n"
    "1:\n mrs x9, cntvct_el0\n"
    " cmp x9, x10\n csinc w11, w12, w11, ne\n cinc x13, x13, ne\n mov x10, x9\n"
    " sub x14, x9, %[first]\n add x15, %[p], x13, lsl #3\n stp w14, w11, [x15]\n"
    " cmp x13, %[n]\n b.lo 1b\n"
    :: [first]"r"(first), [p]"r"(dst), [n]"r"((uint64_t)(N-1))
    : "x9","x10","x11","x12","x13","x14","x15","cc","memory");
  long k=N-1;
  A->n=k; return 0; }
int main(int argc,char**argv){
  if(argc<3) return 2; int blocks=atoi(argv[1]);
  arg_t A[2]; for(int i=0;i<2;i++){A[i].obs=i; A[i].r=malloc(sizeof(rec_t)*N); memset(A[i].r,1,sizeof(rec_t)*N);}
  for(int b=0;b<blocks;b++){ pthread_t t[2]; uint64_t go=rd()+2400000;
    for(int i=0;i<2;i++){A[i].go=go; pthread_create(&t[i],0,run,&A[i]);}
    for(int i=0;i<2;i++) pthread_join(t[i],0);
    for(int i=0;i<2;i++){ char nm[512]; snprintf(nm,sizeof nm,"%s.%d.%d",argv[2],b,i); FILE*f=fopen(nm,"wb"); if(!f)return 1; fwrite(&A[i].first,8,1,f); fwrite(A[i].r,sizeof(rec_t),(size_t)A[i].n,f); fclose(f); }
  }
  return 0; }
