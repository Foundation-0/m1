// heart <seconds> <out> : never-cached random loads on one P core; keep start time (CNTVCT ticks) of the slow ones only
#include "util.h"
int main(int c,char**v){hi();double s=atof(v[1]);size_t S=1024UL<<20;char*b=mmap(0,S,3,MAP_ANON|MAP_PRIVATE,-1,0);for(size_t i=0;i<S;i+=128)*(uint64_t*)(b+i)=i*0x9e3779b97f4a7c15ull;
 size_t NP=S>>14;long cap=6000000,k=0,n=0,h[64]={0};uint64_t*E=malloc(cap*8);memset(E,1,cap*8);uint64_t r=88172645463325252ull,m0=mach_absolute_time(),t0=now(),end=t0+(uint64_t)(s*24e6);
 for(;;){r^=r<<13;r^=r>>7;r^=r<<17;size_t pg=(r>>20)%NP;int ln=1+(r&0x7f)%127;char*p=b+(pg<<14);uint64_t x=*(volatile uint64_t*)p;p+=ln*128;__asm__ volatile("eor %0,%0,%0\nadd %1,%1,%0\ndsb sy\nisb":"+r"(x),"+r"(p));
  uint64_t a=nowr();__asm__ volatile("isb");x=*(volatile uint64_t*)p;__asm__ volatile("eor %0,%0,%0\ndsb ld\nisb":"+r"(x));uint64_t z=nowr(),d=z-a;n++;h[d<63?d:63]++;
  if(d>=7&&d<60&&k<cap)E[k++]=a;if(z>end)break;}
 FILE*f=fopen(v[2],"wb");uint64_t hd[4]={(uint64_t)k,(uint64_t)n,t0,m0};fwrite(hd,8,4,f);fwrite(E,8,k,f);fclose(f);
 long acc=0;int med=0;while(acc<n/2)acc+=h[med++];printf("loads %ld slow %ld median %d ticks, %.0f ns per loop\n",n,k,med-1,s/n*1e9);}
