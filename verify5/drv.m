// Own driver. usage:
//  drv plan M            drv run M sets outfile name=infile ...
//  drv idle M      drv gaps M reps g1 g2 ...      drv time M n gap_ms qos warm_s      drv flood M secs threads qos      drv gpu secs
#import <Foundation/Foundation.h>
#import <CoreML/CoreML.h>
#import <Metal/Metal.h>
#include <mach/mach_time.h>
#include <pthread.h>
#include <pthread/qos.h>
typedef void* Sub;
extern CFMutableDictionaryRef IOReportCopyChannelsInGroup(CFStringRef,CFStringRef,uint64_t,uint64_t,uint64_t);
extern void IOReportMergeChannels(CFMutableDictionaryRef,CFMutableDictionaryRef,CFTypeRef);
extern Sub IOReportCreateSubscription(void*,CFMutableDictionaryRef,CFMutableDictionaryRef*,uint64_t,CFTypeRef);
extern CFDictionaryRef IOReportCreateSamples(Sub,CFMutableDictionaryRef,CFTypeRef);
extern CFDictionaryRef IOReportCreateSamplesDelta(CFDictionaryRef,CFDictionaryRef,CFTypeRef);
extern CFStringRef IOReportChannelGetChannelName(CFDictionaryRef),IOReportChannelGetSubGroup(CFDictionaryRef);
extern int64_t IOReportSimpleGetIntegerValue(CFDictionaryRef,int),IOReportStateGetResidency(CFDictionaryRef,int);

static Sub sub; static CFMutableDictionaryRef subch;
static void io_init(void){
  CFMutableDictionaryRef a=IOReportCopyChannelsInGroup(CFSTR("AMC Stats"),NULL,0,0,0);
  CFMutableDictionaryRef b=IOReportCopyChannelsInGroup(CFSTR("Energy Model"),NULL,0,0,0);
  CFMutableDictionaryRef c=IOReportCopyChannelsInGroup(CFSTR("SoC Stats"),CFSTR("Cluster Power States"),0,0,0);
  IOReportMergeChannels(a,b,NULL); IOReportMergeChannels(a,c,NULL);
  sub=IOReportCreateSubscription(NULL,a,&subch,0,NULL);
}
typedef struct { double rd,wr,mj,act; } Cnt;
static Cnt io_delta(CFDictionaryRef s0){
  CFDictionaryRef s1=IOReportCreateSamples(sub,subch,NULL), d=IOReportCreateSamplesDelta(s0,s1,NULL); Cnt r={0,0,0,0};
  for(id c in ((__bridge NSDictionary*)d)[@"IOReportChannels"]){ CFDictionaryRef x=(__bridge CFDictionaryRef)c;
    NSString*n=(__bridge NSString*)IOReportChannelGetChannelName(x);
    NSString*g=(__bridge NSString*)IOReportChannelGetSubGroup(x);
    if([n isEqualToString:@"ANE0 RD"]) r.rd=IOReportSimpleGetIntegerValue(x,0);
    else if([n isEqualToString:@"ANE0 WR"]) r.wr=IOReportSimpleGetIntegerValue(x,0);
    else if([n isEqualToString:@"ANE0"] && [g isEqualToString:@"Cluster Power States"]) r.act=IOReportStateGetResidency(x,1)/24e6;
    else if([n isEqualToString:@"ANE0"]) r.mj=IOReportSimpleGetIntegerValue(x,0);
  }
  CFRelease(s1); CFRelease(d); return r;
}
static CFDictionaryRef io_snap(void){ return IOReportCreateSamples(sub,subch,NULL); }
static double now(void){ static mach_timebase_info_data_t tb; if(!tb.denom) mach_timebase_info(&tb);
  return mach_absolute_time()*(double)tb.numer/tb.denom/1e9; }
