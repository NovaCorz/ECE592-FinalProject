#pragma once
typedef long time_t;
struct timespec { time_t tv_sec; long tv_nsec; };
typedef int clockid_t;
#define CLOCK_MONOTONIC_RAW 4
int clock_gettime(clockid_t, struct timespec *);
