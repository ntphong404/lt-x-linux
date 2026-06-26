/*
 * process_mgr.c — Quản lý tiến trình bằng C syscalls
 * Usage:
 *   ./process_mgr kill <pid> <signum>   — gửi signal bằng kill() syscall
 *   ./process_mgr info <pid>            — đọc /proc/<pid>/status bằng open()+read()
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>
#include <unistd.h>
#include <errno.h>
#include <fcntl.h>
#include <sys/types.h>

static const char *sig_name(int sig) {
    switch (sig) {
        case SIGTERM: return "SIGTERM";
        case SIGKILL: return "SIGKILL";
        case SIGINT:  return "SIGINT";
        case SIGSTOP: return "SIGSTOP";
        case SIGCONT: return "SIGCONT";
        default:      return "SIG?";
    }
}

static void do_kill(pid_t pid, int sig)
{
    printf("[syscall] kill(%d, %s(%d))\n", pid, sig_name(sig), sig);
    fflush(stdout);

    int ret = kill(pid, sig);
    if (ret == 0) {
        printf("[OK] Da gui %s toi PID %d\n", sig_name(sig), pid);
    } else {
        printf("[FAIL] %s\n", strerror(errno));
        if (errno == EPERM)
            printf("  Khong du quyen — chi kill duoc tien trinh cua user hien tai\n");
        if (errno == ESRCH)
            printf("  PID %d khong ton tai\n", pid);
    }
    fflush(stdout);
}

static void do_info(pid_t pid)
{
    char path[64];
    snprintf(path, sizeof(path), "/proc/%d/status", pid);

    printf("[syscall] open(\"%s\", O_RDONLY)\n", path);
    fflush(stdout);

    int fd = open(path, O_RDONLY);
    if (fd < 0) {
        printf("[FAIL] %s\n", strerror(errno));
        if (errno == ENOENT) printf("  PID %d khong ton tai\n", pid);
        fflush(stdout);
        return;
    }

    char buf[8192];
    printf("[syscall] read(fd=%d, buf, 8192)\n", fd);
    ssize_t n = read(fd, buf, sizeof(buf) - 1);
    close(fd);
    printf("[syscall] close(fd)\n\n");

    if (n < 0) { printf("[FAIL] read: %s\n", strerror(errno)); fflush(stdout); return; }
    buf[n] = '\0';

    /* In các field quan trọng */
    printf("--- Thong tin PID %d ---\n", pid);
    char *line = strtok(buf, "\n");
    while (line) {
        if (strncmp(line, "Name:",    5) == 0 ||
            strncmp(line, "Pid:",     4) == 0 ||
            strncmp(line, "PPid:",    5) == 0 ||
            strncmp(line, "State:",   6) == 0 ||
            strncmp(line, "VmRSS:",   6) == 0 ||
            strncmp(line, "VmSize:",  7) == 0 ||
            strncmp(line, "Threads:", 8) == 0 ||
            strncmp(line, "Uid:",     4) == 0) {
            printf("  %s\n", line);
        }
        line = strtok(NULL, "\n");
    }
    fflush(stdout);
}

int main(int argc, char *argv[])
{
    if (argc < 3) {
        printf("Usage: process_mgr kill <pid> <sig> | info <pid>\n");
        return 1;
    }

    const char *cmd = argv[1];

    if (strcmp(cmd, "kill") == 0 && argc >= 4) {
        pid_t pid = (pid_t)atoi(argv[2]);
        int   sig = atoi(argv[3]);
        if (pid <= 0) { printf("[FAIL] PID khong hop le\n"); return 1; }
        do_kill(pid, sig);

    } else if (strcmp(cmd, "info") == 0) {
        pid_t pid = (pid_t)atoi(argv[2]);
        if (pid <= 0) { printf("[FAIL] PID khong hop le\n"); return 1; }
        do_info(pid);

    } else {
        printf("[FAIL] Lenh khong xac dinh: %s\n", cmd);
        return 1;
    }

    return 0;
}
