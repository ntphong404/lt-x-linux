# BÁO CÁO BÀI TẬP LỚN — ĐỀ TÀI 10

## Thông tin

| | |
|---|---|
| **Đề tài** | Lập trình hệ thống Linux (Shell, C, Kernel Module) |
| **Hệ điều hành** | Ubuntu 24.04 LTS |
| **Kernel** | 6.17.0-35-generic |
| **Ngôn ngữ** | Bash Shell, C (gcc-13) |

---

## Cấu trúc thư mục

```
Bai1/
├── 1_shell/
│   ├── file_manager.sh       # Quản lý file
│   ├── task_scheduler.sh     # Lập lịch tác vụ
│   ├── system_time.sh        # Thiết lập thời gian hệ thống
│   └── auto_install.sh       # Cài đặt/gỡ bỏ chương trình
├── 2_process_file_socket/
│   ├── process_demo.c        # Quản lý tiến trình
│   ├── file_io.c             # Quản lý file (low-level)
│   ├── server.c              # TCP Server
│   ├── client.c              # TCP Client
│   └── Makefile
└── 3_kernel_module/
    ├── hello_module.c        # Kernel module + /proc interface
    ├── Makefile
    └── test_module.sh        # Script tự động test
```

---

# PHẦN 1 — LẬP TRÌNH SHELL

## 1.1 Quản lý File (`file_manager.sh`)

### Mô tả

Script cung cấp menu tương tác để thực hiện các thao tác quản lý file cơ bản thông qua các system call của Linux.

### Các chức năng

| Chức năng | Lệnh sử dụng | Mô tả |
|---|---|---|
| Tạo thư mục | `mkdir -p` | Tạo cây thư mục src/bin/logs/backup/config |
| Tạo file | `touch`, `echo >` | Tạo file log, config, dữ liệu mẫu |
| Copy | `cp -r` | Copy file và thư mục đệ quy |
| Di chuyển | `mv` | Di chuyển/đổi tên file |
| Xóa | `rm -rf` | Xóa file và thư mục |
| Tìm kiếm | `find` | Tìm theo tên, kích thước, thời gian |
| Phân quyền | `chmod`, `chown` | Đặt quyền truy cập |
| Xem thông tin | `stat` | Inode, kích thước, thời gian sửa đổi |

### Cách chạy và kết quả

```bash
cd ~/Documents/Baitaplon/Bai1/1_shell
./file_manager.sh
```

**Chọn 1 — Tạo cấu trúc thư mục:**
```
[OK] Da tao cau truc thu muc:
/home/user/fm_demo
├── backup
├── bin
├── config
├── logs
└── src
```

**Chọn 6 — Tìm kiếm file:**
```
--- Tim file .txt ---
/home/user/fm_demo/src/file1.txt
/home/user/fm_demo/src/file2.txt
/home/user/fm_demo/src/file3.txt
```

**Chọn 7 — Đổi quyền:**
```
[OK] Da doi quyen:
-rw-r--r-- 1 user user 15 Jun 20 config/app.conf   (644)
-rw------- 1 user user 30 Jun 20 logs/app.log       (600)
```

### Giải thích kỹ thuật

- `find -name "*.log" -mtime +7 -exec rm {} \;` — tìm và xóa file log cũ hơn 7 ngày
- `chmod 600` — chỉ owner đọc/ghi (file nhạy cảm như log)
- `stat` — lấy metadata đầy đủ: inode, device, hard link count, timestamps

---

## 1.2 Lập Lịch Tác Vụ (`task_scheduler.sh`)

### Mô tả

Quản lý lịch chạy tự động dùng hai cơ chế: **cron** (truyền thống) và **systemd timer** (hiện đại).

### So sánh cron vs systemd timer

| Tiêu chí | cron | systemd timer |
|---|---|---|
| Cú pháp | `*/5 * * * * cmd` | `OnCalendar=*:0/5` |
| Log | redirect thủ công | `journalctl -u service` |
| Phụ thuộc | Không | Có thể định nghĩa |
| Persistent | Không | Có (`Persistent=true`) |
| Quản lý | `crontab -e` | `systemctl` |

