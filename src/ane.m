// ane : run Core ML models and read the Neural Engine's own counters around each batch.
// Reads commands from standard input, one per line, and answers each with one line of JSON.
//   load <id> <model.mlmodelc> <ne|cpu|gpu|all>      load, and time it
//   plan <id>                                        which device Core ML prefers for each operation
//   in   <id> <file>                                 fill the inputs from a file of float16 numbers (default: random)
//   run  <id> <count> <gap_us> <threads> [ticks_file] [out_file]
//                                                    send <count> requests, waiting <gap_us> after each. A gap written p<us>
//                                                    means one request every <us> instead. Optionally save the start and end
//                                                    of each request (24 MHz ticks) and the last output
//   qos  <ui|user|default|utility|bg>                priority of the threads that send requests (starts as ui)
//   drop <id>                                        release the model
//   idle <ms>                                        read the counters over a stretch with no requests
//   energy                                           the system's energy counters since boot, in mJ (they update every few minutes)
//   watts <ms>                                       average whole-system power (sensor PSTR, updated once a second) over <ms>
// Build: clang -O2 -fobjc-arc -o bin/ane src/ane.m -framework Foundation -framework CoreML -framework CoreVideo -framework IOSurface -framework IOKit -lIOReport
#import <Foundation/Foundation.h>
#import <CoreML/CoreML.h>
#import <CoreVideo/CoreVideo.h>
#include <mach/mach_time.h>
#include <pthread.h>
#include <IOKit/IOKitLib.h>
typedef void* Sub;
extern CFMutableDictionaryRef IOReportCopyChannelsInGroup(CFStringRef,CFStringRef,uint64_t,uint64_t,uint64_t);
extern void IOReportMergeChannels(CFMutableDictionaryRef,CFMutableDictionaryRef,CFTypeRef);
extern Sub IOReportCreateSubscription(void*,CFMutableDictionaryRef,CFMutableDictionaryRef*,uint64_t,CFTypeRef);
extern CFDictionaryRef IOReportCreateSamples(Sub,CFMutableDictionaryRef,CFTypeRef),IOReportCreateSamplesDelta(CFDictionaryRef,CFDictionaryRef,CFTypeRef);
extern CFStringRef IOReportChannelGetSubGroup(CFDictionaryRef),IOReportChannelGetChannelName(CFDictionaryRef),IOReportStateGetNameForIndex(CFDictionaryRef,int);
extern int IOReportChannelGetFormat(CFDictionaryRef),IOReportStateGetCount(CFDictionaryRef);
extern int64_t IOReportSimpleGetIntegerValue(CFDictionaryRef,int),IOReportStateGetResidency(CFDictionaryRef,int);

static Sub sub; static CFMutableDictionaryRef chans;
static double us(uint64_t t){return t/24.0;}                       // 24 MHz counter
static uint64_t now(void){return mach_absolute_time();}

