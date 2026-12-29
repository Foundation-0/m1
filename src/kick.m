// kick <seconds> <seed> <out.csv> : at random moments do one short thing and log when (CNTVCT ticks)
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <Vision/Vision.h>
#import <CoreGraphics/CoreGraphics.h>
#include <arm_neon.h>
#include "util.h"
int main(int c,char**v){@autoreleasepool{hi();double sec=atof(v[1]);srand48(atoi(v[2]));
 id<MTLDevice>d=MTLCreateSystemDefaultDevice();NSError*e;NSString*src=@"#include <metal_stdlib>\nusing namespace metal;kernel void f(device float4*o[[buffer(0)]],uint i[[thread_position_in_grid]]){float4 a=float4(i&1023)*1e-3,b=a+1;for(int k=0;k<4096;k++){a=fma(a,b,0.5f);b=fma(b,a,-0.25f);}o[i&65535]=a+b;}";
 id<MTLLibrary>l=[d newLibraryWithSource:src options:nil error:&e];id<MTLComputePipelineState>p=[d newComputePipelineStateWithFunction:[l newFunctionWithName:@"f"] error:&e];id<MTLCommandQueue>q=[d newCommandQueue];id<MTLBuffer>o=[d newBufferWithLength:65536*16 options:0];
 size_t BS=256<<20;uint8_t*B=mmap(0,BS,3,MAP_ANON|MAP_PRIVATE,-1,0);memset(B,1,BS);
 CGColorSpaceRef cs=CGColorSpaceCreateDeviceRGB();CGContextRef g=CGBitmapContextCreate(0,512,512,8,2048,cs,kCGImageAlphaPremultipliedLast);uint8_t*px=CGBitmapContextGetData(g);for(int i=0;i<512*2048;i++)px[i]=(i*2654435761u)>>24;CGImageRef im=CGBitmapContextCreateImage(g);
 void(^gpu)(void)=^{@autoreleasepool{id<MTLCommandBuffer>b=[q commandBuffer];id<MTLComputeCommandEncoder>en=[b computeCommandEncoder];[en setComputePipelineState:p];[en setBuffer:o offset:0 atIndex:0];[en dispatchThreads:MTLSizeMake(1<<20,1,1) threadsPerThreadgroup:MTLSizeMake(256,1,1)];[en endEncoding];[b commit];[b waitUntilCompleted];}};
 void(^mem)(void)=^{uint8x16_t s=vdupq_n_u8(0);for(size_t i=0;i<BS;i+=64){s=veorq_u8(s,vld1q_u8(B+i));s=veorq_u8(s,vld1q_u8(B+i+32));}__asm__ volatile(""::"w"(s));};
 void(^spin)(void)=^{uint64_t x=1,end=now()+240000;while(now()<end)for(int i=0;i<1000;i++)__asm__ volatile("add %0,%0,#1":"+r"(x));};
 void(^ane)(void)=^{@autoreleasepool{VNImageRequestHandler*h=[[VNImageRequestHandler alloc]initWithCGImage:im options:@{}];[h performRequests:@[[VNClassifyImageRequest new]] error:nil];}};
 gpu();mem();spin();ane();ane();sleep(3);
 const char*K[5]={"sham","gpu","mem","cpu","ane"};int ord[5]={0,1,2,3,4},n=0,m=0;static int kind[1024];static uint64_t A[1024],Z[1024];uint64_t end=now()+(uint64_t)(sec*24e6);
 while(now()<end&&m<1024){if(n%5==0)for(int i=4;i>0;i--){int j=(int)(drand48()*(i+1)),t=ord[i];ord[i]=ord[j];ord[j]=t;}int k=ord[n%5];n++;
  mach_wait_until(mach_absolute_time()+(uint64_t)((1.2+drand48())*24e6));uint64_t a=now();if(k==1)gpu();else if(k==2)mem();else if(k==3)spin();else if(k==4)ane();Z[m]=now();A[m]=a;kind[m]=k;m++;}
 FILE*f=fopen(v[3],"w");fprintf(f,"kind,start,end\n");for(int i=0;i<m;i++)fprintf(f,"%s,%llu,%llu\n",K[kind[i]],(unsigned long long)A[i],(unsigned long long)Z[i]);fclose(f);printf("%d triggers\n",m);
}}
