// tick <n> <out> : NO memory traffic. Same loop shape; body is a fixed dependent-ALU delay. Same file format as dram3.
#include "util.h"
int main(int c,char**v){hi();long n=atol(v[1]);uint32_t*T=malloc(n*4);uint8_t*L=malloc(n),*C=malloc(n);memset(T,1,n*4);memset(L,1,n);memset(C,1,n);uint64_t t0=now();
 for(long i=0;i<n;i++){__asm__ volatile("isb");uint64_t a=nowr();uint64_t x=i;__asm__ volatile("isb\n.rept 270\nadd %0,%0,#1\n.endr\nisb":"+r"(x));uint64_t e=nowr();T[i]=e-t0;uint64_t q=e-a;L[i]=q>255?255:q;C[i]=cpu();}
 FILE*f=fopen(v[2],"wb");fwrite(&n,8,1,f);fwrite(T,4,n,f);fwrite(L,1,n,f);fwrite(C,1,n,f);fclose(f);printf("span %.3f s loop %.1f ns hist:",T[n-1]/24e6,T[n-1]/24e6/n*1e9);long h[256]={0};for(long i=0;i<n;i++)h[L[i]]++;for(int i=0;i<256;i++)if(h[i])printf(" %d:%ld",i,h[i]);puts("");}