static BOOL wanted(CFDictionaryRef x){                             // keep only this engine's channels
  NSString*g=(__bridge NSString*)IOReportChannelGetSubGroup(x),*n=(__bridge NSString*)IOReportChannelGetChannelName(x);
  if([g isEqual:@"Perf Counters"]) return [n hasPrefix:@"ANE"];
  if([g isEqual:@"ane0 0"]) return [n containsString:@"First Level Interrupt Handler Count"];
  if([g isEqual:@"Cluster Power States"]) return [n hasPrefix:@"ANE"];
  if([g isEqual:@"Events"]) return [n hasPrefix:@"SOC0_ANE"]||[n containsString:@"ANE0_DITHR"]||[n containsString:@"ANE0_ADCLK"];
  if([g isEqual:@"SOC0_ANE_SYS Fl"]) return [n isEqual:@"ANE0-BW"];
  return NO;
}
static void setup(void){
  CFMutableDictionaryRef all=NULL; const char*groups[]={"AMC Stats","Interrupt Statistics (by index)","SoC Stats","PMP"};
  for(int i=0;i<4;i++){
    CFMutableDictionaryRef c=IOReportCopyChannelsInGroup((__bridge CFStringRef)@(groups[i]),NULL,0,0,0); if(!c) continue;
    if(!all) all=c; else IOReportMergeChannels(all,c,NULL);
  }
  NSMutableDictionary*d=(__bridge NSMutableDictionary*)all; NSMutableArray*keep=[NSMutableArray array];
  for(id c in d[@"IOReportChannels"]) if(wanted((__bridge CFDictionaryRef)c)) [keep addObject:c];
  d[@"IOReportChannels"]=keep;
  sub=IOReportCreateSubscription(NULL,all,&chans,0,NULL);
}
static NSDictionary*energy(void){                                 // group "Energy Model"
  static Sub es; static CFMutableDictionaryRef ec; if(!es) es=IOReportCreateSubscription(NULL,IOReportCopyChannelsInGroup(CFSTR("Energy Model"),NULL,0,0,0),&ec,0,NULL);
  NSMutableDictionary*o=[NSMutableDictionary dictionary]; NSDictionary*d=(__bridge_transfer NSDictionary*)IOReportCreateSamples(es,ec,NULL);
  for(id c in d[@"IOReportChannels"]){ NSString*n=(__bridge NSString*)IOReportChannelGetChannelName((__bridge CFDictionaryRef)c); if([@[@"ANE0",@"CPU Energy",@"DRAM0"] containsObject:n]) o[n]=@(IOReportSimpleGetIntegerValue((__bridge CFDictionaryRef)c,0)); }
  return o;
}
static CFDictionaryRef snap(void){return IOReportCreateSamples(sub,chans,NULL);}
static NSDictionary*delta(CFDictionaryRef a,CFDictionaryRef b){
  NSMutableDictionary*o=[NSMutableDictionary dictionary]; NSDictionary*d=(__bridge_transfer NSDictionary*)IOReportCreateSamplesDelta(a,b,NULL);
  for(id c in d[@"IOReportChannels"]){ CFDictionaryRef x=(__bridge CFDictionaryRef)c; if(!wanted(x)) continue;
    NSString*n=[(__bridge NSString*)IOReportChannelGetChannelName(x) stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceCharacterSet];
    NSString*g=(__bridge NSString*)IOReportChannelGetSubGroup(x);
    if([g isEqual:@"ane0 0"]) n=@"interrupts"; else if([g isEqual:@"Cluster Power States"]) n=[n stringByAppendingString:@" power"]; else if([g hasPrefix:@"SOC0_ANE_SYS"]) n=@"floor";
    if(IOReportChannelGetFormat(x)==2){ NSMutableDictionary*s=[NSMutableDictionary dictionary];
      for(int i=0;i<IOReportStateGetCount(x);i++) s[(__bridge NSString*)IOReportStateGetNameForIndex(x,i)]=@(IOReportStateGetResidency(x,i)); o[n]=s; }
    else o[n]=@(IOReportSimpleGetIntegerValue(x,0)); }
  return o;
}

@interface M:NSObject @property MLModel*m; @property NSURL*url; @property MLModelConfiguration*cfg; @property MLDictionaryFeatureProvider*in; @property MLPredictionOptions*opt; @property NSMutableDictionary*outs; @end
@implementation M @end

