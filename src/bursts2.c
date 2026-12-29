// bursts2 <out> <phase>... : dN = memory loads for N s, cN = cache-only loop N s, sN = asleep N s. Keeps (start,length) of loads of 30 ticks or more.
#include "util.h"
#include <unistd.h>
int main(int c,char**v){hi();size_t S=1UL<<30;char*b=mmap(0,S,3,MAP_ANON|MAP_PRIVATE,-1,0);for(size_t i=0;i<S;i+=128)*(uint64_t*)(b+i)=i*0x9e3779b97f4a7c15ull;
 long cap=4000000,k=0,n=0;uint64_t*E=malloc(cap*16);memset(E,1,cap*16);uint64_t r=88172645463325252ull,t0=now();
 for(int j=2;j<c;j++){char m=v[j][0];double s=atof(v[j]+1);if(m=='s'){usleep((useconds_t)(s*1e6));continue;}size_t NL=(m=='d'?S:32768)/128;uint64_t end=now()+(uint64_t)(s*24e6);
  for(;;){r^=r<<13;r^=r>>7;r^=r<<17;char*p=b+((r>>8)%NL)*128;uint64_t x;__asm__ volatile("isb");uint64_t a=nowr();__asm__ volatile("isb");x=*(volatile uint64_t*)p;__asm__ volatile("eor %0,%0,%0\ndsb ld\nisb":"+r"(x));uint64_t z=nowr(),d=z-a;n++;r+=x;
   if(d>=30&&k<cap){E[2*k]=a;E[2*k+1]=d;k++;}if(z>end)break;}}
 FILE*f=fopen(v[1],"wb");uint64_t hd[4]={(uint64_t)k,(uint64_t)n,t0,(uint64_t)S};fwrite(hd,8,4,f);fwrite(E,16,k,f);fclose(f);
 printf("loads %ld long %ld\n",n,k);}
