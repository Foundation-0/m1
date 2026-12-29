// load <mode> <seconds> <threads> [qos: ui|bg] : single-unit stimuli. prints per-core occupancy for CPU modes.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#import <Vision/Vision.h>
#import <CoreGraphics/CoreGraphics.h>
#include <Accelerate/Accelerate.h>
#include <pthread.h>
#include <arm_neon.h>
#include <fcntl.h>
#include <mach/mach_time.h>
static uint64_t tend;static char*mode;static int bg;static long occ[16];
static inline int cpu(void){uint64_t x;__asm__ volatile("mrs %0,TPIDR_EL0":"=r"(x));return x&0xf;}
static void*w(void*a){long id=(long)a;pthread_set_qos_class_self_np(bg?QOS_CLASS_BACKGROUND:QOS_CLASS_USER_INTERACTIVE,0);long loc[16]={0};
 double*M=0,*M2=0,*M3=0;uint8_t*B=0;size_t BS=256<<20;
 if(!strcmp(mode,"amx")){M=malloc(512*512*8);M2=malloc(512*512*8);M3=malloc(512*512*8);for(int i=0;i<512*512;i++){M[i]=drand48();M2[i]=drand48();}}
 if(!strncmp(mode,"mem",3)){B=mmap(0,BS,3,MAP_ANON|MAP_PRIVATE,-1,0);memset(B,1,BS);}
 while(mach_absolute_time()<tend){loc[cpu()]++;
  if(!strcmp(mode,"int")){uint64_t x=1,y=3,z=5,q=7;for(int i=0;i<200000;i++)__asm__ volatile("add %0,%0,#1\nadd %1,%1,#3\nadd %2,%2,#5\nadd %3,%3,#7\nadd %0,%0,#1\nadd %1,%1,#3\nadd %2,%2,#5\nadd %3,%3,#7":"+r"(x),"+r"(y),"+r"(z),"+r"(q));}
  else if(!strcmp(mode,"fp")){float32x4_t a[16];for(int i=0;i<16;i++)a[i]=vdupq_n_f32(1.0f+i*.01f);float32x4_t k=vdupq_n_f32(.999f),b=vdupq_n_f32(.001f);for(int i=0;i<50000;i++)for(int j=0;j<16;j++){a[j]=vfmaq_f32(b,a[j],k);__asm__ volatile("":"+w"(a[j]));}}
  else if(!strcmp(mode,"amx")){cblas_dgemm(CblasRowMajor,CblasNoTrans,CblasNoTrans,512,512,512,1,M,512,M2,512,0,M3,512);}
  else if(!strcmp(mode,"memr")){uint8x16_t s=vdupq_n_u8(0);for(size_t i=0;i<BS;i+=64){s=veorq_u8(s,vld1q_u8(B+i));s=veorq_u8(s,vld1q_u8(B+i+32));}__asm__ volatile(""::"w"(s));}
  else if(!strcmp(mode,"memw")){for(size_t i=0;i<BS;i+=64)__asm__ volatile("stnp q0,q0,[%0]\nstnp q0,q0,[%0,#32]"::"r"(B+i):"memory");}
 }
 for(int i=0;i<16;i++)__sync_fetch_and_add(&occ[i],loc[i]);return 0;}
int main(int c,char**v){@autoreleasepool{mode=v[1];double sec=atof(v[2]);int n=atoi(v[3]);bg=c>4&&!strcmp(v[4],"bg");tend=mach_absolute_time()+(uint64_t)(sec*24e6);
 if(!strcmp(mode,"idle")){mach_wait_until(tend);return 0;}
 if(!strncmp(mode,"gpu",3)){id<MTLDevice>d=MTLCreateSystemDefaultDevice();NSError*e;NSString*src=@"#include <metal_stdlib>\nusing namespace metal;kernel void f(device float4*o[[buffer(0)]],uint i[[thread_position_in_grid]]){float4 a=float4(i&1023)*1e-3,b=a+1;for(int k=0;k<4096;k++){a=fma(a,b,0.5f);b=fma(b,a,-0.25f);}o[i&65535]=a+b;}\nkernel void g(device const float4*x[[buffer(1)]],device float4*o[[buffer(0)]],uint i[[thread_position_in_grid]]){float4 s=0;for(int k=0;k<64;k++)s+=x[(i*64+k)&0xffffff];o[i&65535]=s;}";
  id<MTLLibrary>l=[d newLibraryWithSource:src options:nil error:&e];id<MTLComputePipelineState>p=[d newComputePipelineStateWithFunction:[l newFunctionWithName:!strcmp(mode,"gpumem")?@"g":@"f"] error:&e];id<MTLCommandQueue>q=[d newCommandQueue];id<MTLBuffer>o=[d newBufferWithLength:65536*16 options:0],x=[d newBufferWithLength:256<<20 options:0];
  while(mach_absolute_time()<tend)@autoreleasepool{id<MTLCommandBuffer>b=[q commandBuffer];id<MTLComputeCommandEncoder>en=[b computeCommandEncoder];[en setComputePipelineState:p];[en setBuffer:o offset:0 atIndex:0];[en setBuffer:x offset:0 atIndex:1];[en dispatchThreads:MTLSizeMake(!strcmp(mode,"gpumem")?1<<20:1<<19,1,1) threadsPerThreadgroup:MTLSizeMake(256,1,1)];[en endEncoding];[b commit];[b waitUntilCompleted];}return 0;}
 if(!strcmp(mode,"ane")){CGColorSpaceRef cs=CGColorSpaceCreateDeviceRGB();CGContextRef g=CGBitmapContextCreate(0,512,512,8,2048,cs,kCGImageAlphaPremultipliedLast);uint8_t*px=CGBitmapContextGetData(g);for(int i=0;i<512*2048;i++)px[i]=(i*2654435761u)>>24;CGImageRef im=CGBitmapContextCreateImage(g);long k=0;while(mach_absolute_time()<tend)@autoreleasepool{VNImageRequestHandler*h=[[VNImageRequestHandler alloc]initWithCGImage:im options:@{}];[h performRequests:@[[VNClassifyImageRequest new]] error:nil];k++;}printf("ane reqs %ld\n",k);return 0;}
 if(!strcmp(mode,"ssd")){int f=open(v[5],O_RDONLY);fcntl(f,F_NOCACHE,1);off_t z=lseek(f,0,2);uint8_t*b=valloc(8<<20);off_t p=0;long t=0;while(mach_absolute_time()<tend){ssize_t r=pread(f,b,8<<20,p);if(r<=0){p=0;continue;}p+=r;t+=r;if(p>=z)p=0;}printf("ssd %.2f GB/s\n",t/1e9/sec);return 0;}
 pthread_t t[32];for(long i=0;i<n;i++)pthread_create(&t[i],0,w,(void*)i);for(int i=0;i<n;i++)pthread_join(t[i],0);printf("%s x%d%s cores:",mode,n,bg?" bg":"");for(int i=0;i<10;i++)printf(" %ld",occ[i]);puts("");
}}
