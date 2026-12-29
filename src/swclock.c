// swclock <seconds> <out> : thread A = free-running software clock on another core (never reads the counter).
// thread B logs (counter, software clock) pairs. If the COUNTER jumps, A shows no extra progress; if core B STALLS, A does.
#include "util.h"
static _Atomic uint64_t __attribute__((aligned(256))) S;static _Atomic int __attribute__((aligned(256))) stop;
static void*A(void*a){hi();uint64_t x=0;while(1){for(int i=0;i<256;i++){x++;__c11_atomic_store(&S,x,__ATOMIC_RELAXED);__asm__ volatile(".rept 16\nadd %0,%0,#0\n.endr":"+r"(x));}if(__c11_atomic_load(&stop,__ATOMIC_RELAXED))return 0;}}
int main(int c,char**v){double s=atof(v[1]);long cap=60000000*s;uint32_t*T=malloc(cap*4),*Q=malloc(cap*4);memset(T,1,cap*4);memset(Q,1,cap*4);pthread_t t;pthread_create(&t,0,A,0);hi();usleep(20000);uint64_t t0=now(),e=t0+(uint64_t)(s*24e6);long k=0;
 while(k<cap){uint64_t x=__c11_atomic_load(&S,__ATOMIC_ACQUIRE);uint64_t a=now();T[k]=a-t0;Q[k]=x;k++;if(a>=e)break;}
 stop=1;pthread_join(t,0);FILE*f=fopen(v[2],"wb");uint64_t h[2]={k,t0};fwrite(h,8,2,f);fwrite(T,4,k,f);fwrite(Q,4,k,f);fclose(f);printf("pairs %ld (%.1f ns apart)\n",k,s*1e9/k);}
