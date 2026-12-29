// gaps <seconds> <out> : spin on the clock; log every moment the core was taken away from us (>0.5 us)
#include "util.h"
int main(int c,char**v){hi();uint64_t e=now()+(uint64_t)(atof(v[1])*24e6),p=nowr(),t;static struct{uint64_t t;uint32_t d,cpu;}L[1<<20];long n=0;long hist[8]={0};while((t=nowr())<e){uint64_t d=t-p;if(d>12&&n<(1<<20)){L[n].t=p;L[n].d=d;L[n].cpu=cpu();n++;}p=t;}FILE*f=fopen(v[2],"wb");fwrite(L,16,n,f);printf("gaps %ld\n",n);}
