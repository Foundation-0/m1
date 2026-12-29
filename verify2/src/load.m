/* Heat schedule: load "idle:20,cpu:30,gpu:30,mem:20" phases.csv */
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <pthread.h>
#include <pthread/qos.h>
#include <stdatomic.h>
#include <arm_neon.h>
#include "cnt.h"
static atomic_int stopf;
static void*cpu_w(void*p){ pthread_set_qos_class_self_np(QOS_CLASS_USER_INITIATED,0);
  float32x4_t a[12]; for(int i=0;i<12;i++)a[i]=vdupq_n_f32(1.0f+i); float32x4_t m=vdupq_n_f32(0.999999f), c=vdupq_n_f32(1e-6f);
  while(!atomic_load(&stopf)){ for(int k=0;k<100000;k++){ for(int i=0;i<12;i++) a[i]=vfmaq_f32(c,a[i],m); __asm__ volatile("":"+w"(a[0]),"+w"(a[5]),"+w"(a[11])); } }
  float s=0; for(int i=0;i<12;i++) s+=vaddvq_f32(a[i]); *(volatile float*)p=s; return 0; }
static void*mem_w(void*p){ (void)p; pthread_set_qos_class_self_np(QOS_CLASS_USER_INITIATED,0);
  size_t n=192u<<20; char*a=malloc(n),*b=malloc(n); memset(a,1,n); memset(b,2,n);
  while(!atomic_load(&stopf)){ memcpy(b,a,n); if(atomic_load(&stopf))break; memcpy(a,b,n); }
  free(a); free(b); return 0; }
static void gpu_run(double until){
  id<MTLDevice>d=MTLCreateSystemDefaultDevice(); if(!d){fprintf(stderr,"no metal\n");exit(1);}
  NSString*src=@"#include <metal_stdlib>\nusing namespace metal;\nkernel void burn(device float4*o [[buffer(0)]], uint i [[thread_position_in_grid]]){ float4 a=float4(i&255)*1e-3f+1.0f, b=a.wzyx; for(int k=0;k<2048;k++){ a=fma(a,float4(0.99999f),b*1e-6f); b=fma(b,float4(0.99999f),a*1e-6f);} o[i&65535]=a+b; }";
  NSError*e=nil; id<MTLLibrary>lib=[d newLibraryWithSource:src options:nil error:&e]; if(!lib){fprintf(stderr,"%s\n",e.description.UTF8String);exit(1);}
  id<MTLComputePipelineState>ps=[d newComputePipelineStateWithFunction:[lib newFunctionWithName:@"burn"] error:&e];
  id<MTLCommandQueue>q=[d newCommandQueue]; id<MTLBuffer>bf=[d newBufferWithLength:65536*16 options:MTLResourceStorageModePrivate];
  dispatch_semaphore_t sem=dispatch_semaphore_create(3);
  while(rd()<(uint64_t)until){ @autoreleasepool{ dispatch_semaphore_wait(sem,DISPATCH_TIME_FOREVER);
    id<MTLCommandBuffer>cb=[q commandBuffer]; id<MTLComputeCommandEncoder>en=[cb computeCommandEncoder]; [en setComputePipelineState:ps]; [en setBuffer:bf offset:0 atIndex:0];
    [en dispatchThreads:MTLSizeMake(1<<17,1,1) threadsPerThreadgroup:MTLSizeMake(256,1,1)]; [en endEncoding];
    [cb addCompletedHandler:^(id<MTLCommandBuffer>x){(void)x; dispatch_semaphore_signal(sem);}]; [cb commit]; } }
  for(int i=0;i<3;i++)dispatch_semaphore_wait(sem,DISPATCH_TIME_FOREVER);
  for(int i=0;i<3;i++)dispatch_semaphore_signal(sem);
}
int main(int argc,char**argv){ @autoreleasepool{
  if(argc<3){fprintf(stderr,"usage\n");return 2;}
  FILE*log=fopen(argv[2],"w"); if(!log){perror("log");return 1;} fprintf(log,"type,start,end\n");
  char*s=strdup(argv[1]),*save=0;
  for(char*t=strtok_r(s,",",&save);t;t=strtok_r(0,",",&save)){
    char type[8]; double sec; if(sscanf(t,"%7[a-z]:%lf",type,&sec)!=2){fprintf(stderr,"bad %s\n",t);return 2;}
    uint64_t st=rd(), en=st+(uint64_t)(sec*24e6);
    if(!strcmp(type,"gpu")) gpu_run((double)en);
    else { int n= !strcmp(type,"cpu")?9: !strcmp(type,"mem")?6:0; pthread_t th[16]; static float sink[16]; atomic_store(&stopf,0);
      for(int i=0;i<n;i++) pthread_create(&th[i],0,!strcmp(type,"cpu")?cpu_w:mem_w,&sink[i]);
      while(rd()<en) usleep(20000);
      atomic_store(&stopf,1); for(int i=0;i<n;i++) pthread_join(th[i],0); }
    fprintf(log,"%s,%llu,%llu\n",type,(unsigned long long)st,(unsigned long long)rd()); fflush(log);
  }
  fclose(log); } return 0; }
