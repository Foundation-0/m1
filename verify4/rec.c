/* rec.c : independent load-latency recorder for Apple silicon (macOS, arm64).
 *
 * usage: rec PREFIX SCHEDULE THRESHOLD_TICKS CAP_MEVENTS SEED role:core[:threshold] [...]
 *   SCHEDULE  comma list: rS = run loads for S seconds, sS = sleep S seconds,
 *             bS = busy-wait on the counter S seconds (no memory traffic)
 *   role      dram (random chain, 1 GiB) or cache (random chain, 16 KiB)
 *   core      P (QoS user-interactive) or E (QoS background)
 *
 * Every loop pass is one dependent load, then a counter read that is ordered
 * after the load (control dependency + isb). A pass that takes at least
 * THRESHOLD_TICKS is stored as one 64-bit word: (end_tick - t0) << 24 | ticks.
 */
#include <pthread.h>
#include <pthread/qos.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>

#define MAXSEG 512
#define MAXTHR 8
#define MAXCPULOG 100000
#define LINE 128

static inline uint64_t cnt_now(void) {
  uint64_t t;
  __asm__ volatile("isb\n mrs %0, cntvct_el0" : "=r"(t));
  return t;
}

/* counter read that cannot run before the load which produced v */
static inline uint64_t cnt_after(const void *v) {
  uint64_t t, x;
  __asm__ volatile("eor %1, %2, %2\n"
                   "cbnz %1, 1f\n"
                   "1: isb\n"
                   "mrs %0, cntvct_el0\n"
                   : "=r"(t), "=&r"(x)
                   : "r"(v)
                   : "memory");
  return t;
}

typedef struct {
  char type;
  double secs;
  uint64_t a, b; /* ticks relative to t0 */
} Step;

typedef struct {
  int idx;
  int is_cache;
  uint64_t thr;
  char core;
  void **chain;
  uint64_t *ev;
  size_t cap, n;
  int overflow;
  uint64_t hist[256];
  uint64_t iters;
  uint64_t seg_first[MAXSEG], seg_last[MAXSEG];
  uint64_t cpu_t[MAXCPULOG];
  int cpu_id[MAXCPULOG];
  int ncpu;
  uint64_t cpu_passes[64];
} Thread;

static Step steps[MAXSEG];
static int nsteps;
static uint64_t thr_ticks;
static _Atomic uint64_t t0_shared;
static _Atomic int ready;

static uint64_t splitmix(uint64_t *s) {
  uint64_t z = (*s += 0x9E3779B97F4A7C15ULL);
  z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
  z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
  return z ^ (z >> 31);
}

/* one random cycle through n lines (Sattolo) */
static void **build_chain(size_t n, uint64_t seed) {
  size_t bytes = n * LINE;
  char *buf = mmap(NULL, bytes, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0);
  if (buf == MAP_FAILED) { perror("mmap"); exit(2); }
  uint32_t *perm = malloc(n * sizeof *perm);
  if (!perm) { perror("malloc"); exit(2); }
  for (size_t i = 0; i < n; i++) perm[i] = (uint32_t)i;
  uint64_t s = seed;
  for (size_t i = n - 1; i > 0; i--) {
    size_t j = splitmix(&s) % i;
    uint32_t tmp = perm[i]; perm[i] = perm[j]; perm[j] = tmp;
  }
  for (size_t i = 0; i < n; i++)
    *(void **)(buf + i * LINE) = buf + (size_t)perm[i] * LINE;
  free(perm);
  return (void **)buf;
}

static void note_cpu(Thread *t, uint64_t rel) {
  size_t c = 0;
  pthread_cpu_number_np(&c);
  if (t->ncpu == 0 || t->cpu_id[t->ncpu - 1] != (int)c) {
    if (t->ncpu < MAXCPULOG) {
      t->cpu_t[t->ncpu] = rel;
      t->cpu_id[t->ncpu] = (int)c;
      t->ncpu++;
    }
  }
}

