// Enumerate and sample all IOHIDEventSystem temperature / voltage / current / other services (unprivileged)
#import <Foundation/Foundation.h>
#import <IOKit/hidsystem/IOHIDEventSystemClient.h>
#include <mach/mach_time.h>
typedef struct __IOHIDEvent *IOHIDEventRef; typedef struct __IOHIDServiceClient *SvcRef;
extern IOHIDEventSystemClientRef IOHIDEventSystemClientCreate(CFAllocatorRef);
extern int IOHIDEventSystemClientSetMatching(IOHIDEventSystemClientRef, CFDictionaryRef);
extern IOHIDEventRef IOHIDServiceClientCopyEvent(SvcRef,int64_t,int32_t,int64_t);
extern CFTypeRef IOHIDServiceClientCopyProperty(SvcRef,CFStringRef);
extern double IOHIDEventGetFloatValue(IOHIDEventRef,int32_t);
int main(int c,char**v){@autoreleasepool{
  IOHIDEventSystemClientRef s=IOHIDEventSystemClientCreate(kCFAllocatorDefault);
  NSArray*all=(__bridge NSArray*)IOHIDEventSystemClientCopyServices(s);
  if(c<2){ for(id o in all){SvcRef x=(__bridge SvcRef)o;
     NSString*p=(__bridge id)IOHIDServiceClientCopyProperty(x,CFSTR("Product"));
     id up=(__bridge id)IOHIDServiceClientCopyProperty(x,CFSTR("PrimaryUsagePage")),u=(__bridge id)IOHIDServiceClientCopyProperty(x,CFSTR("PrimaryUsage"));
     double val=NAN; int et=-1; int cand[]={15,25,12,13,20,21,38,26}; 
     for(int i=0;i<8;i++){IOHIDEventRef e=IOHIDServiceClientCopyEvent(x,cand[i],0,0); if(e){val=IOHIDEventGetFloatValue(e,cand[i]<<16);et=cand[i];break;}}
     printf("%5x %4x  type=%3d val=%14.6f  %s\n",[up intValue],[u intValue],et,val,p?p.UTF8String:"-");}
     return 0;}
  // sampling mode: n, interval_ms -> CSV
  int n=atoi(v[1]),ms=atoi(v[2]); NSMutableArray*S=[NSMutableArray array]; printf("t");
  for(id o in all){SvcRef x=(__bridge SvcRef)o;int up=[(__bridge id)IOHIDServiceClientCopyProperty(x,CFSTR("PrimaryUsagePage")) intValue];int u=[(__bridge id)IOHIDServiceClientCopyProperty(x,CFSTR("PrimaryUsage")) intValue];
    if(up==0xff00||up==0xff08){int et=(up==0xff00)?15:25;[S addObject:@[o,@(et)]];printf(",%s|%x",[(__bridge NSString*)IOHIDServiceClientCopyProperty(x,CFSTR("Product")) UTF8String],u);}}
  printf("\n"); mach_timebase_info_data_t tb;mach_timebase_info(&tb);
  for(int i=0;i<n;i++){printf("%.6f",mach_absolute_time()*(double)tb.numer/tb.denom*1e-9);
    for(NSArray*a in S){int et=[a[1] intValue];IOHIDEventRef e=IOHIDServiceClientCopyEvent((__bridge SvcRef)a[0],et,0,0);printf(",%.6g",e?IOHIDEventGetFloatValue(e,et<<16):NAN);if(e)CFRelease(e);}
    printf("\n");fflush(stdout);usleep(ms*1000);}
}}
