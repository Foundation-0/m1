// lat : dependent-pointer-chase latency vs working set, random cyclic order over 128-byte lines, 16 KB pages
#include "util.h"
int main(){hi();size_t MX=512ull<<20;char*b=mmap(0,MX,3,MAP_ANON|MAP_PRIVATE,-1,0);memset(b,0,MX);uint32_t*o=malloc((MX/128)*4);uint64_t r=1234567;
 double kb[]={32,64,96,128,160,192,256,512,1024,2048,4096,8192,10240,12288,16384,24576,32768,49152,65536,98304,131072,262144,524288};
 for(int s=0;s<23;s++){size_t n=(size_t)(kb[s]*1024)/128;for(size_t i=0;i<n;i++)o[i]=i;for(size_t i=n-1;i;i--){r^=r<<13;r^=r>>7;r^=r<<17;size_t j=r%i;uint32_t t=o[i];o[i]=o[j];o[j]=t;}for(size_t i=0;i<n;i++)*(char**)(b+(size_t)o[i]*128)=b+(size_t)o[(i+1)%n]*128;
  char*p=b;size_t w=n<200000?n*2:n;for(size_t i=0;i<w;i++)p=*(char**)p;size_t N=n<3000000?4000000:3000000;double best=1e9;for(int k=0;k<3;k++){uint64_t a=now();for(size_t i=0;i<N;i++)p=*(char**)p;__asm__ volatile(""::"r"(p));double d=(now()-a)/24e-3/N;if(d<best)best=d;}printf("%8.0f KB %7.2f ns\n",kb[s],best);fflush(stdout);}}