static void *worker(void *arg) {
  Thread *t = arg;
  pthread_set_qos_class_self_np(t->core == 'E' ? QOS_CLASS_BACKGROUND : QOS_CLASS_USER_INTERACTIVE, 0);
  atomic_fetch_add(&ready, 1);
  uint64_t t0;
  while ((t0 = atomic_load(&t0_shared)) == 0) {
    struct timespec ts = {0, 1000000};
    nanosleep(&ts, NULL);
  }
  void *p = t->chain;
  /* short warm-up so the thread is already on its core at t0 */
  while (cnt_now() < t0) p = *(void *volatile *)p;
  uint64_t *ev = t->ev;
  size_t n = 0, cap = t->cap;
  const uint64_t thr = t->thr;
  for (int s = 0; s < nsteps; s++) {
    uint64_t end = t0 + steps[s].b;
    if (steps[s].type == 'r') {
      uint64_t prev = cnt_after(p);
      uint64_t passes = 0;
      t->seg_first[s] = prev - t0;
      note_cpu(t, prev - t0);
      while (prev < end) {
        p = *(void *volatile *)p;
        uint64_t now = cnt_after(p);
        uint64_t d = now - prev;
        t->hist[d < 255 ? d : 255]++;
        passes++;
        if (__builtin_expect(d >= thr, 0)) {
          if (n < cap) ev[n++] = ((now - t0) << 24) | (d > 0xFFFFFF ? 0xFFFFFF : d);
          else t->overflow = 1;
          note_cpu(t, now - t0);
        } else if (__builtin_expect((passes & 0xFFFF) == 0, 0)) {
          note_cpu(t, now - t0);
        }
        prev = now;
      }
      t->seg_last[s] = prev - t0;
      t->iters += passes;
    } else if (steps[s].type == 's') {
      uint64_t now = cnt_now();
      t->seg_first[s] = now - t0;
      while (now + 24 < end) {
        uint64_t ns = (end - now) * 125 / 3;
        struct timespec ts = {(time_t)(ns / 1000000000ULL), (long)(ns % 1000000000ULL)};
        nanosleep(&ts, NULL);
        now = cnt_now();
      }
      t->seg_last[s] = now - t0;
    } else {
      uint64_t now = cnt_now();
      t->seg_first[s] = now - t0;
      while (now < end) now = cnt_now();
      t->seg_last[s] = now - t0;
    }
  }
  t->n = n;
  __asm__ volatile("" ::"r"(p));
  return NULL;
}

