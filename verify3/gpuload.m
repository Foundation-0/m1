// Deliberate GPU memory load for one stress recording. usage: gpuload SECONDS
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <mach/mach_time.h>

int main(int argc, char **argv) {
    @autoreleasepool {
        if (argc != 2) return 2;
        double secs = atof(argv[1]);
        id<MTLDevice> dev = MTLCreateSystemDefaultDevice();
        if (!dev) { fprintf(stderr, "no Metal device\n"); return 1; }
        NSString *src = @"#include <metal_stdlib>\nusing namespace metal;\n"
            "kernel void k(device float *a [[buffer(0)]], device const float *b [[buffer(1)]],\n"
            "              uint i [[thread_position_in_grid]]) {\n"
            "  float x = b[(i * 40503u) & ((1u << 26) - 1)];\n"
            "  for (int j = 0; j < 32; j++) x = x * 1.0001f + 0.5f;\n"
            "  a[(i * 33u) & ((1u << 26) - 1)] = x;\n}\n";
        NSError *err = nil;
        id<MTLLibrary> lib = [dev newLibraryWithSource:src options:nil error:&err];
        if (!lib) { NSLog(@"%@", err); return 1; }
        id<MTLComputePipelineState> pso = [dev newComputePipelineStateWithFunction:[lib newFunctionWithName:@"k"] error:&err];
        if (!pso) { NSLog(@"%@", err); return 1; }
        id<MTLCommandQueue> q = [dev newCommandQueue];
        id<MTLBuffer> a = [dev newBufferWithLength:(1u << 28) options:MTLResourceStorageModePrivate];
        id<MTLBuffer> b = [dev newBufferWithLength:(1u << 28) options:MTLResourceStorageModePrivate];
        mach_timebase_info_data_t tb;
        mach_timebase_info(&tb);
        uint64_t t0 = mach_absolute_time();
        double el = 0;
        long n = 0;
        while (el < secs) {
            @autoreleasepool {
                id<MTLCommandBuffer> cb = [q commandBuffer];
                id<MTLComputeCommandEncoder> e = [cb computeCommandEncoder];
                [e setComputePipelineState:pso];
                [e setBuffer:a offset:0 atIndex:0];
                [e setBuffer:b offset:0 atIndex:1];
                [e dispatchThreads:MTLSizeMake(1u << 22, 1, 1) threadsPerThreadgroup:MTLSizeMake(256, 1, 1)];
                [e endEncoding];
                [cb commit];
                [cb waitUntilCompleted];
                n++;
            }
            el = (mach_absolute_time() - t0) * (double)tb.numer / tb.denom * 1e-9;
        }
        fprintf(stderr, "gpuload: %ld batches in %.1f s on %s\n", n, el, dev.name.UTF8String);
    }
    return 0;
}
