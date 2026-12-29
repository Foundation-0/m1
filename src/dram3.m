// dram3 <n> <out> <offset_lines> : repeated load of ONE address through a write-combined (non-cacheable) CPU mapping
#import <Metal/Metal.h>
#include "util.h"
int main(int c,char**v){@autoreleasepool{hi();long n=atol(v[1]);id<MTLDevice>d=MTLCreateSystemDefaultDevice();id<MTLBuffer>B=[d newBufferWithLength:64<<20 options:MTLResourceStorageModeShared|MTLResourceCPUCacheModeWriteCombined];char*b=B.contents;memset(b,1,64<<20);__asm__ volatile("dsb sy");usleep(50000);
 volatile uint64_t*p=(void*)(b+atol(v[3])*128);uint32_t*T=malloc(n*4);uint8_t*L=malloc(n),*C=malloc(n);uint64_t t0=now();
 for(long i=0;i<n;i++){__asm__ volatile("isb");uint64_t a=nowr();uint64_t x;__asm__ volatile("isb\nldr %0,[%1]\ndsb ld\nisb":"=r"(x):"r"(p));uint64_t e=nowr();T[i]=e-t0;uint64_t q=e-a;L[i]=q>255?255:q;C[i]=cpu();}
 FILE*f=fopen(v[2],"wb");fwrite(&n,8,1,f);fwrite(T,4,n,f);fwrite(L,1,n,f);fwrite(C,1,n,f);fclose(f);printf("span %.3f s loop %.1f ns\n",T[n-1]/24e6,T[n-1]/24e6/n*1e9);}}
