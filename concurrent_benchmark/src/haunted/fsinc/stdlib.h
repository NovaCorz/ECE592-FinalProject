#pragma once
#include <stddef.h>
unsigned long long strtoull(const char *, char **, int);
void exit(int) __attribute__((noreturn));
void *malloc(size_t);
void free(void *);
