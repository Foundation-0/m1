// kick2 <seconds> <seed> <out.csv> <scratch file> : disk triggers at random moments, logged in CNTVCT ticks. Removes the file at the end.
#include "util.h"
#include <fcntl.h>
int main(int c,char**v){hi();double sec=atof(v[1]);srand48(atoi(v[2]));size_t FS=512UL<<20,RS=64UL<<20,WS=16UL<<20;uint8_t*b=valloc(RS);for(size_t i=0;i<RS;i+=8)*(uint64_t*)(b+i)=i*0x9e3779b97f4a7c15ull;
 int f=open(v[4],O_RDWR|O_CREAT|O_TRUNC,0600);fcntl(f,F_NOCACHE,1);for(size_t p=0;p<FS;p+=RS)if(pwrite(f,b,RS,p)!=(ssize_t)RS)return 1;fcntl(f,F_FULLFSYNC);sleep(8);
 const char*K[4]={"sham","read","write","flush"};int ord[4]={0,1,2,3},n=0,m=0;static int kind[1024];static uint64_t A[1024],Z[1024];uint64_t end=now()+(uint64_t)(sec*24e6);size_t rp=0;
 while(now()<end&&m<1024){if(n%4==0)for(int i=3;i>0;i--){int j=(int)(drand48()*(i+1)),t=ord[i];ord[i]=ord[j];ord[j]=t;}int k=ord[n%4];n++;
  mach_wait_until(mach_absolute_time()+(uint64_t)((1.2+drand48())*24e6));uint64_t a=now();
  if(k==1){if(pread(f,b,RS,rp)!=(ssize_t)RS)return 2;rp=(rp+RS)%FS;}else if(k==2){if(pwrite(f,b,WS,(size_t)(drand48()*31)*WS)!=(ssize_t)WS)return 3;}else if(k==3){if(pwrite(f,b,4096,0)!=4096)return 4;fcntl(f,F_FULLFSYNC);}
  Z[m]=now();A[m]=a;kind[m]=k;m++;}
 close(f);unlink(v[4]);FILE*o=fopen(v[3],"w");fprintf(o,"kind,start,end\n");for(int i=0;i<m;i++)fprintf(o,"%s,%llu,%llu\n",K[kind[i]],(unsigned long long)A[i],(unsigned long long)Z[i]);fclose(o);printf("%d triggers\n",m);}
