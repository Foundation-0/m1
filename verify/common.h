#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#include <pthread.h>
#include <pthread/qos.h>
static inline uint64_t cnt(void){uint64_t x;__asm__ volatile("isb\n mrs %0, CNTVCT_EL0":"=r"(x)::"memory");return x;}
static inline uint64_t cnt_noisb(void){uint64_t x;__asm__ volatile("mrs %0, CNTVCT_EL0":"=r"(x)::"memory");return x;}
static inline int cpu(void){uint64_t x;__asm__ volatile("mrs %0, TPIDR_EL0":"=r"(x));return x&15;}
static void pcore(void){pthread_set_qos_class_self_np(QOS_CLASS_USER_INTERACTIVE,0);}
