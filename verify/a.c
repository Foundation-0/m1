#include "common.h"
#define N (1<<22)
int main(int argc,char**argv){
  pcore(); int use_isb=atoi(argv[1]);
  uint32_t *c=calloc(N+2,4); uint8_t*bad=calloc(N+2,1); memset(c,0,(N+2)*4);memset(bad,0,N+2);
  uint64_t f; __asm__("mrs %0, CNTFRQ_EL0":"=r"(f)); fprintf(stderr,"cntfrq %llu cpu %d\n",f,cpu());
  uint64_t t0=cnt(); while(cnt()==t0); t0++;
  uint64_t prev=t0,x; uint64_t k=0; int ecnt=0,tot=0;
  for(;;){ x= use_isb?cnt():cnt_noisb(); if(x!=prev){ if(x!=prev+1){uint64_t i=prev-t0,j=x-t0; if(i<N)bad[i]=1; if(j<N)bad[j]=1; for(uint64_t q=i;q<=j&&q<N;q++)bad[q]=1;}
        if(cpu()<2)ecnt++; tot++; prev=x; if(x-t0>=N)break;} c[x-t0<N?x-t0:N]++; }
  fprintf(stderr,"ecore frac %f\n",(double)ecnt/tot);
  FILE*o=fopen(argv[2],"wb"); fwrite(&t0,8,1,o); fwrite(c,4,N,o); fwrite(bad,1,N,o); fclose(o);
}
