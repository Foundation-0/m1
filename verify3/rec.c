/* rec.c - slow-load recorder written for this check (no outside code).
 *
 * One thread chases a random single-cycle pointer chain (one pointer per
 * 128-byte line) and times every load with CNTVCT_EL0 (24 MHz).
 *
 * usage: rec SECONDS BUF_KB THR_TICKS QOS SAMPLE_LOG2 SEED OUTFILE
 *   BUF_KB      chain size in KiB (1048576 = DRAM; 64 = hits L1)
 *   THR_TICKS   loads with t1-t0 >= THR are stored as "slow"
 *   QOS         ui (performance core) | bg (efficiency core)
 *   SAMPLE_LOG2 every load is also kept with chance 2^-n (0 = keep all)
 *
 * Event kinds: 0 slow load, 1 random sample of loads (exposure),
 *              2 loop gap (time between loads >= GAP ticks; t0 = gap start).
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include <pthread/qos.h>
#include <sys/mman.h>
#include <mach/mach_time.h>

#define GAP_TICKS 36          /* 1.5 us */
#define MS_TICKS  24000

typedef struct { uint64_t t0; uint32_t d; uint16_t cpu; uint16_t kind; } ev_t;
typedef struct { uint64_t cnt; int64_t mach_minus_cnt; int64_t cont_minus_abs; } clk_t_;

static inline uint64_t cnt_before(void) {
    uint64_t t;
    __asm__ volatile("isb\n\tmrs %0, cntvct_el0" : "=r"(t) :: "memory");
    return t;
}
static inline uint64_t cnt_after(void) {
    uint64_t t;
    /* dsb ld: every earlier load has completed; isb: mrs not run early */
    __asm__ volatile("dsb ld\n\tisb\n\tmrs %0, cntvct_el0" : "=r"(t) :: "memory");
    return t;
}
static inline uint64_t xs(uint64_t *s) {
    uint64_t x = *s; x ^= x << 13; x ^= x >> 7; x ^= x << 17; return *s = x;
}
static clk_t_ clocks(void) {
    clk_t_ c;
    uint64_t a = cnt_before();
    uint64_t m = mach_absolute_time();
    uint64_t b = cnt_before();
    c.cnt = (a + b) / 2;
    c.mach_minus_cnt = (int64_t)m - (int64_t)c.cnt;
    c.cont_minus_abs = (int64_t)mach_continuous_time() - (int64_t)mach_absolute_time();
    return c;
}

