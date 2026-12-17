/*
 * Host-side ashmem shim for the isolated offline dex2oat environment where
 * /dev/ashmem is unavailable.  Returns an unlinked regular temporary file
 * descriptor under /work as a plain anonymous backing fd.
 *
 * Freestanding (no headers): libc entry points are declared manually.
 * Target: 32-bit ARM, clang -fPIC -nostdlib.
 */

typedef __SIZE_TYPE__ size_t;

extern int mkstemp(char *template);
extern int unlink(const char *path);
extern int ftruncate(int fd, long length);
extern int close(int fd);

#if defined(__ANDROID__)
extern int *__errno(void);
#define ashmem_errno (*__errno())
#else
extern int *__errno_location(void);
#define ashmem_errno (*__errno_location())
#endif

int ashmem_create_region(const char *name, size_t size)
{
    char path[] = "/work/ash-XXXXXX";
    int saved_errno;
    int fd;

    (void)name;

    fd = mkstemp(path);
    if (fd < 0)
        return -1;

    if (unlink(path) < 0) {
        saved_errno = ashmem_errno;
        close(fd);
        ashmem_errno = saved_errno;
        return -1;
    }

    if (ftruncate(fd, (long)size) < 0) {
        saved_errno = ashmem_errno;
        close(fd);
        ashmem_errno = saved_errno;
        return -1;
    }

    return fd;
}
