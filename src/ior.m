// IOReport: list all channels, or sample deltas. usage: ior list | ior sample <ms> [n]
#import <Foundation/Foundation.h>
typedef void* Sub;
extern CFMutableDictionaryRef IOReportCopyAllChannels(uint64_t,uint64_t);
extern Sub IOReportCreateSubscription(void*,CFMutableDictionaryRef,CFMutableDictionaryRef*,uint64_t,CFTypeRef);
extern CFDictionaryRef IOReportCreateSamples(Sub,CFMutableDictionaryRef,CFTypeRef);
extern CFDictionaryRef IOReportCreateSamplesDelta(CFDictionaryRef,CFDictionaryRef,CFTypeRef);
extern CFStringRef IOReportChannelGetGroup(CFDictionaryRef),IOReportChannelGetSubGroup(CFDictionaryRef),IOReportChannelGetChannelName(CFDictionaryRef),IOReportChannelGetUnitLabel(CFDictionaryRef),IOReportStateGetNameForIndex(CFDictionaryRef,int);
extern int IOReportChannelGetFormat(CFDictionaryRef),IOReportStateGetCount(CFDictionaryRef);
extern int64_t IOReportSimpleGetIntegerValue(CFDictionaryRef,int),IOReportStateGetResidency(CFDictionaryRef,int);
#define S(x) ((__bridge NSString*)(x)?:@"").UTF8String
static void dump(CFDictionaryRef d){ for(id c in ((__bridge NSDictionary*)d)[@"IOReportChannels"]){CFDictionaryRef x=(__bridge CFDictionaryRef)c;int f=IOReportChannelGetFormat(x);
  printf("%s\t%s\t%s\t%s\t%d\t",S(IOReportChannelGetGroup(x)),S(IOReportChannelGetSubGroup(x)),S(IOReportChannelGetChannelName(x)),S(IOReportChannelGetUnitLabel(x)),f);
  if(f==1)printf("%lld",IOReportSimpleGetIntegerValue(x,0));
  else if(f==2){int n=IOReportStateGetCount(x);for(int i=0;i<n;i++)printf("%s=%lld ",S(IOReportStateGetNameForIndex(x,i)),IOReportStateGetResidency(x,i));}
  puts("");}}
int main(int c,char**v){@autoreleasepool{
  CFMutableDictionaryRef ch=IOReportCopyAllChannels(0,0);
  CFMutableDictionaryRef sc=NULL;Sub s=IOReportCreateSubscription(NULL,ch,&sc,0,NULL); if(!s){puts("no sub");return 1;}
  if(!strcmp(v[1],"list")){dump(IOReportCreateSamples(s,sc,NULL));return 0;}
  int ms=atoi(v[2]),n=c>3?atoi(v[3]):1;CFDictionaryRef a=IOReportCreateSamples(s,sc,NULL);
  for(int i=0;i<n;i++){usleep(ms*1000);CFDictionaryRef b=IOReportCreateSamples(s,sc,NULL);printf("#sample %d\n",i);dump(IOReportCreateSamplesDelta(a,b,NULL));CFRelease(a);a=b;fflush(stdout);}
}}
