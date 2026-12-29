// bursts <seconds> <out> <KB> : random dependent loads from a KB buffer on one core; keep (start, length) in CNTVCT ticks of every load of 30 ticks (1.25 us) or more
#include "util.h"
int main(int c,char**v){hi();double s=atof(v[1]);size_t S=(size_t)atol(v[3])<<10;char*b=mmap(0,S,3,MAP_ANON|MAP_PRIVATE,-1,0);for(size_t i=0;i<S;i+=128)*(uint64_t*)(b+i)=i*0x9e3779b97f4a7c15ull;
 long cap=2000000,k=0,n=0;uint64_t*E=malloc(cap*16);memset(E,1,cap*16);uint64_t r=88172645463325252ull,t0=now(),end=t0+(uint64_t)(s*24e6);size_t NL=S/128;
 for(;;){r^=r<<13;r^=r>>7;r^=r<<17;char*p=b+((r>>8)%NL)*128;uint64_t x;__asm__ volatile("isb");uint64_t a=nowr();__asm__ volatile("isb");x=*(volatile uint64_t*)p;__asm__ volatile("eor %0,%0,%0\ndsb ld\nisb":"+r"(x));uint64_t z=nowr(),d=z-a;n++;r+=x;
  if(d>=30&&k<cap){E[2*k]=a;E[2*k+1]=d;k++;}if(z>end)break;}
 FILE*f=fopen(v[2],"wb");uint64_t hd[4]={(uint64_t)k,(uint64_t)n,t0,(uint64_t)S};fwrite(hd,8,4,f);fwrite(E,16,k,f);fclose(f);
 printf("loads %ld long %ld, %.0f ns per loop\n",n,k,s/n*1e9);}
