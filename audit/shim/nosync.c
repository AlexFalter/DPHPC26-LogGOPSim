/* Preloaded with LD_PRELOAD by the audit scripts: makes the legacy writer's system-wide sync() a
 * no-op. sync() flushes every mounted file system and blocked forever on a stuck FUSE mount in WSL,
 * leaving the converter in uninterruptible sleep. */
void sync(void) {}
