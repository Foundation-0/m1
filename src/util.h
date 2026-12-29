#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <unistd.h>
#include <math.h>
#include <pthread.h>
#include <pthread/qos.h>
#include <sys/mman.h>
#include <mach/mach_time.h>
static inline uint64_t now(void){uint64_t x;__asm__ volatile("isb\nmrs %0,CNTVCT_EL0":"=r"(x));return x;}
static inline uint64_t nowr(void){uint64_t x;__asm__ volatile("mrs %0,CNTVCT_EL0":"=r"(x));return x;}
static inline int cpu(void){uint64_t x;__asm__ volatile("mrs %0,TPIDR_EL0":"=r"(x));return x&0xf;}
static inline void hi(void){pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);}
static inline void lo(void){pthread_set_qos_class_self_np(QOS_CLASS_BACKGROUND,0);}
