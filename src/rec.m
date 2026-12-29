// rec <seconds> <out> : once per second, every numeric SMC key + selected IOReport groups, on mach time. TSV long format.
#import <Foundation/Foundation.h>
#include <IOKit/IOKitLib.h>
#include <mach/mach_time.h>
typedef struct{uint32_t key;struct{uint8_t a,b,c,d;uint16_t e;}vers;struct{uint16_t v,l;uint32_t c,g,m;}pl;struct{uint32_t size,type;uint8_t attr;}info;uint8_t result,status,data8;uint32_t data32;uint8_t bytes[32];}P;
static io_connect_t c;static int call(P*i,P*o){size_t s=sizeof *o;return IOConnectCallStructMethod(c,2,i,sizeof *i,o,&s);}
typedef void* Sub;
extern CFMutableDictionaryRef IOReportCopyChannelsInGroup(CFStringRef,CFStringRef,uint64_t,uint64_t,uint64_t);extern void IOReportMergeChannels(CFMutableDictionaryRef,CFMutableDictionaryRef,CFTypeRef);
extern Sub IOReportCreateSubscription(void*,CFMutableDictionaryRef,CFMutableDictionaryRef*,uint64_t,CFTypeRef);extern CFDictionaryRef IOReportCreateSamples(Sub,CFMutableDictionaryRef,CFTypeRef);extern CFDictionaryRef IOReportCreateSamplesDelta(CFDictionaryRef,CFDictionaryRef,CFTypeRef);
extern CFStringRef IOReportChannelGetGroup(CFDictionaryRef),IOReportChannelGetSubGroup(CFDictionaryRef),IOReportChannelGetChannelName(CFDictionaryRef),IOReportChannelGetUnitLabel(CFDictionaryRef),IOReportStateGetNameForIndex(CFDictionaryRef,int);
extern int IOReportChannelGetFormat(CFDictionaryRef),IOReportStateGetCount(CFDictionaryRef);extern int64_t IOReportSimpleGetIntegerValue(CFDictionaryRef,int),IOReportStateGetResidency(CFDictionaryRef,int);
#define S(x) ((__bridge NSString*)(x)?:@"").UTF8String
int main(int n,char**v){@autoreleasepool{int sec=atoi(v[1]);FILE*o=fopen(v[2],"w");
 IOServiceOpen(IOServiceGetMatchingService(0,IOServiceMatching("AppleSMC")),mach_task_self(),0,&c);
 P i={0},r={0};i.key='#KEY';i.info.size=4;i.data8=5;call(&i,&r);uint32_t N=r.bytes[0]<<24|r.bytes[1]<<16|r.bytes[2]<<8|r.bytes[3];static P ks[4096];int m=0;
 for(uint32_t k=0;k<N;k++){P a={0},b={0};a.data8=8;a.data32=k;if(call(&a,&b))continue;P q={0},z={0};q.key=b.key;q.data8=9;call(&q,&z);uint32_t t=z.info.type;if((t=='flt '||t=='ui8 '||t=='ui16'||t=='si16'||t=='ui32'||t=='si32')&&z.info.size<=4){q.info.size=z.info.size;q.data32=0;ks[m]=q;ks[m].info.type=t;m++;}}
 CFMutableDictionaryRef ch=NULL;for(NSString*g in @[@"Energy Model",@"CPU Stats",@"GPU Stats",@"AMC Stats",@"PMP",@"SoC Stats"]){CFMutableDictionaryRef x=IOReportCopyChannelsInGroup((__bridge CFStringRef)g,NULL,0,0,0);if(!x)continue;if(!ch)ch=x;else IOReportMergeChannels(ch,x,NULL);}
 CFMutableDictionaryRef sc=NULL;Sub sb=IOReportCreateSubscription(NULL,ch,&sc,0,NULL);CFDictionaryRef A=IOReportCreateSamples(sb,sc,NULL);uint64_t t0=mach_absolute_time();
 for(int s=0;s<sec;s++){mach_wait_until(t0+(uint64_t)(s+1)*24000000ull);@autoreleasepool{
  CFDictionaryRef B=IOReportCreateSamples(sb,sc,NULL);uint64_t t=mach_absolute_time();CFDictionaryRef D=IOReportCreateSamplesDelta(A,B,NULL);CFRelease(A);A=B;
  for(id e in ((__bridge NSDictionary*)D)[@"IOReportChannels"]){CFDictionaryRef x=(__bridge CFDictionaryRef)e;int f=IOReportChannelGetFormat(x);
   if(f==1){long long q=IOReportSimpleGetIntegerValue(x,0);if(q)fprintf(o,"%d\t%llu\tR\t%s/%s/%s[%s]\t%lld\n",s,t,S(IOReportChannelGetGroup(x)),S(IOReportChannelGetSubGroup(x)),S(IOReportChannelGetChannelName(x)),S(IOReportChannelGetUnitLabel(x)),q);}
   else if(f==2){int c=IOReportStateGetCount(x);for(int j=0;j<c;j++){long long q=IOReportStateGetResidency(x,j);if(q)fprintf(o,"%d\t%llu\tR\t%s/%s/%s{%s}\t%lld\n",s,t,S(IOReportChannelGetGroup(x)),S(IOReportChannelGetSubGroup(x)),S(IOReportChannelGetChannelName(x)),S(IOReportStateGetNameForIndex(x,j)),q);}}}
  CFRelease(D);
  for(int k=0;k<m;k++){P z={0},q=ks[k];q.info.type=0;q.info.attr=0;q.data8=5;if(call(&q,&z)||z.result)continue;double x=0;uint32_t T=ks[k].info.type;int sz=ks[k].info.size;
   if(T=='flt '){float y;memcpy(&y,z.bytes,4);x=y;}else{uint32_t u=0;for(int j=sz-1;j>=0;j--)u=u<<8|z.bytes[j];x=T=='si16'?(double)(int16_t)u:T=='si32'?(double)(int32_t)u:u;}
   char K[5]={q.key>>24,q.key>>16,q.key>>8,q.key,0};fprintf(o,"%d\t%llu\tS\t%s\t%.7g\n",s,mach_absolute_time(),K,x);}
  fflush(o);}}
}}