// A float16 array on shared memory the engine can read directly. Rows are padded to 64 bytes, as Core Video chooses.
static MLMultiArray*array(NSArray<NSNumber*>*shape,MLMultiArrayDataType t){
  if(t==MLMultiArrayDataTypeFloat16&&shape.count){ size_t w=shape.lastObject.unsignedLongValue,h=1; for(NSUInteger i=0;i+1<shape.count;i++) h*=shape[i].unsignedLongValue;
    CVPixelBufferRef p=NULL; NSDictionary*a=@{(id)kCVPixelBufferIOSurfacePropertiesKey:@{}};
    if(!CVPixelBufferCreate(NULL,w,h,kCVPixelFormatType_OneComponent16Half,(__bridge CFDictionaryRef)a,&p)){ MLMultiArray*m=[[MLMultiArray alloc] initWithPixelBuffer:p shape:shape]; CVPixelBufferRelease(p); if(m) return m; } }
  return [[MLMultiArray alloc] initWithShape:shape dataType:t error:nil];
}
static void each(MLMultiArray*m,void(^f)(void*row,size_t n,size_t first)){                       // visit the array row by row, skipping padding
  NSUInteger r=m.shape.count; size_t w=r?m.shape.lastObject.unsignedLongValue:1,rows=m.count/w,sz=m.dataType==MLMultiArrayDataTypeFloat16?2:m.dataType==MLMultiArrayDataTypeInt32||m.dataType==MLMultiArrayDataTypeFloat32?4:8;
  [m getMutableBytesWithHandler:^(void*b,NSInteger n,NSArray<NSNumber*>*st){ for(size_t i=0;i<rows;i++){ size_t k=i,off=0; for(NSInteger d=(NSInteger)r-2;d>=0;d--){ size_t s=m.shape[d].unsignedLongValue; off+=(k%s)*st[d].unsignedLongValue; k/=s; } f((char*)b+off*sz,w,i*w); } }];
}
static void fill(MLMultiArray*m,NSData*src,size_t*pos){ __block uint32_t s=1; const uint16_t*q=src.bytes; size_t have=src.length/2,base=*pos;
  each(m,^(void*row,size_t n,size_t first){ for(size_t i=0;i<n;i++){ float v; __fp16 h; if(src){ uint16_t u=base+first+i<have?q[base+first+i]:0; memcpy(&h,&u,2); v=h; } else { s=s*1664525u+1013904223u; v=(s>>16)/65536.0f-0.5f; h=v; }
      if(m.dataType==MLMultiArrayDataTypeFloat16) memcpy((char*)row+2*i,&h,2); else if(m.dataType==MLMultiArrayDataTypeFloat32) ((float*)row)[i]=v; else if(m.dataType==MLMultiArrayDataTypeInt32) ((int32_t*)row)[i]=(int32_t)v; } });
  *pos+=m.count; }
static NSString*feed(M*x,NSData*src){ NSMutableDictionary*in=[NSMutableDictionary dictionary]; size_t pos=0;
  for(NSString*k in [x.m.modelDescription.inputDescriptionsByName.allKeys sortedArrayUsingSelector:@selector(compare:)]){ MLMultiArrayConstraint*c=x.m.modelDescription.inputDescriptionsByName[k].multiArrayConstraint; if(!c) return @"input is not an array"; MLMultiArray*a=array(c.shape,c.dataType); fill(a,src,&pos); in[k]=[MLFeatureValue featureValueWithMultiArray:a]; }
  x.in=[[MLDictionaryFeatureProvider alloc] initWithDictionary:in error:nil]; return nil; }

// Read one floating-point sensor from the system management controller.
typedef struct{uint32_t key;struct{uint8_t a,b,c,d;uint16_t e;}vers;struct{uint16_t v,l;uint32_t c,g,m;}pl;struct{uint32_t size,type;uint8_t attr;}info;uint8_t result,status,data8;uint32_t data32;uint8_t bytes[32];}Smc;
static double sensor(const char*k){ static io_connect_t c; if(!c) IOServiceOpen(IOServiceGetMatchingService(0,IOServiceMatching("AppleSMC")),mach_task_self(),0,&c);
  Smc q={0},o={0}; size_t n=sizeof o; q.key=k[0]<<24|k[1]<<16|k[2]<<8|k[3]; q.info.size=4; q.data8=5; if(IOConnectCallStructMethod(c,2,&q,sizeof q,&o,&n)) return NAN; float f; memcpy(&f,o.bytes,4); return f; }

static void say(NSDictionary*d){ NSData*j=[NSJSONSerialization dataWithJSONObject:d options:NSJSONWritingSortedKeys error:nil]; fwrite(j.bytes,1,j.length,stdout); putchar('\n'); fflush(stdout); }
static NSString*unit(id<MLComputeDeviceProtocol>d){ return [d isKindOfClass:MLNeuralEngineComputeDevice.class]?@"ne":[d isKindOfClass:MLGPUComputeDevice.class]?@"gpu":[d isKindOfClass:MLCPUComputeDevice.class]?@"cpu":@"none"; }