static void set_qos(const char*q){
  qos_class_t c=QOS_CLASS_USER_INITIATED;
  if(!strcmp(q,"bg")) c=QOS_CLASS_BACKGROUND; else if(!strcmp(q,"ut")) c=QOS_CLASS_UTILITY;
  else if(!strcmp(q,"ui")) c=QOS_CLASS_USER_INTERACTIVE; else if(!strcmp(q,"def")) c=QOS_CLASS_DEFAULT;
  pthread_set_qos_class_self_np(c,0);
}
static MLModel* load(const char*p){
  MLModelConfiguration*cf=[MLModelConfiguration new]; cf.computeUnits=MLComputeUnitsCPUAndNeuralEngine;
  NSError*e=nil; MLModel*m=[MLModel modelWithContentsOfURL:[NSURL fileURLWithPath:@(p)] configuration:cf error:&e];
  if(!m){ fprintf(stderr,"load: %s\n",e.description.UTF8String); exit(2);} return m;
}
// copy between a dense row-major buffer and a strided MLMultiArray
static void copyarr(MLMultiArray*a, uint16_t*dense, int toArr){
  NSInteger n=a.count, rank=a.shape.count; NSInteger *sh=calloc(8,8), *st=calloc(8,8);
  for(int i=0;i<rank;i++){sh[i]=a.shape[i].integerValue; st[i]=a.strides[i].integerValue;}
  void (^body)(void*)=^(void*p){ uint16_t*q=p; NSInteger j[8]={0};
    for(NSInteger k=0;k<n;k++){ NSInteger off=0; for(int i=0;i<rank;i++) off+=j[i]*st[i];
      if(toArr) q[off]=dense[k]; else dense[k]=q[off];
      for(int i=(int)rank-1;i>=0;i--){ if(++j[i]<sh[i]) break; j[i]=0; } } };
  if(toArr) [a getMutableBytesWithHandler:^(void*p,NSInteger s,NSArray*x){ body(p);}];
  else [a getBytesWithHandler:^(const void*p,NSInteger s){ body((void*)p);}];
}
static NSDictionary* make_inputs(MLModel*m, NSMutableDictionary*files, int set){
  NSMutableDictionary*d=[NSMutableDictionary new];
  for(NSString*name in m.modelDescription.inputDescriptionsByName){
    MLMultiArrayConstraint*c=m.modelDescription.inputDescriptionsByName[name].multiArrayConstraint;
    MLMultiArray*a=[[MLMultiArray alloc] initWithShape:c.shape dataType:MLMultiArrayDataTypeFloat16 error:nil];
    NSInteger n=a.count; uint16_t*buf=calloc(n,2); NSData*f=files[name];
    if(f) memcpy(buf,(const uint16_t*)f.bytes+(size_t)set*n,n*2);
    else { for(NSInteger i=0;i<n;i++) buf[i]=0x3400+(i*2654435761u>>7)%0x0800; }
    copyarr(a,buf,1); free(buf); d[name]=a;
  }
  return d;
}
static int cmpd(const void*a,const void*b){ double x=*(double*)a,y=*(double*)b; return x<y?-1:x>y; }

