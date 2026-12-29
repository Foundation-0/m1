// tickfine <seconds> <out> : count loop iterations inside every single 24 MHz tick; log (tick value, iterations, jump size)
#include "util.h"
int main(int c,char**v){hi();double s=atof(v[1]);long cap=(long)(s*24e6)+1000;uint32_t*T=malloc(cap*4);uint8_t*N=malloc(cap),*J=malloc(cap);memset(T,1,cap*4);memset(N,1,cap);memset(J,1,cap);uint64_t t0=now(),p=t0,t;long k=0;uint32_t it=0;uint64_t e=t0+(uint64_t)(s*24e6);
 while(p<e){t=now();it++;if(t!=p){T[k]=p-t0;N[k]=it>255?255:it;uint64_t j=t-p;J[k]=j>255?255:j;k++;it=0;p=t;}}
 FILE*f=fopen(v[2],"wb");uint64_t h[2]={k,t0};fwrite(h,8,2,f);fwrite(T,4,k,f);fwrite(N,1,k,f);fwrite(J,1,k,f);fclose(f);printf("cntvct-mach offset ticks %lld (%.1f h asleep since boot) ticks logged %ld cpu %d\n",(long long)(now()-mach_absolute_time()),(now()-mach_absolute_time())/24e6/3600,k,cpu());}
