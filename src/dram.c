// dram <n_loads> <outfile> <line_index> : flush+reload one line; log (timestamp, latency ticks, cpu) of every load
#include "util.h"
int main(int c,char**v){hi();long n=atol(v[1]);char*b=mmap(0,1<<24,3,MAP_ANON|MAP_PRIVATE,-1,0);memset(b,1,1<<24);uint32_t*T=malloc(n*4);uint8_t*L=malloc(n),*C=malloc(n);char*p=b+atoi(v[3])*128;uint64_t t0=now();
 for(long i=0;i<n;i++){__asm__ volatile("dc civac,%0\ndsb sy\nisb"::"r"(p):"memory");uint64_t a=nowr();__asm__ volatile("isb");uint64_t x=*(volatile uint64_t*)p;__asm__ volatile("eor %0,%0,%0\nadd %0,%0,%0\ndsb ld\nisb":"+r"(x));uint64_t e=nowr();T[i]=(uint32_t)(e-t0);uint64_t d=e-a;L[i]=d>255?255:d;C[i]=cpu();}
 FILE*f=fopen(v[2],"wb");fwrite(&n,8,1,f);fwrite(T,4,n,f);fwrite(L,1,n,f);fwrite(C,1,n,f);fclose(f);printf("span %.3f s, mean loop %.1f ns\n",T[n-1]/24e6,T[n-1]/24e6/n*1e9);}
