/*
 * file_io.c — C File Manager tương tác (POSIX system calls)
 * Ý 2: Quản lý file bằng C — open/read/write/lseek/stat/rename/unlink/mkdir/opendir
 *
 * Đọc lệnh từ stdin, thực thi bằng system calls, in kết quả ra stdout.
 *
 * Lệnh:
 *   create <path>           open(O_WRONLY|O_CREAT|O_TRUNC, 0644)
 *   write  <path> <text>    open + write()
 *   read   <path>           open + lseek + read()
 *   stat   <path>           stat() — size, permission, mtime
 *   rename <old> <new>      rename()
 *   delete <path>           unlink() hoặc rmdir()
 *   mkdir  <path>           mkdir(0755)
 *   list   [path]           opendir() + readdir()
 *   help                    in hướng dẫn
 *   quit                    thoát
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <time.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <dirent.h>

#define BUFSIZE 4096

static void perm_str(mode_t m, char out[11]) {
    out[0]  = S_ISDIR(m) ? 'd' : '-';
    out[1]  = (m & S_IRUSR) ? 'r' : '-'; out[2]  = (m & S_IWUSR) ? 'w' : '-'; out[3]  = (m & S_IXUSR) ? 'x' : '-';
    out[4]  = (m & S_IRGRP) ? 'r' : '-'; out[5]  = (m & S_IWGRP) ? 'w' : '-'; out[6]  = (m & S_IXGRP) ? 'x' : '-';
    out[7]  = (m & S_IROTH) ? 'r' : '-'; out[8]  = (m & S_IWOTH) ? 'w' : '-'; out[9]  = (m & S_IXOTH) ? 'x' : '-';
    out[10] = '\0';
}

static void do_create(const char *path) {
    printf("  [syscall] open(\"%s\", O_WRONLY|O_CREAT|O_TRUNC, 0644)\n", path);
    int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) { printf("  [FAIL] %s\n", strerror(errno)); return; }
    printf("  [OK] Da tao file: %s  (fd = %d)\n", path, fd);
    close(fd);
    printf("  [syscall] close(fd)\n");
}

static void do_write(const char *path, const char *content) {
    printf("  [syscall] open(\"%s\", O_WRONLY|O_CREAT|O_TRUNC, 0644)\n", path);
    int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) { printf("  [FAIL] %s\n", strerror(errno)); return; }
    size_t len = strlen(content);
    printf("  [syscall] write(fd=%d, buf, %zu)\n", fd, len);
    ssize_t n = write(fd, content, len);
    write(fd, "\n", 1);
    printf("  [OK] Da ghi %zd bytes vao: %s\n", n, path);
    close(fd);
    printf("  [syscall] close(fd)\n");
}

static void do_read(const char *path) {
    printf("  [syscall] open(\"%s\", O_RDONLY)\n", path);
    int fd = open(path, O_RDONLY);
    if (fd < 0) { printf("  [FAIL] %s\n", strerror(errno)); return; }
    printf("  [syscall] lseek(fd, 0, SEEK_SET)\n");
    lseek(fd, 0, SEEK_SET);
    char buf[BUFSIZE];
    printf("  [syscall] read(fd=%d, buf, %d)\n", fd, BUFSIZE);
    ssize_t n = read(fd, buf, sizeof(buf) - 1);
    if (n < 0) { printf("  [FAIL] %s\n", strerror(errno)); close(fd); return; }
    buf[n] = '\0';
    close(fd);
    printf("  [OK] Doc %zd bytes tu: %s\n", n, path);
    printf("  --- NOI DUNG ---\n%s\n  ----------------\n", buf);
    printf("  [syscall] close(fd)\n");
}

static void do_stat(const char *path) {
    struct stat st;
    printf("  [syscall] stat(\"%s\", &st)\n", path);
    if (stat(path, &st) < 0) { printf("  [FAIL] %s\n", strerror(errno)); return; }
    char perm[11]; perm_str(st.st_mode, perm);
    char tbuf[64]; struct tm *tm = localtime(&st.st_mtime);
    strftime(tbuf, sizeof(tbuf), "%Y-%m-%d %H:%M:%S", tm);
    printf("  [OK] Thong tin: %s\n", path);
    printf("    Loai       : %s\n",   S_ISDIR(st.st_mode) ? "Thu muc" : "File thuong");
    printf("    Kich thuoc : %lld bytes\n", (long long)st.st_size);
    printf("    Permission : %s  (octal: %04o)\n", perm, (unsigned)(st.st_mode & 0777));
    printf("    Inode      : %lu\n",  (unsigned long)st.st_ino);
    printf("    Sua cuoi   : %s\n",  tbuf);
}

static void do_rename(const char *old, const char *nw) {
    printf("  [syscall] rename(\"%s\", \"%s\")\n", old, nw);
    if (rename(old, nw) < 0) { printf("  [FAIL] %s\n", strerror(errno)); return; }
    printf("  [OK] Da doi ten: %s  ->  %s\n", old, nw);
}

static void do_delete(const char *path) {
    struct stat st;
    if (stat(path, &st) == 0 && S_ISDIR(st.st_mode)) {
        printf("  [syscall] rmdir(\"%s\")\n", path);
        if (rmdir(path) < 0) { printf("  [FAIL] %s\n", strerror(errno)); return; }
    } else {
        printf("  [syscall] unlink(\"%s\")\n", path);
        if (unlink(path) < 0) { printf("  [FAIL] %s\n", strerror(errno)); return; }
    }
    printf("  [OK] Da xoa: %s\n", path);
}

static void do_mkdir(const char *path) {
    printf("  [syscall] mkdir(\"%s\", 0755)\n", path);
    if (mkdir(path, 0755) < 0) { printf("  [FAIL] %s\n", strerror(errno)); return; }
    printf("  [OK] Da tao thu muc: %s\n", path);
}

static void do_list(const char *path) {
    const char *dir = (path && *path) ? path : ".";
    printf("  [syscall] opendir(\"%s\")\n", dir);
    DIR *d = opendir(dir);
    if (!d) { printf("  [FAIL] %s\n", strerror(errno)); return; }
    printf("  [OK] Noi dung: %s\n", dir);
    printf("  %-11s  %-10s  %s\n", "Permission", "Size(B)", "Ten");
    printf("  %s\n", "-------------------------------------------");
    struct dirent *ent; struct stat st; char full[1024]; char perm[11];
    while ((ent = readdir(d)) != NULL) {
        snprintf(full, sizeof(full), "%s/%s", dir, ent->d_name);
        if (stat(full, &st) == 0) {
            perm_str(st.st_mode, perm);
            printf("  %s  %-10lld  %s\n", perm, (long long)st.st_size, ent->d_name);
        }
    }
    closedir(d);
    printf("  [syscall] closedir()\n");
}

static void print_help(void) {
    printf("  Lenh ho tro (POSIX system calls):\n");
    printf("    create <file>          open(O_CREAT)     — tao file rong\n");
    printf("    write  <file> <text>   open + write()    — ghi noi dung\n");
    printf("    read   <file>          open+lseek+read() — doc file\n");
    printf("    stat   <path>          stat()            — metadata\n");
    printf("    rename <cu> <moi>      rename()          — doi ten\n");
    printf("    delete <path>          unlink()/rmdir()  — xoa\n");
    printf("    mkdir  <dir>           mkdir()           — tao thu muc\n");
    printf("    list   [path]          opendir+readdir() — liet ke\n");
    printf("    quit                                     — thoat\n");
}

int main(void) {
    char cwd[1024]; getcwd(cwd, sizeof(cwd));
    printf("[FileIO] C File Manager — POSIX System Calls Demo\n");
    printf("[FileIO] Working dir: %s\n", cwd);
    printf("[FileIO] Go 'help' de xem lenh, 'quit' de thoat\n\n");
    fflush(stdout);

    char line[BUFSIZE];
    while (fgets(line, sizeof(line), stdin)) {
        line[strcspn(line, "\r\n")] = 0;
        if (!*line) { fflush(stdout); continue; }

        printf("[CMD] > %s\n", line);

        char cmd[64] = {0}, a1[512] = {0}, a2[1024] = {0};
        int n = sscanf(line, "%63s %511s %1023[^\n]", cmd, a1, a2);

        char *arg2 = a2;
        while (*arg2 == ' ') arg2++;

        if      (strcmp(cmd, "quit")   == 0) break;
        else if (strcmp(cmd, "help")   == 0) print_help();
        else if (strcmp(cmd, "create") == 0 && n >= 2) do_create(a1);
        else if (strcmp(cmd, "write")  == 0 && n >= 3) do_write(a1, arg2);
        else if (strcmp(cmd, "read")   == 0 && n >= 2) do_read(a1);
        else if (strcmp(cmd, "stat")   == 0 && n >= 2) do_stat(a1);
        else if (strcmp(cmd, "rename") == 0 && n >= 3) do_rename(a1, arg2);
        else if (strcmp(cmd, "delete") == 0 && n >= 2) do_delete(a1);
        else if (strcmp(cmd, "mkdir")  == 0 && n >= 2) do_mkdir(a1);
        else if (strcmp(cmd, "list")   == 0) do_list(n >= 2 ? a1 : ".");
        else if (strcmp(cmd, "chdir")  == 0 && n >= 2) {
            printf("  [syscall] chdir(\"%s\")\n", a1);
            if (chdir(a1) < 0) printf("  [FAIL] %s\n", strerror(errno));
            else { char cwd[1024]; getcwd(cwd, sizeof(cwd)); printf("  [OK] cwd: %s\n", cwd); }
        }
        else printf("  [?] Lenh khong ro. Go 'help'.\n");

        printf("\n"); fflush(stdout);
    }

    printf("[FileIO] Thoat.\n");
    return 0;
}
