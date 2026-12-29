#include <stdint.h>
static inline uint64_t rd(void){uint64_t v;__asm__ volatile("mrs %0, cntvct_el0":"=r"(v));return v;}
/* branch-free capture of n (multiple of 4) reads, low 32 bits */
static inline void capture(uint32_t *p, uint32_t *e){
  __asm__ volatile("1:\n mrs x9, cntvct_el0\n mrs x10, cntvct_el0\n mrs x11, cntvct_el0\n mrs x12, cntvct_el0\n"
    " stp w9,w10,[%0],#8\n stp w11,w12,[%0],#8\n cmp %0,%1\n b.lo 1b\n" :"+r"(p):"r"(e):"x9","x10","x11","x12","cc","memory");
}