int main(int argc, char **argv) {
  if (argc < 7) { fprintf(stderr, "usage: see source header\n"); return 1; }
  const char *prefix = argv[1];
  thr_ticks = strtoull(argv[3], 0, 10);
  size_t cap = (size_t)(atof(argv[4]) * 1e6);
  uint64_t seed = strtoull(argv[5], 0, 10);
  char *sch = strdup(argv[2]);
  double total = 0;
  for (char *tok = strtok(sch, ","); tok; tok = strtok(NULL, ",")) {
    if (nsteps >= MAXSEG || !strchr("rsb", tok[0])) { fprintf(stderr, "bad schedule\n"); return 1; }
    steps[nsteps].type = tok[0];
    steps[nsteps].secs = atof(tok + 1);
    steps[nsteps].a = (uint64_t)(total * 24e6);
    total += steps[nsteps].secs;
    steps[nsteps].b = (uint64_t)(total * 24e6);
    nsteps++;
  }
  uint64_t frq;
  __asm__ volatile("mrs %0, cntfrq_el0" : "=r"(frq));
  if (frq != 24000000) { fprintf(stderr, "unexpected counter rate %llu\n", frq); return 1; }
  int nthr = argc - 6;
  if (nthr > MAXTHR) return 1;
  Thread *T = calloc(nthr, sizeof *T);
  pthread_t th[MAXTHR];
  for (int i = 0; i < nthr; i++) {
    char *spec = argv[6 + i];
    T[i].idx = i;
    T[i].is_cache = strncmp(spec, "cache", 5) == 0;
    char *c = strchr(spec, ':');
    T[i].core = c ? c[1] : 'P';
    char *c2 = c ? strchr(c + 1, ':') : NULL;
    T[i].thr = c2 ? strtoull(c2 + 1, 0, 10) : thr_ticks; /* optional role:core:threshold */
    T[i].chain = build_chain(T[i].is_cache ? 128 : (1u << 23), seed * 1000 + i + 1);
    T[i].cap = cap;
    T[i].ev = mmap(NULL, cap * 8, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0);
    if (T[i].ev == MAP_FAILED) { perror("mmap ev"); return 2; }
    memset(T[i].ev, 1, cap * 8); /* fault pages in before recording */
  }
  for (int i = 0; i < nthr; i++) pthread_create(&th[i], NULL, worker, &T[i]);
  while (atomic_load(&ready) < nthr) {}
  double la0[3], la1[3];
  getloadavg(la0, 3);
  uint64_t t0 = cnt_now() + 4800000; /* 0.2 s */
  atomic_store(&t0_shared, t0);
  for (int i = 0; i < nthr; i++) pthread_join(th[i], NULL);
  getloadavg(la1, 3);
  char path[1024];
  snprintf(path, sizeof path, "%s.json", prefix);
  FILE *f = fopen(path, "w");
  if (!f) { perror("fopen"); return 2; }
  fprintf(f, "{\"cntfrq\": %llu, \"t0\": %llu, \"thr\": %llu, \"seed\": %llu,\n", frq, t0, thr_ticks, seed);
  fprintf(f, " \"load_before\": [%.2f, %.2f, %.2f], \"load_after\": [%.2f, %.2f, %.2f],\n",
          la0[0], la0[1], la0[2], la1[0], la1[1], la1[2]);
  fprintf(f, " \"wall_s\": %.3f,\n \"steps\": [", total);
  for (int s = 0; s < nsteps; s++)
    fprintf(f, "%s[\"%c\", %.3f]", s ? ", " : "", steps[s].type, steps[s].secs);
  fprintf(f, "],\n \"threads\": [\n");
  for (int i = 0; i < nthr; i++) {
    Thread *t = &T[i];
    fprintf(f, "  {\"role\": \"%s\", \"core\": \"%c\", \"thr\": %llu, \"n\": %zu, \"overflow\": %d, \"iters\": %llu,\n",
            t->is_cache ? "cache" : "dram", t->core, t->thr, t->n, t->overflow, t->iters);
    fprintf(f, "   \"seg\": [");
    for (int s = 0; s < nsteps; s++)
      fprintf(f, "%s[%llu, %llu]", s ? ", " : "", t->seg_first[s], t->seg_last[s]);
    fprintf(f, "],\n   \"hist\": [");
    for (int k = 0; k < 256; k++) fprintf(f, "%s%llu", k ? "," : "", t->hist[k]);
    fprintf(f, "],\n   \"cpu\": [");
    for (int k = 0; k < t->ncpu; k++)
      fprintf(f, "%s[%llu,%d]", k ? "," : "", t->cpu_t[k], t->cpu_id[k]);
    fprintf(f, "]}%s\n", i + 1 < nthr ? "," : "");
    snprintf(path, sizeof path, "%s.t%d.ev", prefix, i);
    FILE *g = fopen(path, "wb");
    if (!g) { perror("fopen"); return 2; }
    fwrite(t->ev, 8, t->n, g);
    fclose(g);
  }
  fprintf(f, " ]}\n");
  fclose(f);
  for (int i = 0; i < nthr; i++)
    printf("thread %d %s:%c events=%zu overflow=%d passes=%llu cpu_changes=%d\n", i,
           T[i].is_cache ? "cache" : "dram", T[i].core, T[i].n, T[i].overflow, T[i].iters, T[i].ncpu);
  printf("load %.2f -> %.2f\n", la0[0], la1[0]);
  return 0;
}
