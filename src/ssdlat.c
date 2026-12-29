// ssdlat <file> : uncached random reads, queue depth 1, by size
#include "util.h"
#include <fcntl.h>
static int cmp(const void*a,const void*b){double x=*(double*)a,y=*(double*)b;return x<y?-1:x>y;}
int main(int c,char**v){hi();int f=open(v[1],O_RDONLY);fcntl(f,F_NOCACHE,1);fcntl(f,F_RDAHEAD,0);off_t z=lseek(f,0,2);char*b=valloc(1<<20);uint64_t r=99;for(int s=4096;s<=262144;s*=4){int n=4000;double*d=malloc(n*8);for(int i=0;i<n;i++){r^=r<<13;r^=r>>7;r^=r<<17;off_t p=(r%(z/s-1))*s;uint64_t a=now();pread(f,b,s,p);d[i]=(now()-a)/24.;}qsort(d,n,8,cmp);printf("%7d B: min %.1f p10 %.1f median %.1f p90 %.1f p99 %.1f max %.0f us\n",s,d[0],d[n/10],d[n/2],d[n*9/10],d[n*99/100],d[n-1]);}}
