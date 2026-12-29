// beat <seconds> <out> : for every watch beat keep only the loop counts of the 13 ticks around its boundary (small output, own implementation)
#include "util.h"
int main(int c,char**v){hi();double s=atof(v[1]);long cap=(long)(s*32768)+100;uint8_t*R=calloc(cap,13);uint64_t m0=mach_absolute_time(),t0=now();uint64_t n=(uint64_t)((unsigned __int128)t0*64/46875)+3,n0=n,B=n*46875/64;uint64_t p=now(),t,e=t0+(uint64_t)(s*24e6);uint32_t it=0;long k=0;
 while(p<e&&k<cap){t=now();it++;if(t!=p){if(p>=B-6&&p<=B+6)R[k*13+(p-(B-6))]=it>255?255:it;if(t>B+6){k++;n++;B=n*46875/64;}it=0;p=t;}}
 FILE*f=fopen(v[2],"wb");uint64_t h[3]={n0,k,m0};fwrite(h,8,3,f);fwrite(R,13,k,f);fclose(f);printf("%llu %ld %d\n",m0,k,cpu());}