static qos_class_t qos=QOS_CLASS_USER_INTERACTIVE;
typedef struct {void*m;long n;double gap,every;uint64_t*t;char*err;} Job;
static void*work(void*a){ Job*j=a; pthread_set_qos_class_self_np(qos,0); M*x=(__bridge M*)j->m;
  MLPredictionOptions*o=[MLPredictionOptions new]; NSMutableDictionary*outs=[NSMutableDictionary dictionary];     // each thread owns its output arrays
  for(NSString*k in x.m.modelDescription.outputDescriptionsByName){ MLMultiArrayConstraint*c=x.m.modelDescription.outputDescriptionsByName[k].multiArrayConstraint; if(c.shape.count) outs[k]=array(c.shape,c.dataType); }
  o.outputBackings=outs; x.outs=outs; uint64_t t0=now();
  for(long i=0;i<j->n;i++) @autoreleasepool{ NSError*e=nil; uint64_t s=now(); id r=[x.m predictionFromFeatures:x.in options:o error:&e]; uint64_t f=now(); j->t[2*i]=s; j->t[2*i+1]=f;
    if(!r&&!j->err) j->err=strdup(e.localizedDescription.UTF8String); if(j->every>0) mach_wait_until(t0+(uint64_t)((i+1)*j->every*24)); else if(j->gap>0) mach_wait_until(f+(uint64_t)(j->gap*24)); }
  return 0; }

