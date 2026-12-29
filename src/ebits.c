// ebits <cond> <seconds> <threads> : IDENTICAL instruction stream (128-bit EOR), only the operand DATA differs.
// cond zero: all operands 0 | ones: constant all-ones (no toggling) | flip: alternate 0 / all-ones (max toggling) | rand: alternate two random words
#include "util.h"
#include <arm_neon.h>
static uint64_t tend;static uint8x16_t A1,A2,B1,B2;static _Atomic long tot;static _Atomic long pc,ec;
static void*w(void*a){hi();uint8x16_t a1=A1,a2=A2,b1=B1,b2=B2;long n=0,p=0,e=0;while(nowr()<tend){if(cpu()>1)p++;else e++;
 for(int i=0;i<20000;i++)__asm__ volatile(
 ".rept 4\n"
 "eor v0.16b,%0.16b,%2.16b\neor v1.16b,%0.16b,%2.16b\neor v2.16b,%0.16b,%2.16b\neor v3.16b,%0.16b,%2.16b\n"
 "eor v4.16b,%1.16b,%3.16b\neor v5.16b,%1.16b,%3.16b\neor v6.16b,%1.16b,%3.16b\neor v7.16b,%1.16b,%3.16b\n"
 ".endr\n"::"w"(a1),"w"(a2),"w"(b1),"w"(b2):"v0","v1","v2","v3","v4","v5","v6","v7");n+=20000*32;}tot+=n;pc+=p;ec+=e;return 0;}
int main(int c,char**v){uint8x16_t Z=vdupq_n_u8(0),O=vdupq_n_u8(255);uint64_t r[4]={0x9e3779b97f4a7c15,0xbf58476d1ce4e5b9,0x94d049bb133111eb,0x2545f4914f6cdd1d};uint8x16_t R1=vld1q_u8((void*)r),R2=vld1q_u8((void*)(r+2));
 A1=A2=B1=B2=Z;if(!strcmp(v[1],"ones"))A1=A2=O;if(!strcmp(v[1],"flip"))A2=O;if(!strcmp(v[1],"rand")){A1=R1;A2=R2;}
 int n=atoi(v[3]);uint64_t t0=now();tend=t0+(uint64_t)(atof(v[2])*24e6);pthread_t t[16];for(int i=0;i<n;i++)pthread_create(&t[i],0,w,0);for(int i=0;i<n;i++)pthread_join(t[i],0);
 printf("{\"cond\":\"%s\",\"t0\":%llu,\"t1\":%llu,\"instr\":%ld,\"pfrac\":%.4f}\n",v[1],t0,now(),(long)tot,(double)pc/(pc+ec));}