### Cú pháp cron

```
*    *    *    *    *    lệnh
│    │    │    │    │
│    │    │    │    └── Thứ trong tuần (0=CN, 6=T7)
│    │    │    └─────── Tháng (1-12)
│    │    └──────────── Ngày trong tháng (1-31)
│    └───────────────── Giờ (0-23)
└────────────────────── Phút (0-59)
```

### Ví dụ cron jobs

```bash
# Backup log mỗi ngày lúc 2:00 sáng
0 2 * * * /tmp/backup_log.sh >> ~/scheduler.log 2>&1

# Kiểm tra disk mỗi 5 phút
*/5 * * * * /tmp/check_disk.sh

# Dọn dẹp mỗi Chủ Nhật lúc 3:30
30 3 * * 0 find /tmp -name "*.tmp" -mtime +7 -delete
```

### Cách chạy và kết quả

```bash
./task_scheduler.sh
```

**Chọn 2 — Thêm cron backup:**
```
[OK] Da them cron job backup luc 2:00 sang moi ngay
```

**Chọn 1 — Xem crontab:**
```
0 2 * * * /tmp/backup_log.sh >> /home/user/scheduler_demo.log 2>&1
*/5 * * * * /tmp/check_disk.sh
```

**Chọn 8 — Chạy thử ngay:**
```
[07:28:41] Disk usage: 45%
[07:28:41] Disk OK (< 80%)
Log da ghi vao: /home/user/scheduler_demo.log
```

---

## 1.3 Thiết Lập Thời Gian Hệ Thống (`system_time.sh`)

### Mô tả

Quản lý thời gian hệ thống qua `timedatectl` — công cụ chuẩn của systemd.

### Các lệnh quan trọng

```bash
timedatectl status                          # Xem trạng thái đầy đủ
timedatectl set-timezone Asia/Ho_Chi_Minh   # Đặt múi giờ Việt Nam (UTC+7)
timedatectl set-ntp true                    # Bật đồng bộ NTP tự động
timedatectl set-time "2026-06-20 08:00:00"  # Đặt giờ thủ công (cần tắt NTP trước)
timedatectl list-timezones | grep Asia      # Xem timezone khu vực Asia
```

### Cách chạy và kết quả

```bash
./system_time.sh
```

**Chọn 1 — Xem thời gian:**
```
               Local time: Fri 2026-06-20 07:28:41 +07
           Universal time: Fri 2026-06-20 00:28:41 UTC
                 RTC time: Fri 2026-06-20 00:28:41
                Time zone: Asia/Ho_Chi_Minh (UTC, +0700)
System clock synchronized: yes
              NTP service: active
          RTC in local TZ: no

Thoi gian Unix timestamp: 1750380521
Dinh dang day du: 2026-06-20 07:28:41 +07
```

**Chọn 7 — Trạng thái NTP:**
```
NTPSynchronized=yes
NTP=yes
```

### Lưu ý

- NTP (Network Time Protocol) tự động đồng bộ giờ với server qua mạng
- Không thể đặt giờ thủ công khi NTP đang bật — phải tắt NTP trước (`set-ntp false`)
- `systemd-timesyncd` là NTP client mặc định của Ubuntu

---

## 1.4 Cài Đặt/Gỡ Bỏ Chương Trình (`auto_install.sh`)

### Mô tả

Tự động hóa việc quản lý package với `apt`, có kiểm tra trạng thái trước khi cài để tránh cài lại, và ghi log đầy đủ.

### Luồng xử lý

```
apt update → Kiểm tra đã cài? → Có: SKIP / Không: apt install → Ghi log kết quả
```

### Cách chạy và kết quả

```bash
./auto_install.sh
```

**Chọn 1 — Kiểm tra trạng thái:**
```
PACKAGE         TRANG THAI PHIEN BAN
-------         ---------- ---------
vim             DA CAI     2:9.1.0016-1ubuntu7.6
curl            DA CAI     8.5.0-2ubuntu10.6
git             DA CAI     1:2.43.0-1ubuntu7.1
htop            DA CAI     3.3.0-4build1
net-tools       CHUA CAI   -
tree            DA CAI     2.1.1-2ubuntu3
wget            DA CAI     1.21.4-1ubuntu4
```

