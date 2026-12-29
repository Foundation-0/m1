/* Second checker, no code shared with the Python. Integer arithmetic only for the schedule.
   For each recording: rule violations, and (held - skipped) per 32768 observed beats, per second.  usage: check2 beats.bin... */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
int main(int argc,char**argv){
  for(int f=1;f<argc;f++){
    FILE*in=fopen(argv[f],"rb"); if(!in) return 1; uint64_t n0,cnt; if(fread(&n0,8,1,in)!=1||fread(&cnt,8,1,in)!=1) return 1;
    uint8_t*c=malloc(cnt); if(fread(c,1,cnt,in)!=cnt) return 1; fclose(in);
    long bad=0,held=0,skip=0; double sum=0,mn=1e9,mx=-1e9; long secs=0;
    for(uint64_t s=0;s+32768<=cnt;s+=32768){ long h=0,k=0,obs=0;
      for(uint64_t i=s;i<s+32768;i++){ uint64_t n=n0+i; uint64_t len=(n*46875u)/64u-((n-1)*46875u)/64u;
        if(c[i]<=2) obs++;
        if(c[i]==1){ h++; if(len!=732) bad++; }
        if(c[i]==2){ k++; if(len!=733) bad++; } }
      held+=h; skip+=k; if(obs<16384) continue; double hz=(double)(h-k)*32768.0/(double)obs; sum+=hz; secs++; if(hz<mn)mn=hz; if(hz>mx)mx=hz; }
    printf("%s: held %ld skip %ld rule violations %ld; held-minus-skip rate mean %.2f Hz (1 s values %.2f..%.2f, %ld s)\n",argv[f],held,skip,bad,sum/secs,mn,mx,secs);
    free(c);
  }
  return 0;
}