int main(void){ @autoreleasepool{ setup(); NSMutableDictionary<NSString*,M*>*ms=[NSMutableDictionary dictionary]; char line[4096];
  while(fgets(line,sizeof line,stdin)) @autoreleasepool{
    NSArray<NSString*>*w=[[@(line) stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet] componentsSeparatedByString:@" "]; NSString*c=w[0]; M*x=w.count>1?ms[w[1]]:nil; NSError*e=nil;
    if([c isEqual:@"idle"]){ CFDictionaryRef a=snap(); uint64_t s=now(); usleep(w[1].intValue*1000); CFDictionaryRef b=snap(); NSMutableDictionary*o=[delta(a,b) mutableCopy]; o[@"wall_us"]=@(us(now()-s)); say(o); CFRelease(a); CFRelease(b); continue; }
    if([c isEqual:@"energy"]){ say(energy()); continue; }
    if([c isEqual:@"watts"]&&w.count>1){ int n=w[1].intValue/100; double t=0; for(int i=0;i<n;i++){ usleep(100000); t+=sensor("PSTR"); } say(@{@"watts":@(n?t/n:0)}); continue; }
    if([c isEqual:@"qos"]&&w.count>1){ NSDictionary*q=@{@"ui":@(QOS_CLASS_USER_INTERACTIVE),@"user":@(QOS_CLASS_USER_INITIATED),@"default":@(QOS_CLASS_DEFAULT),@"utility":@(QOS_CLASS_UTILITY),@"bg":@(QOS_CLASS_BACKGROUND)}; if(!q[w[1]]){ say(@{@"error":@"unknown priority"}); continue; } qos=[q[w[1]] unsignedIntValue]; say(@{@"ok":@1}); continue; }
    if([c isEqual:@"load"]){ x=[M new]; x.url=[NSURL fileURLWithPath:w[2]]; x.cfg=[MLModelConfiguration new];
      x.cfg.computeUnits=[w[3] isEqual:@"ne"]?MLComputeUnitsCPUAndNeuralEngine:[w[3] isEqual:@"gpu"]?MLComputeUnitsCPUAndGPU:[w[3] isEqual:@"cpu"]?MLComputeUnitsCPUOnly:MLComputeUnitsAll;
      uint64_t s=now(); x.m=[MLModel modelWithContentsOfURL:x.url configuration:x.cfg error:&e]; double t=us(now()-s); NSString*bad=x.m?feed(x,nil):e.localizedDescription;
      if(bad) say(@{@"error":bad}); else { ms[w[1]]=x; say(@{@"load_us":@(t)}); } continue; }
    if(!x){ say(@{@"error":@"no such model or command"}); continue; }
    if([c isEqual:@"drop"]){ [ms removeObjectForKey:w[1]]; x=nil; say(@{@"ok":@1}); continue; }
    if([c isEqual:@"in"]){ NSData*d=[NSData dataWithContentsOfFile:w[2]]; if(!d){ say(@{@"error":@"cannot read the input file"}); continue; } NSString*bad=feed(x,d); say(bad?@{@"error":bad}:@{@"ok":@1}); continue; }
    if([c isEqual:@"plan"]){ __block NSMutableArray*rows=[NSMutableArray array]; __block NSString*bad=nil; dispatch_semaphore_t q=dispatch_semaphore_create(0);
      [MLComputePlan loadContentsOfURL:x.url configuration:x.cfg completionHandler:^(MLComputePlan*p,NSError*er){ if(!p) bad=er.localizedDescription; else for(MLModelStructureProgramOperation*op in p.modelStructure.program.functions[@"main"].block.operations){
          MLComputePlanDeviceUsage*u=[p computeDeviceUsageForMLProgramOperation:op]; if(!u) continue; NSMutableArray*can=[NSMutableArray array]; for(id d in u.supportedComputeDevices) [can addObject:unit(d)];
          [rows addObject:@[op.operatorName,unit(u.preferredComputeDevice),can,@([p estimatedCostOfMLProgramOperation:op].weight)]]; } dispatch_semaphore_signal(q); }];
      dispatch_semaphore_wait(q,DISPATCH_TIME_FOREVER); say(bad?@{@"error":bad}:@{@"plan":rows}); continue; }
    if([c isEqual:@"run"]&&w.count>=5){ long n=w[2].integerValue; BOOL per=[w[3] hasPrefix:@"p"]; double gap=per?0:w[3].doubleValue,every=per?[w[3] substringFromIndex:1].doubleValue:0; int th=w[4].intValue; if(n<1||th<1||th>64){ say(@{@"error":@"bad count or threads"}); continue; }
      uint64_t*t=calloc(2*n*th,8); Job j[64]; pthread_t p[64]; CFDictionaryRef a=snap(); uint64_t s=now();
      for(int i=0;i<th;i++){ j[i]=(Job){(__bridge void*)x,n,gap,every,t+2*n*i,NULL}; pthread_create(p+i,0,work,j+i); } for(int i=0;i<th;i++) pthread_join(p[i],0);
      uint64_t f=now(); CFDictionaryRef b=snap(); NSMutableDictionary*o=[delta(a,b) mutableCopy]; CFRelease(a); CFRelease(b);
      NSMutableArray*L=[NSMutableArray array]; for(long i=0;i<n*th;i++) [L addObject:@(us(t[2*i+1]-t[2*i]))]; [L sortUsingSelector:@selector(compare:)]; long k=n*th;
      o[@"wall_us"]=@(us(f-s)); o[@"n"]=@(k); o[@"min_us"]=L[0]; o[@"p10_us"]=L[k/10]; o[@"med_us"]=L[k/2]; o[@"p90_us"]=L[k*9/10]; o[@"max_us"]=L[k-1]; for(int i=0;i<th;i++) if(j[i].err) o[@"error"]=@(j[i].err);
      if(w.count>5&&![w[5] isEqual:@"-"]) [[NSData dataWithBytes:t length:16*k] writeToFile:w[5] atomically:NO];
      if(w.count>6){ NSMutableData*d=[NSMutableData data]; for(NSString*key in [x.outs.allKeys sortedArrayUsingSelector:@selector(compare:)]){ MLMultiArray*m=x.outs[key]; size_t sz=m.dataType==MLMultiArrayDataTypeFloat16?2:4; each(m,^(void*row,size_t cnt,size_t first){[d appendBytes:row length:cnt*sz];}); } [d writeToFile:w[6] atomically:NO]; }
      free(t); say(o); continue; }
    say(@{@"error":@"unknown command"}); }
}}
