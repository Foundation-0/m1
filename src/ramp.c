// ramp <repeats> <out> : after 60 ms sleep, time fixed blocks of dependent adds -> clock frequency vs time since wake
#include "util.h"
#define NB 24000
int main(int c,char**v){hi();int R=atoi(v[1]);static uint32_t T[NB];FILE*f=fopen(v[2],"wb");for(int r=0;r<R;r++){usleep(60000+rand()%20000);int c0=cpu();uint64_t t0=now(),x=0;for(int i=0;i<NB;i++){for(int k=0;k<20;k++)__asm__ volatile(".rept 512\nadd %0,%0,#1\n.endr":"+r"(x));T[i]=nowr()-t0;if(T[i]>24e6*.06){for(int j=i;j<NB;j++)T[j]=T[i];break;}}int c1=cpu();fwrite(&c0,4,1,f);fwrite(&c1,4,1,f);fwrite(T,4,NB,f);}}