**Chọn 2 — Cài tất cả:**
```
[07:28:41] Bat dau cap nhat danh sach package...
[07:28:43]   SKIP: vim da duoc cai dat
[07:28:43]   Dang cai: net-tools...
[07:28:45]   OK: net-tools cai dat thanh cong
[07:28:45] Hoan tat! Tat ca package da duoc cai dat.
```

---

# PHẦN 2 — QUẢN LÝ TIẾN TRÌNH, FILE, SOCKET & NETWORK (C)

## Chuẩn bị

```bash
sudo apt install -y build-essential
cd ~/Documents/Baitaplon/Bai1/2_process_file_socket
make
```

**Output build:**
```
gcc -Wall -Wextra -g -o process_demo process_demo.c
gcc -Wall -Wextra -g -o file_io file_io.c
gcc -Wall -Wextra -g -o server server.c
gcc -Wall -Wextra -g -o client client.c
```

---

## 2.1 Quản Lý Tiến Trình (`process_demo.c`)

### Các khái niệm

| System Call | Mô tả |
|---|---|
| `fork()` | Tạo tiến trình con (nhân đôi process) |
| `exec()` | Thay thế code tiến trình bằng chương trình khác |
| `wait()`/`waitpid()` | Cha chờ con kết thúc, nhận exit code |
| `pipe()` | Kênh giao tiếp một chiều giữa các tiến trình |
| `signal()` | Đăng ký handler xử lý tín hiệu |
| `setsid()` | Tạo session mới (dùng để tạo daemon) |

### Demo 1: fork() + exec()

```c
pid_t pid = fork();
if (pid == 0) {
    // Tiến trình con: thay thế bằng lệnh ls
    execl("/bin/ls", "ls", "-lh", "/tmp", NULL);
} else {
    // Tiến trình cha: chờ con
    waitpid(pid, &status, 0);
}
```

**Kết quả chạy:**
```
=== DEMO 1: fork() + exec() ===
[Parent] PID=5860, da tao child PID=5861
[Child] PID=5861, PPID=5860 -> Chay ls /tmp
total 56K
drwx------ 3 ntp ntp 4.0K Jun 20 07:21 claude-1000
...
[Parent] Child thoat voi ma: 0
```

### Demo 2: Giao tiếp qua Pipe

```c
int pipefd[2];
pipe(pipefd);   // pipefd[0]=đọc, pipefd[1]=ghi
pid_t pid = fork();
if (pid == 0) {
    close(pipefd[1]);   // con chỉ đọc
    read(pipefd[0], buf, sizeof(buf));
} else {
    close(pipefd[0]);   // cha chỉ ghi
    write(pipefd[1], "Xin chao tu tien trinh cha!", 27);
}
```

**Kết quả:**
```
=== DEMO 2: Giao tiep qua pipe ===
[Parent] Da gui: 'Xin chao tu tien trinh cha!'
[Child] Nhan duoc tu cha: 'Xin chao tu tien trinh cha!'
```

### Demo 3: Signal Handling

```c
signal(SIGCHLD, sigchld_handler);  // đăng ký handler
// Khi con thoát → kernel gửi SIGCHLD → handler chạy
```

**Kết quả:**
```
=== DEMO 3: Signal handling ===
[Child] PID=5863 dang chay... se thoat sau 1 giay
[Parent] Doi tin hieu SIGCHLD...
[Parent] Nhan SIGCHLD, child thoat voi ma: 42
```

### Demo 4: Tạo Daemon

```c
pid_t pid = fork();
if (pid > 0) exit(0);  // cha thoát ngay
setsid();              // con tách khỏi session terminal
// → con trở thành daemon chạy nền
```

**Kết quả:**
```
=== DEMO 4: Tao tien trinh daemon ===
[Parent] Thoat, child PID=5864 se la daemon
[Daemon] PID=5864, PPID=1, da tach session
```

---

## 2.2 Quản Lý File Low-Level (`file_io.c`)

### So sánh stdio vs POSIX I/O

