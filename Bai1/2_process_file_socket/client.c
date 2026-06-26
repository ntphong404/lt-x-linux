/*
 * client.c — TCP Chat Client
 * Ý 2: Lập trình socket và network trong Ubuntu
 *
 * Dùng 2 thread:
 *   - recv_thread: liên tục nhận message từ server (kể cả broadcast từ client khác)
 *   - main thread: đọc stdin, gửi message lên server
 *
 * Compile: gcc client.c -o client -lpthread
 * Chạy:   ./client [server_ip]   (mặc định 127.0.0.1)
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <pthread.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>

#define PORT    8888
#define BUFSIZE 1024

static int sock_fd;
static volatile int running = 1;

/* Thread nhận message từ server (bao gồm broadcast từ client khác) */
static void *recv_thread(void *arg) {
    (void)arg;
    char buf[BUFSIZE];
    while (running) {
        memset(buf, 0, sizeof(buf));
        ssize_t n = recv(sock_fd, buf, sizeof(buf) - 1, 0);
        if (n <= 0) {
            if (running) printf("\n[Client] Server dong ket noi.\n");
            running = 0;
            break;
        }
        /* In message nhận được (từ server hoặc broadcast từ client khác) */
        printf("%s", buf);
        fflush(stdout);
    }
    return NULL;
}

int main(int argc, char *argv[]) {
    const char *server_ip = (argc >= 2) ? argv[1] : "127.0.0.1";

    sock_fd = socket(AF_INET, SOCK_STREAM, 0);
    if (sock_fd < 0) { perror("socket"); exit(1); }

    struct sockaddr_in addr = {
        .sin_family = AF_INET,
        .sin_port   = htons(PORT),
    };
    if (inet_pton(AF_INET, server_ip, &addr.sin_addr) <= 0) {
        fprintf(stderr, "IP khong hop le: %s\n", server_ip); exit(1);
    }
    if (connect(sock_fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        perror("connect"); exit(1);
    }

    printf("[Client] Da ket noi toi %s:%d\n", server_ip, PORT);
    printf("[Client] Nhap tin nhan roi nhan Enter de gui\n");
    printf("[Client] Go 'quit' de thoat\n\n");

    /* Khởi động thread nhận */
    pthread_t tid;
    pthread_create(&tid, NULL, recv_thread, NULL);
    pthread_detach(tid);

    char buf[BUFSIZE];
    while (running) {
        printf("> ");
        fflush(stdout);

        if (!fgets(buf, sizeof(buf), stdin)) break;

        send(sock_fd, buf, strlen(buf), 0);

        if (strncmp(buf, "quit", 4) == 0) break;
    }

    running = 0;
    close(sock_fd);
    printf("[Client] Da ngat ket noi.\n");
    return 0;
}