int main(int argc,char**argv){ @autoreleasepool{
  io_init(); const char*mode=argv[1];
  if(!strcmp(mode,"gpu")){
    id<MTLDevice> dev=MTLCreateSystemDefaultDevice(); NSError*e=nil;
    id<MTLLibrary> l=[dev newLibraryWithSource:@"#include <metal_stdlib>\nusing namespace metal; kernel void k(device float*b[[buffer(0)]],uint i[[thread_position_in_grid]]){float x=b[i];for(int n=0;n<4000;n++)x=fma(x,0.9999f,0.0001f);b[i]=x;}" options:nil error:&e];
    id<MTLComputePipelineState> p=[dev newComputePipelineStateWithFunction:[l newFunctionWithName:@"k"] error:&e];
    id<MTLCommandQueue> q=[dev newCommandQueue]; id<MTLBuffer> b=[dev newBufferWithLength:4<<20 options:0];
    double end=now()+atof(argv[2]);
    while(now()<end){ @autoreleasepool{ id<MTLCommandBuffer> cb=[q commandBuffer]; id<MTLComputeCommandEncoder> en=[cb computeCommandEncoder];
      [en setComputePipelineState:p]; [en setBuffer:b offset:0 atIndex:0];
      [en dispatchThreads:MTLSizeMake(1<<20,1,1) threadsPerThreadgroup:MTLSizeMake(256,1,1)]; [en endEncoding]; [cb commit]; [cb waitUntilCompleted]; } }
    puts("gpu done"); return 0;
  }
  const char*path=argv[2];
  if(!strcmp(mode,"plan")){
    MLModelConfiguration*cf=[MLModelConfiguration new]; cf.computeUnits=MLComputeUnitsCPUAndNeuralEngine;
    dispatch_semaphore_t s=dispatch_semaphore_create(0);
    [MLComputePlan loadContentsOfURL:[NSURL fileURLWithPath:@(path)] configuration:cf completionHandler:^(MLComputePlan*p,NSError*e){
      if(!p) printf("plan error %s\n",e.description.UTF8String);
      else { for(MLModelStructureProgramOperation*op in p.modelStructure.program.functions[@"main"].block.operations){
          if([op.operatorName hasSuffix:@"const"]) continue;
          MLComputePlanDeviceUsage*u=[p computeDeviceUsageForMLProgramOperation:op];
          const char*dv=!u?"none":[u.preferredComputeDevice isKindOfClass:[MLNeuralEngineComputeDevice class]]?"ANE":[u.preferredComputeDevice isKindOfClass:[MLCPUComputeDevice class]]?"CPU":"GPU";
          printf("%s=%s ",op.operatorName.UTF8String,dv); } puts(""); }
      dispatch_semaphore_signal(s); }];
    dispatch_semaphore_wait(s,DISPATCH_TIME_FOREVER); return 0;
  }
  MLModel*m=load(path); NSError*e=nil;
  NSString*outName=m.modelDescription.outputDescriptionsByName.allKeys[0];
  if(!strcmp(mode,"run")){
    int sets=atoi(argv[3]); NSMutableDictionary*files=[NSMutableDictionary new];
    for(int i=5;i<argc;i++){ NSArray*kv=[@(argv[i]) componentsSeparatedByString:@"="]; files[kv[0]]=[NSData dataWithContentsOfFile:kv[1]]; }
    NSMutableData*out=[NSMutableData new]; CFDictionaryRef s0=io_snap();
    for(int s=0;s<sets;s++){ @autoreleasepool{
      id<MLFeatureProvider> in=[[MLDictionaryFeatureProvider alloc] initWithDictionary:make_inputs(m,files,s) error:&e];
      id<MLFeatureProvider> r=[m predictionFromFeatures:in error:&e]; if(!r){fprintf(stderr,"pred: %s\n",e.description.UTF8String);return 3;}
      MLMultiArray*a=[r featureValueForName:outName].multiArrayValue;
      if(a.dataType!=MLMultiArrayDataTypeFloat16){fprintf(stderr,"output not fp16\n");return 4;}
      uint16_t*buf=malloc(a.count*2); copyarr(a,buf,0); [out appendBytes:buf length:a.count*2]; free(buf); } }
    usleep(200000); Cnt c=io_delta(s0);
    [out writeToFile:@(argv[4]) atomically:YES];
    printf("sets=%d ane_rd_per_set=%.0f ane_wr_per_set=%.0f ane_mJ=%.0f\n",sets,c.rd/sets,c.wr/sets,c.mj); return 0;
  }
  NSMutableDictionary*none=[NSMutableDictionary new];
  id<MLFeatureProvider> in=[[MLDictionaryFeatureProvider alloc] initWithDictionary:make_inputs(m,none,0) error:&e];
  if(!strcmp(mode,"time")){
    int n=atoi(argv[3]); double gap=atof(argv[4])/1000, warm=atof(argv[6]); set_qos(argv[5]);
    double t0=now(); int w=0; while(now()-t0<warm){ @autoreleasepool{ [m predictionFromFeatures:in error:&e]; w++; } }
    double*t=malloc(n*sizeof(double)); CFDictionaryRef s0=io_snap(); double a=now();
    for(int i=0;i<n;i++){ @autoreleasepool{ if(gap>0) usleep((useconds_t)(gap*1e6));
      double b=now(); if(![m predictionFromFeatures:in error:&e]) return 3; t[i]=(now()-b)*1000; } }
    double wall=now()-a; Cnt c=io_delta(s0); double first=t[0]; qsort(t,n,sizeof(double),cmpd);
    printf("n=%d warm=%d p10=%.3f med=%.3f p90=%.3f min=%.3f first=%.3f ms rd=%.0f wr=%.0f mJ=%.3f/req act_frac=%.3f wall=%.2f\n",
      n,w,t[n/10],t[n/2],t[n*9/10],t[0],first,c.rd/n,c.wr/n,c.mj/n,c.act/wall,wall); return 0;
  }
  if(!strcmp(mode,"idle")){
    double t0=now(); while(now()-t0<1.5){ @autoreleasepool{ [m predictionFromFeatures:in error:&e]; } }
    double last=now();
    for(int i=0;i<40;i++){ CFDictionaryRef s0=io_snap(); double a=now(); usleep(250000); Cnt c=io_delta(s0); double b=now();
      printf("t=%.2f..%.2f on=%.2f rd=%.0f\n",a-last,b-last,c.act/(b-a),c.rd); CFRelease(s0);} return 0;
  }
  if(!strcmp(mode,"gaps")){
    int reps=atoi(argv[3]);
    for(int r=0;r<reps;r++) for(int i=4;i<argc;i++){ double g=atof(argv[i]); double t0=now();
      while(now()-t0<1.0){ @autoreleasepool{ [m predictionFromFeatures:in error:&e]; } }
      double b0=now(); @autoreleasepool{ [m predictionFromFeatures:in error:&e]; } double warm=(now()-b0)*1000;
      usleep((useconds_t)(g*1e6)); double b=now(); @autoreleasepool{ [m predictionFromFeatures:in error:&e]; }
      printf("gap=%.2f warm_ms=%.2f after_ms=%.2f\n",g,warm,(now()-b)*1000); fflush(stdout); }
    return 0;
  }
  if(!strcmp(mode,"flood")){
    double secs=atof(argv[3]); int th=atoi(argv[4]); const char*q=argv[5]; __block int done=0;
    dispatch_group_t g=dispatch_group_create(); double end=now()+secs;
    for(int k=0;k<th;k++){ NSThread*T=[[NSThread alloc] initWithBlock:^{ set_qos(q); NSError*er=nil;
        while(now()<end){ @autoreleasepool{ [m predictionFromFeatures:in error:&er]; __sync_fetch_and_add(&done,1);} } dispatch_group_leave(g); }];
      dispatch_group_enter(g); T.qualityOfService=!strcmp(q,"ut")?NSQualityOfServiceUtility:!strcmp(q,"bg")?NSQualityOfServiceBackground:NSQualityOfServiceUserInteractive; [T start]; }
    dispatch_group_wait(g,DISPATCH_TIME_FOREVER); printf("flood done=%d per_req_wall_ms=%.2f\n",done,secs*1000/done); return 0;
  }
  return 1;
}}
