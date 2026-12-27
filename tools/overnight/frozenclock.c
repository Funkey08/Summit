// Freeze the wall clock for a process (snapshot determinism checks only).
// FROZEN_EPOCH=<unix seconds> picks the instant. Monotonic clocks are left alone.
#include <stdlib.h>
#include <sys/time.h>
#include <time.h>
#include <CoreFoundation/CoreFoundation.h>

#define DYLD_INTERPOSE(_replacement, _replacee) \
  __attribute__((used)) static struct { const void *replacement; const void *replacee; } \
  _interpose_##_replacee __attribute__((section("__DATA,__interpose"))) = { \
    (const void *)(unsigned long)&_replacement, (const void *)(unsigned long)&_replacee };

static double frozen(void) {
  const char *e = getenv("FROZEN_EPOCH");
  return e ? atof(e) : 1798390800.0;
}

static int my_gettimeofday(struct timeval *tv, void *tz) {
  double t = frozen();
  if (tv) { tv->tv_sec = (time_t)t; tv->tv_usec = (suseconds_t)((t - (double)(time_t)t) * 1e6); }
  return 0;
}
DYLD_INTERPOSE(my_gettimeofday, gettimeofday)

static int my_clock_gettime(clockid_t id, struct timespec *ts) {
  if (id == CLOCK_REALTIME) {
    double t = frozen();
    ts->tv_sec = (time_t)t; ts->tv_nsec = (long)((t - (double)(time_t)t) * 1e9);
    return 0;
  }
  return clock_gettime(id, ts);
}
DYLD_INTERPOSE(my_clock_gettime, clock_gettime)

static uint64_t my_clock_gettime_nsec_np(clockid_t id) {
  if (id == CLOCK_REALTIME) return (uint64_t)(frozen() * 1e9);
  return clock_gettime_nsec_np(id);
}
DYLD_INTERPOSE(my_clock_gettime_nsec_np, clock_gettime_nsec_np)

static time_t my_time(time_t *out) {
  time_t t = (time_t)frozen();
  if (out) *out = t;
  return t;
}
DYLD_INTERPOSE(my_time, time)

static CFAbsoluteTime my_CFAbsoluteTimeGetCurrent(void) {
  return frozen() - kCFAbsoluteTimeIntervalSince1970;
}
DYLD_INTERPOSE(my_CFAbsoluteTimeGetCurrent, CFAbsoluteTimeGetCurrent)
