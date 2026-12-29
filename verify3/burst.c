/* burst.c - deliberate on/off load for the stress recording S5.
 * usage: burst SECONDS   Every 4 s: 0.6 s of 8 threads copying memory; every
 * second burst also writes and removes a 256 MB file; every third burst also
 * starts the GPU job for 0.5 s. */
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <mach/mach_time.h>

#define NT 8
#define SZ (64u << 20)
static double now_s(void) {
    static mach_timebase_info_data_t tb;
    if (!tb.denom) mach_timebase_info(&tb);
    return mach_absolute_time() * (double)tb.numer / tb.denom * 1e-9;
}
static char *src[NT], *dst[NT];
static double stop_at;
static void *copy(void *arg) {
    int i = (int)(long)arg;
    while (now_s() < stop_at) memcpy(dst[i], src[i], SZ);
    return 0;
}
int main(int argc, char **argv) {
    if (argc != 2) return 2;
    double total = atof(argv[1]);
    for (int i = 0; i < NT; i++) {
        src[i] = malloc(SZ); dst[i] = malloc(SZ);
        if (!src[i] || !dst[i]) return 1;
        memset(src[i], i + 1, SZ); memset(dst[i], 0, SZ);
    }
    double t0 = now_s();
    int k = 0;
    while (now_s() - t0 + 4.0 < total) {
        sleep(3);
        double began = now_s() - t0;
        stop_at = now_s() + 0.6;
        pid_t gpu = 0;
        if (k % 3 == 2) {
            gpu = fork();
            if (gpu == 0) { execl("./gpuload", "gpuload", "0.5", (char *)0); _exit(127); }
        }
        pthread_t th[NT];
        for (int i = 0; i < NT; i++) pthread_create(&th[i], 0, copy, (void *)(long)i);
        if (k % 2 == 1) {
            FILE *f = fopen("raw/burst.tmp", "wb");
            if (f) {
                for (int j = 0; j < 4; j++) fwrite(src[j % NT], 1, SZ, f);
                fflush(f); fsync(fileno(f)); fclose(f);
                unlink("raw/burst.tmp");
            }
        }
        for (int i = 0; i < NT; i++) pthread_join(th[i], 0);
        fprintf(stderr, "burst %d began %.2f s%s%s\n", k, began, k % 2 == 1 ? " +file" : "", gpu ? " +gpu" : "");
        k++;
        usleep(400000);
    }
    return 0;
}