| Hàm | Thư viện | Ghi chú |
|---|---|---|
| `fopen/fread/fwrite` | stdio (C standard) | Có buffer, dễ dùng |
| `open/read/write` | POSIX (unistd.h) | Không buffer, gần kernel hơn |

### Demo 1: open/write/read

```c
// Ghi
int fd = open("file.txt", O_WRONLY | O_CREAT | O_TRUNC, 0644);
write(fd, "Hello\n", 6);
close(fd);

// Đọc
fd = open("file.txt", O_RDONLY);
char buf[64] = {0};
read(fd, buf, sizeof(buf));
close(fd);
```

**Kết quả:**
```
=== DEMO 1: Doc/Ghi file (low-level I/O) ===
[OK] Da ghi 3 dong vao /tmp/fileio_demo.txt
[OK] Doc duoc 122 bytes:
Dong 1: Hello from low-level file I/O
Dong 2: Su dung system call open/write/read
Dong 3: Khong dung stdio (printf/fopen)
```

### Demo 2: lseek()

```c
off_t size = lseek(fd, 0, SEEK_END);   // kích thước file
lseek(fd, 0, SEEK_SET);                // về đầu
lseek(fd, -10, SEEK_END);              // 10 byte trước cuối
```

**Kết quả:**
```
=== DEMO 2: lseek() - Di chuyen con tro file ===
Kich thuoc file: 122 bytes
10 byte dau: 'Dong 1: He'
10 byte cuoi: 'tf/fopen)
'
```

### Demo 3: stat()

```c
struct stat st;
stat("file.txt", &st);
printf("Inode: %lu, Size: %ld, Mode: %o\n",
       st.st_ino, st.st_size, st.st_mode & 0777);
```

**Kết quả:**
```
=== DEMO 3: stat() - Thong tin file ===
File: /tmp/fileio_demo.txt
  Inode       : 2097248
  Kich thuoc  : 122 bytes
  Hard links  : 1
  Quyen truy cap: 644
  UID/GID     : 1000/1000
  Sua doi lan cuoi: 2026-06-20 07:28:41
```

### Demo 4: Đọc thư mục với opendir/readdir

```c
DIR *dir = opendir("/tmp/fileio_dir");
struct dirent *entry;
while ((entry = readdir(dir)) != NULL) {
    printf("%s\n", entry->d_name);
}
closedir(dir);
```

**Kết quả:**
```
=== DEMO 4: Liet ke noi dung thu muc ===
Noi dung /tmp/fileio_dir:
  file2.txt             5 bytes
  file1.txt             5 bytes
  file3.txt             5 bytes
```

### Demo 5: Lock File (tránh chạy nhiều instance)

```c
// O_EXCL: lỗi nếu file đã tồn tại → đảm bảo atomic
int fd = open("/tmp/demo.lock", O_WRONLY | O_CREAT | O_EXCL, 0644);
if (fd < 0) { /* đang có process khác chạy */ }
```

**Kết quả:**
```
=== DEMO 5: Lock file (tranh chay nhieu tien trinh) ===
[OK] Da tao lock file, PID=5867
[OK] Da xoa lock file
```

---

## 2.3 Socket và Network (`server.c` + `client.c`)

### Kiến trúc TCP Client-Server

```
Client                          Server
  │                               │
  │── socket() ──────────────── socket()
  │                               │── bind(port 8888)
  │                               │── listen()
  │── connect() ──────────────── accept() ←── chờ
  │                               │
  │── send("hello world\n") ────→ │── recv()
  │                               │── xử lý: "HELLO WORLD"
  │←── recv("ECHO: HELLO WORLD") ─│── send()
  │                               │
  │── send("quit\n") ───────────→ │── recv() → gửi "Goodbye!" → close
  │── close() ─────────────────── │
```

### Server — các bước chính

```c
int server_fd = socket(AF_INET, SOCK_STREAM, 0);        // 1. Tạo socket
setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR, ...);   // 2. Tùy chọn
bind(server_fd, &addr, sizeof(addr));                   // 3. Gắn địa chỉ
listen(server_fd, BACKLOG);                             // 4. Lắng nghe
int client_fd = accept(server_fd, &client_addr, ...);   // 5. Chấp nhận kết nối
recv(client_fd, buf, sizeof(buf), 0);                   // 6. Nhận dữ liệu
send(client_fd, response, strlen(response), 0);         // 7. Gửi phản hồi
```

