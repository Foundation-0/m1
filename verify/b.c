#include "common.h"
#include <sys/mman.h>
int main(int argc,char**argv){
  pcore(); size_t sz=strtoull(argv[1],0,10); size_t M=strtoull(argv[2],0,10);
  char*buf=mmap(0,sz,PROT_READ|PROT_WRITE,MAP_ANON|MAP_PRIVATE,-1,0); 
  for(size_t i=0;i<sz;i+=16384){ for(int j=0;j<16384;j+=128) *(volatile uint64_t*)(buf+i+j)=0; }
  uint64_t*T=malloc(M*8); uint32_t*D=malloc(M*4); memset(T,0,M*8); memset(D,0,M*4);
  size_t pages=sz/16384; uint64_t s=0x9E3779B97F4A7C15ULL ^ cnt(); int ec=0; uint64_t start=cnt(),m=0;
  for(;m<M;m++){ s^=s<<13; s^=s>>7; s^=s<<17;
    size_t pg=(s>>20)%pages; unsigned line=s&127, other=(line+64)&127;
    uint64_t w=*(volatile uint64_t*)(buf+pg*16384+other*128);
    __asm__ volatile("dsb ld");
    char*p=buf+pg*16384+line*128+(w&1);
    uint64_t t0=cnt(); uint64_t v=*(volatile uint64_t*)p; __asm__ volatile("dsb ld"); uint64_t t1=cnt();
    T[m]=t0; D[m]=(uint32_t)(t1-t0)+(uint32_t)(v&0); ec+=cpu()<2;
    if(!(m&65535) && t1-start>24000000ULL*12) break; }
  fprintf(stderr,"n=%llu secs %.2f ecore frac %f\n",m,(cnt()-start)/24e6,(double)ec/m);
  FILE*o=fopen(argv[3],"wb"); fwrite(&m,8,1,o); fwrite(T,8,m,o); fwrite(D,4,m,o); fclose(o);
}
