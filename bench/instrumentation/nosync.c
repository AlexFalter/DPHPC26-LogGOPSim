/* LD_PRELOAD library for convert tools with "no_sync": upstream's txt2bin ends with sync(), which waits until all of the
 * system's unwritten data is on disk. The self-describing writer doesn't, so upstream is timed with and without it. */
void sync(void) {}