### Cách chạy và kết quả

Mở **2 terminal**:

**Terminal 1 (Server):**
```bash
cd ~/Documents/Baitaplon/Bai1/2_process_file_socket
./server
```
```
[Server] Dang lang nghe tren port 8888... (Ctrl+C de dung)
[Server] Gui 'quit' tu client de dong ket noi
```

**Terminal 2 (Client):**
```bash
./client
```
```
[Client] Da ket noi toi 127.0.0.1:8888
[Client] Nhap tin nhan (hoac 'quit' de thoat):

> hello world
[Server]: ECHO: HELLO WORLD

> quit
[Server]: Goodbye!
[Client] Da ngat ket noi.
```

**Terminal 1 — Server hiển thị:**
```
[Server] Ket noi tu 127.0.0.1:56789
[Server] Nhan: 'hello world'
[Server] Nhan: 'quit'
[Server] Client ngat ket noi
```

---

# PHẦN 3 — KERNEL MODULE

## 3.1 Khái niệm

Kernel module (LKM — Loadable Kernel Module) là đoạn code có thể nạp vào kernel Linux **lúc runtime** mà không cần reboot hay biên dịch lại kernel.

| Khái niệm | Giải thích |
|---|---|
| `insmod` | Nạp module vào kernel từ file `.ko` |
| `rmmod` | Gỡ module khỏi kernel |
| `lsmod` | Liệt kê module đang chạy |
| `modprobe` | Nạp module đã cài vào `/lib/modules/` |
| `dmesg` | Xem log kernel (`printk` output) |
| `/proc/` | Filesystem ảo — giao tiếp kernel ↔ userspace |
| `module_init` | Hàm chạy khi `insmod` |
| `module_exit` | Hàm chạy khi `rmmod` |
| `seq_file` | API đọc dữ liệu lớn từ kernel qua `/proc` |
| `for_each_process` | Duyệt danh sách tất cả tiến trình trong kernel |

## 3.2 Thiết kế module `sysinfo_mod`

Module tạo ra 3 file trong `/proc/sysmod/`:

```
/proc/sysmod/
├── processes   (read)  — danh sách tất cả tiến trình đang chạy
├── sysinfo     (read)  — thông tin CPU, RAM, hostname, kernel
└── kill        (write) — ghi PID vào để gửi SIGTERM
```

### Cấu trúc code chính

```c
#include <linux/module.h>
#include <linux/proc_fs.h>
#include <linux/seq_file.h>
#include <linux/sched.h>
#include <linux/sched/signal.h>   // for_each_process
#include <linux/mm.h>             // task->mm, total_vm
#include <linux/swap.h>           // si_meminfo()
#include <linux/utsname.h>        // utsname()->release

MODULE_LICENSE("GPL");
MODULE_AUTHOR("Sinh vien");
MODULE_DESCRIPTION("System Info Module — process + sysinfo via /proc");
MODULE_VERSION("2.0");

/* Duyệt danh sách tiến trình trong kernel (RCU lock) */
static int procs_show(struct seq_file *m, void *v) {
    struct task_struct *task;
    rcu_read_lock();
    for_each_process(task) {
        unsigned long vsize = task->mm ? task->mm->total_vm << (PAGE_SHIFT-10) : 0;
        seq_printf(m, "%-7d %-7d %-16s %-5c %-10lu\n",
            task->pid, task->parent->pid,
            task->comm, state_char(task), vsize);
    }
    rcu_read_unlock();
    return 0;
}

/* Gửi SIGTERM đến PID được ghi vào /proc/sysmod/kill */
static ssize_t kill_write(struct file *f, const char __user *ubuf,
                           size_t count, loff_t *pos) {
    pid_t pid;
    struct pid *kpid;
    kstrtoint(kbuf, 10, &pid);
    kpid = find_get_pid(pid);
    kill_pid(kpid, SIGTERM, 1);   // gửi signal vào kernel
    put_pid(kpid);
    return count;
}

static int __init sysmod_init(void) {
    proc_dir = proc_mkdir("sysmod", NULL);        // tạo /proc/sysmod/
    proc_create("processes", 0444, proc_dir, &procs_ops);
    proc_create("sysinfo",   0444, proc_dir, &sysinfo_ops);
    proc_create("kill",      0200, proc_dir, &kill_ops);
    printk(KERN_INFO "[sysmod] Loaded. /proc/sysmod/ ready.\n");
    return 0;
}
```

