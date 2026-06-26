/*
 * file_writer.c — Ghi file bằng POSIX write() syscall
 * Usage: ./file_writer <path>
 * Đọc nội dung từ stdin, ghi vào file bằng open()+write()+close()
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>

int main(int argc, char *argv[])
{
    if (argc < 2) {
        printf("[FAIL] Thieu duong dan file\nUsage: file_writer <path>\n");
        return 1;
    }
    const char *path = argv[1];

    printf("[syscall] open(\"%s\", O_WRONLY|O_CREAT|O_TRUNC, 0644)\n", path);
    fflush(stdout);

    int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) {
        printf("[FAIL] open() that bai: %s\n", strerror(errno));
        return 1;
    }
    printf("  fd = %d\n", fd);
    fflush(stdout);

    char buf[8192];
    size_t total = 0;
    ssize_t n;

    /* Đọc từng chunk từ stdin, ghi vào file */
    while ((n = read(STDIN_FILENO, buf, sizeof(buf))) > 0) {
        printf("[syscall] write(fd=%d, buf, %zd)\n", fd, n);
        fflush(stdout);
        ssize_t wr = write(fd, buf, n);
        if (wr < 0) {
            printf("[FAIL] write() that bai: %s\n", strerror(errno));
            close(fd);
            return 1;
        }
        total += (size_t)wr;
    }

    printf("[syscall] close(fd=%d)\n", fd);
    close(fd);
    printf("[OK] Da ghi %zu bytes vao: %s\n", total, path);
    fflush(stdout);
    return 0;
}