int main(int argc, char **argv) {
    if (argc != 8) { fprintf(stderr, "usage: rec SECONDS BUF_KB THR QOS SAMPLE_LOG2 SEED OUT\n"); return 2; }
    double secs = atof(argv[1]);
    size_t bytes = (size_t)atoll(argv[2]) * 1024;
    uint32_t thr = (uint32_t)atoi(argv[3]);
    int bg = strcmp(argv[4], "bg") == 0;
    int slog = atoi(argv[5]);
    uint64_t seed = strtoull(argv[6], 0, 10) * 0x9E3779B97F4A7C15ull + 1;
    const char *out = argv[7];

    /* build the chain (Sattolo: one cycle over all lines) */
    size_t n = bytes / 128;
    char *buf = mmap(0, bytes, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0);
    uint32_t *perm = malloc(n * sizeof *perm);
    if (buf == MAP_FAILED || !perm) { perror("alloc"); return 1; }
    for (size_t i = 0; i < n; i++) perm[i] = (uint32_t)i;
    uint64_t rs = seed;
    for (size_t i = n - 1; i > 0; i--) {
        size_t j = xs(&rs) % i;
        uint32_t t = perm[i]; perm[i] = perm[j]; perm[j] = t;
    }
    for (size_t i = 0; i < n; i++) *(void **)(buf + 128 * i) = buf + 128 * (size_t)perm[i];
    free(perm);

    /* event store, touched up front so recording causes no page faults */
    double per_s = slog == 0 ? 7.5e6 : 1000000.0;
    size_t cap = (size_t)(secs * per_s) + 1000000;
    ev_t *ev = malloc(cap * sizeof *ev);
    size_t nms = (size_t)(secs * 1000) + 10;
    uint32_t *perms = malloc(nms * sizeof *perms);
    size_t nclk = (size_t)(secs * 100) + 10;
    clk_t_ *clk = malloc(nclk * sizeof *clk);
    if (!ev || !perms || !clk) { perror("alloc"); return 1; }
    memset(ev, 1, cap * sizeof *ev);
    memset(perms, 0, nms * sizeof *perms);
    memset(clk, 0, nclk * sizeof *clk);

    pthread_set_qos_class_self_np(bg ? QOS_CLASS_BACKGROUND : QOS_CLASS_USER_INTERACTIVE, 0);

    void **p = (void **)buf;
    for (size_t i = 0; i < 2000000; i++) __asm__ volatile("ldr %0, [%0]" : "+r"(p) :: "memory");

    /* raise the threshold if more than 0.5% of loads would count as slow
       (efficiency core, loaded memory); measured on 1e6 timed loads */
    {
        static uint32_t h[4096];
        for (int i = 0; i < 1000000; i++) {
            uint64_t a = cnt_before();
            __asm__ volatile("ldr %0, [%0]" : "+r"(p) :: "memory");
            uint64_t d = cnt_after() - a;
            h[d < 4095 ? d : 4095]++;
        }
        uint64_t above = h[4095];          /* loads with d >= t */
        uint32_t t = 4095;
        while (t > thr && above + h[t - 1] <= 5000) { t--; above += h[t]; }
        fprintf(stderr, "rec: warm-up ticks share 2:%u 3:%u 4:%u 5:%u 6:%u 7+:...; threshold %u -> %u\n",
                h[2], h[3], h[4], h[5], h[6], thr, t > thr ? t : thr);
        if (t > thr) thr = t;
    }

    uint64_t smask = slog == 0 ? 0 : ((1ull << slog) - 1);
    uint64_t start = cnt_before();
    uint64_t stop = start + (uint64_t)(secs * 24e6);
    uint64_t prev_t1 = start, next_clk = start;
    size_t ne = 0, nc = 0, total = 0, dropped = 0, backwards = 0;
    size_t cpu = 0;

#define PUT(T0, D, K) do { if (ne < cap) { pthread_cpu_number_np(&cpu); \
        ev[ne].t0 = (T0); ev[ne].d = (uint32_t)(D); ev[ne].cpu = (uint16_t)cpu; ev[ne].kind = (K); ne++; } \
        else dropped++; } while (0)

    for (;;) {
        uint64_t t0 = cnt_before();
        __asm__ volatile("ldr %0, [%0]" : "+r"(p) :: "memory");
        uint64_t t1 = cnt_after();
        uint32_t d = (uint32_t)(t1 - t0);
        total++;
        if (t0 < prev_t1) backwards++;
        else if (t0 - prev_t1 >= GAP_TICKS) PUT(prev_t1, t0 - prev_t1, 2);
        prev_t1 = t1;
        if (d >= thr) PUT(t0, d, 0);
        if ((xs(&rs) & smask) == 0) PUT(t0, d, 1);
        size_t ms = (t0 - start) / MS_TICKS;
        if (ms < nms) perms[ms]++;
        if (t0 >= next_clk) {
            if (nc < nclk) clk[nc++] = clocks();
            next_clk += MS_TICKS * 10;
            prev_t1 = cnt_before();   /* do not report our own bookkeeping as a gap */
        }
        if (t0 >= stop) break;
    }
    uint64_t finish = cnt_before();

    FILE *f = fopen(out, "wb");
    if (!f) { perror("open"); return 1; }
    uint64_t h[8] = { 0x3143455245564552ull /* magic */, ne,
                      (uint64_t)(secs * 1000) | ((uint64_t)thr << 32), nc,
                      start, finish, total, dropped };
    fwrite(h, sizeof h, 1, f);
    fwrite(ev, sizeof *ev, ne, f);
    fwrite(perms, sizeof *perms, (size_t)(secs * 1000), f);
    fwrite(clk, sizeof *clk, nc, f);
    fclose(f);
    fprintf(stderr, "rec: events=%zu loads=%zu dropped=%zu backwards=%zu thr=%u secs=%.3f end_ptr=%p\n",
            ne, total, dropped, backwards, thr, (finish - start) / 24e6, (void *)p);
    return 0;
}