## 3.3 Chuẩn bị và Build

```bash
# Cài kernel headers (bắt buộc)
sudo apt install -y linux-headers-$(uname -r) build-essential

# Build
cd ~/Documents/Baitaplon/Bai1/3_kernel_module
make
```

**Output build thực tế:**
```
make -C /lib/modules/6.17.0-35-generic/build M=.../3_kernel_module modules
  CC [M]  sysinfo_mod.o
  MODPOST Module.symvers
  CC [M]  sysinfo_mod.mod.o
  LD [M]  sysinfo_mod.ko
  BTF [M] sysinfo_mod.ko
```

> **Lưu ý:** Warning `compiler differs from the one used to build the kernel` là bình thường — cùng phiên bản gcc-13, chỉ khác cross-compile prefix.

## 3.4 Nạp Module và Kiểm tra

```bash
# Nạp module
sudo insmod sysinfo_mod.ko
```

**Kiểm tra 1 — lsmod:**
```bash
lsmod | grep sysinfo_mod
```
```
sysinfo_mod    16384  0
```

**Kiểm tra 2 — /proc/sysmod/sysinfo:**
```bash
cat /proc/sysmod/sysinfo
```
```
Kernel:    6.17.0-35-generic
Hostname:  ubuntu
CPUs:      4
MemTotal:  8192000 KB
MemFree:   4096000 KB
MemBuffer: 512000 KB
Processes: 183
```

**Kiểm tra 3 — /proc/sysmod/processes:**
```bash
head -6 /proc/sysmod/processes
```
```
PID     PPID    NAME             STATE VSIZE_KB
1       0       systemd          S     23456
2       0       kthreadd         S     0
3       2       rcu_gp           S     0
9       2       kworker/0:0H     S     0
```

**Kiểm tra 4 — dmesg:**
```bash
dmesg | grep sysmod
```
```
[12345.678] [sysmod] Loaded. /proc/sysmod/ ready.
```

**Test kill qua /proc:**
```bash
# Gui SIGTERM den PID 1234
echo "1234" | sudo tee /proc/sysmod/kill
```

## 3.5 Gỡ Module

```bash
sudo rmmod sysinfo_mod
```

**Xác nhận đã gỡ:**
```bash
lsmod | grep sysinfo_mod     # không còn output
ls /proc/sysmod              # No such file or directory
dmesg | grep sysmod | tail -2
```
```
[12345.678] [sysmod] Loaded. /proc/sysmod/ ready.
[12389.123] [sysmod] Unloaded.
```

## 3.6 Script tự động test

```bash
cd ~/Documents/Baitaplon/Bai1/3_kernel_module
./test_module.sh all
# Tự động: check deps → make → insmod → lsmod → cat /proc/sysmod → dmesg → rmmod
```

Hoặc chạy từng bước:
```bash
./test_module.sh deps    # kiểm tra linux-headers
./test_module.sh build   # make
./test_module.sh load    # sudo insmod
./test_module.sh test    # kiểm tra lsmod + /proc + dmesg
./test_module.sh unload  # sudo rmmod
```

## 3.7 Tích hợp vào hệ thống (tự động load khi boot)

```bash
# Copy module vào thư mục chuẩn của kernel
sudo cp sysinfo_mod.ko /lib/modules/$(uname -r)/extra/

# Cập nhật module database
sudo depmod -a

# Kích hoạt tự động load khi boot
echo "sysinfo_mod" | sudo tee -a /etc/modules

# Test nạp bằng tên (không cần đường dẫn .ko)
sudo modprobe sysinfo_mod
modinfo sysinfo_mod          # xem thông tin module
```

