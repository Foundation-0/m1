/* Long recorder: one code per 32768 Hz beat n (boundary at floor(n*46875/64), absolute counter).
   codes: 0 plain, 1 B held two ticks, 2 B-1 never seen, 3 not observed (late / disturbed), 4 observed cleanly but none of the above.
   usage: probe <seconds> <out.bin> <other.csv>   out.bin: uint64 n0, uint64 count, then count bytes. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread/qos.h>
#include "cnt.h"
#define NB 16384
int main(int argc,char**argv){
  if(argc<4){fprintf(stderr,"usage\n");return 2;}
  pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);
  double secs=atof(argv[1]); if(secs>125){fprintf(stderr,"limit 125 s\n");return 2;}
  uint64_t cap=(uint64_t)(secs*32768); uint8_t*code=malloc(cap); memset(code,3,cap);
  static uint32_t buf[NB] __attribute__((aligned(64)));
  FILE*oth=fopen(argv[3],"w"); if(!oth){perror("other");return 1;} long noth=0;
  uint64_t n0=(rd()*64)/46875+64;
  for(uint64_t i=0;i<cap;i++){
    uint64_t n=n0+i, B=n*46875/64, v;
    v=rd(); if(v>B-30) continue;           /* too late for this beat: stays 3 */
    while((v=rd())<B-28){}
    if(v>B-24) continue;
    capture(buf,buf+NB);
    uint32_t lo=(uint32_t)B; int32_t val[64]; int len[64]; int k=0,s=0; uint32_t prev=buf[0];
    for(int j=1;j<NB && k<64;j++) if(buf[j]!=prev){ val[k]=(int32_t)(prev-lo); len[k]=j-s; k++; s=j; prev=buf[j]; if(val[k-1]>=8)break; }
    /* reference: runs from value -18 to -3, consecutive */
    int a=-1; for(int q=1;q<k;q++) if(val[q]==-18){a=q;break;}
    if(a<0||a+24>k) continue;
    double sum=0; int ok=1; for(int q=a;q<a+16;q++){ if(val[q]!=val[a]+(q-a)) ok=0; sum+=len[q]; }
    double m=sum/16; if(!ok||m<8) continue;
    for(int q=a;q<a+16;q++) if(len[q]>1.35*m||len[q]<0.65*m) ok=0;
    if(!ok) continue;
    int q=a+16; /* value -2 */
    if(val[q]!=-2) continue;
    #define ONE(x) ((x)>0.7*m&&(x)<1.3*m)
    #define TWO(x) ((x)>1.7*m&&(x)<2.4*m)
    int c=4; int after;
    if(!ONE(len[q])) c=4;
    else if(val[q+1]==-1){ if(ONE(len[q+1])&&val[q+2]==0){ if(ONE(len[q+2]))c=0; else if(TWO(len[q+2]))c=1; } after=q+3; }
    else if(val[q+1]==0){ if(ONE(len[q+1]))c=2; after=q+2; }
    if(c!=4){ for(int r=after;r<after+4 && r<k;r++) if(val[r]!=val[r-1]+1||!ONE(len[r])) c=4; }
    code[i]=(uint8_t)c;
    if(c==4 && noth<4000){ noth++; fprintf(oth,"%llu,%d",(unsigned long long)n,(int)((B-(n-1)*46875/64))); for(int r=a+14;r<a+22&&r<k;r++) fprintf(oth,",%d:%.2f",val[r],len[r]/m); fprintf(oth,"\n"); }
  }
  FILE*f=fopen(argv[2],"wb"); if(!f){perror("out");return 1;}
  fwrite(&n0,8,1,f); fwrite(&cap,8,1,f); fwrite(code,1,cap,f); fclose(f); fclose(oth);
  long h[5]={0}; for(uint64_t i=0;i<cap;i++) h[code[i]]++;
  printf("beats %llu plain %ld held %ld skip %ld unobserved %ld other %ld\n",(unsigned long long)cap,h[0],h[1],h[2],h[3],h[4]);
  return 0;
}
