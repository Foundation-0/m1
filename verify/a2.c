#include "common.h"
#define W 8192
#define NW 512
/* windowed capture: histogram stays L1-resident, flushed between windows */
int main(int argc,char**argv){
  pcore(); static uint32_t c[W]; static uint32_t out[NW][W]; static uint64_t st[NW];
  memset(out,0,sizeof out);
  for(int w=0;w<NW;w++){ memset(c,0,sizeof c); uint64_t t0=cnt()+4,x; for(int i=0;i<W;i+=32) __asm__ volatile("prfm pstl1keep,[%0]"::"r"(c+i));
    do x=cnt_noisb(); while(x<t0);
    while((x=cnt_noisb())<t0+W) c[x-t0]++;
    st[w]=t0; memcpy(out[w],c,sizeof c); }
  FILE*o=fopen(argv[1],"wb"); fwrite(st,8,NW,o); fwrite(out,4,(size_t)NW*W,o); fclose(o);
}