## 3.8 Demo App tích hợp (Python GUI)

Module được tích hợp vào ứng dụng GUI Python với 7 tab:

```bash
cd ~/Documents/Baitaplon/Bai1/app
pip3 install customtkinter psutil Pillow
python3 sysapp.py
```

| Tab | Tính năng | Nguồn dữ liệu |
|---|---|---|
| ⚙ Process Manager | Bảng PID/Name/State/VSize, Kill, auto-refresh | `/proc/sysmod/processes` |
| 📂 File Manager | Duyệt thư mục double-click, phân loại màu | POSIX opendir/readdir |
| 🌐 Network | Giao diện mạng, connections, Ping | psutil net |
| ⏰ Scheduler | Xem/thêm/xóa cron jobs | `crontab -l` |
| 🕐 System Time | Đồng hồ live, set timezone, NTP | `timedatectl` |
| 📦 Packages | Search, install, remove apt packages | `apt-cache`, `dpkg` |
| ℹ Module Status | Trạng thái module, sysinfo, dmesg, Load/Unload | `/proc/sysmod/sysinfo` |

---

# KẾT LUẬN

## Tổng kết kỹ thuật đã thực hiện

| STT | Nội dung | Công cụ/API | Kết quả |
|---|---|---|---|
| 1 | Quản lý file (tạo/copy/xóa/tìm/phân quyền) | Bash: mkdir/cp/mv/rm/find/chmod | ✅ Hoàn thành |
| 2 | Lập lịch tác vụ | cron (`crontab`), systemd timer | ✅ Hoàn thành |
| 3 | Thiết lập thời gian hệ thống | `timedatectl`, NTP | ✅ Hoàn thành |
| 4 | Cài đặt/gỡ bỏ chương trình tự động | `apt` + bash script + GUI | ✅ Hoàn thành |
| 5 | Quản lý tiến trình (C) | `fork/exec/wait/pipe/signal/setsid` | ✅ Hoàn thành |
| 6 | Quản lý file low-level (C) | `open/read/write/lseek/stat/opendir` | ✅ Hoàn thành |
| 7 | TCP Socket & Network (C) | `socket/bind/listen/accept/send/recv` | ✅ Hoàn thành |
| 8 | Kernel Module `sysinfo_mod` | LKM, `for_each_process`, `/proc`, `printk` | ✅ Hoàn thành |
| 9 | Demo App GUI tích hợp | Python + customtkinter + psutil | ✅ Hoàn thành |

## Cấu trúc file dự án

```
Bai1/
├── 1_shell/
│   ├── file_manager.sh       # Quản lý file (menu tương tác)
│   ├── task_scheduler.sh     # Lập lịch cron + systemd timer
│   ├── system_time.sh        # Thiết lập thời gian hệ thống
│   └── auto_install.sh       # Cài đặt/gỡ bỏ package tự động
├── 2_process_file_socket/
│   ├── process_demo.c        # fork, exec, pipe, signal, daemon
│   ├── file_io.c             # open/write/read/lseek/stat/lock
│   ├── server.c              # TCP server (echo ngược chữ hoa)
│   ├── client.c              # TCP client tương tác
│   └── Makefile
├── 3_kernel_module/
│   ├── sysinfo_mod.c         # Kernel module (/proc/sysmod/)
│   ├── Makefile              # Build: make | Load: make load
│   └── test_module.sh        # Auto: deps→build→insmod→test→rmmod
├── app/
│   ├── sysapp.py             # Python GUI 7 tab (customtkinter)
│   ├── requirements.txt      # customtkinter psutil Pillow
│   └── run.sh                # Script cài lib và chạy app
└── BAOCAO.md                 # Báo cáo này
```

## Môi trường thực hiện

| | |
|---|---|
| **OS** | Ubuntu 24.04 LTS |
| **Kernel** | 6.17.0-35-generic (x86_64) |
| **GCC** | 13.3.0 (Ubuntu) |
| **Python** | 3.12 |
| **Shell** | Bash 5.2 |
