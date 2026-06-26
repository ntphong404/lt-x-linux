/*
 * server.c — TCP Chat Server (multi-client broadcast)
 * Ý 2: Lập trình socket và network trong Ubuntu
 *
 * Mỗi client kết nối sẽ chạy trên 1 thread riêng (pthread).
 * Khi 1 client gửi tin nhắn, server broadcast tới TẤT CẢ client khác.
 *
 * Compile: gcc server.c -o server -lpthread
 * Chạy:   ./server
 * Test:    Mở 2 terminal, chạy ./client ở mỗi terminal
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <pthread.h>
#include <signal.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>

#define PORT        8888
#define MAX_CLIENTS 10
#define BUFSIZE     1024

/* Danh sách client đang kết nối */
static int      client_fds[MAX_CLIENTS];
static char     client_ips[MAX_CLIENTS][INET_ADDRSTRLEN];
static int      client_count = 0;
static pthread_mutex_t mutex = PTHREAD_MUTEX_INITIALIZER;

/* Gửi message tới tất cả client trừ sender */
static void broadcast(int sender_fd, const char *msg) {
    pthread_mutex_lock(&mutex);
    for (int i = 0; i < client_count; i++) {
        if (client_fds[i] != sender_fd)
            send(client_fds[i], msg, strlen(msg), 0);
    }
    pthread_mutex_unlock(&mutex);
}

/* Xóa client khỏi danh sách khi ngắt kết nối */
static void remove_client(int fd) {
    pthread_mutex_lock(&mutex);
    for (int i = 0; i < client_count; i++) {
        if (client_fds[i] == fd) {
            client_fds[i] = client_fds[--client_count];
            memcpy(client_ips[i], client_ips[client_count], INET_ADDRSTRLEN);
            break;
        }
    }
    pthread_mutex_unlock(&mutex);
}

/* Thread xử lý từng client */
static void *handle_client(void *arg) {
    int fd = *(int *)arg;
    free(arg);

    char ip[INET_ADDRSTRLEN];
    pthread_mutex_lock(&mutex);
    for (int i = 0; i < client_count; i++)
        if (client_fds[i] == fd) { strncpy(ip, client_ips[i], sizeof(ip)); break; }
    pthread_mutex_unlock(&mutex);

    /* Thông báo tới các client khác */
    char notice[BUFSIZE];
    snprintf(notice, sizeof(notice), "[Server] %s tham gia phòng chat.\n", ip);
    broadcast(fd, notice);
    printf("%s", notice);

    char buf[BUFSIZE];
    while (1) {
        memset(buf, 0, sizeof(buf));
        ssize_t n = recv(fd, buf, sizeof(buf) - 1, 0);
        if (n <= 0) break;

        buf[strcspn(buf, "\r\n")] = 0;
        if (strcmp(buf, "quit") == 0) {
            send(fd, "[Server] Goodbye!\n", 18, 0);
            break;
        }

        printf("[%s]: %s\n", ip, buf);

        /* Gửi lại cho chính client (xác nhận) */
        char echo[BUFSIZE + 64];
        snprintf(echo, sizeof(echo), "[You]: %s\n", buf);
        send(fd, echo, strlen(echo), 0);

        /* Broadcast tới client khác */
        char bcast[BUFSIZE + 64];
        snprintf(bcast, sizeof(bcast), "[%s]: %s\n", ip, buf);
        broadcast(fd, bcast);
    }

    snprintf(notice, sizeof(notice), "[Server] %s rời phòng chat.\n", ip);
    broadcast(fd, notice);
    printf("%s", notice);

    remove_client(fd);
    close(fd);
    return NULL;
}

int main(void) {
    signal(SIGPIPE, SIG_IGN);   /* Tránh crash khi client đóng đột ngột */

    int server_fd = socket(AF_INET, SOCK_STREAM, 0);
    if (server_fd < 0) { perror("socket"); exit(1); }

    int opt = 1;
    setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt));

    struct sockaddr_in addr = {
        .sin_family      = AF_INET,
        .sin_addr.s_addr = INADDR_ANY,
        .sin_port        = htons(PORT),
    };
    if (bind(server_fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        perror("bind"); exit(1);
    }
    listen(server_fd, MAX_CLIENTS);

    printf("[Server] Chat server lang nghe port %d\n", PORT);
    printf("[Server] Ho tro toi da %d client dong thoi\n", MAX_CLIENTS);
    printf("[Server] Tin nhan tu 1 client se broadcast toi tat ca client khac\n\n");

    while (1) {
        struct sockaddr_in cli_addr;
        socklen_t cli_len = sizeof(cli_addr);

        int *fd = malloc(sizeof(int));
        *fd = accept(server_fd, (struct sockaddr *)&cli_addr, &cli_len);
        if (*fd < 0) { free(fd); continue; }

        pthread_mutex_lock(&mutex);
        if (client_count >= MAX_CLIENTS) {
            pthread_mutex_unlock(&mutex);
            const char *full = "[Server] Server day, thu lai sau.\n";
            send(*fd, full, strlen(full), 0);
            close(*fd); free(fd);
            continue;
        }
        char ip[INET_ADDRSTRLEN];
        inet_ntop(AF_INET, &cli_addr.sin_addr, ip, sizeof(ip));
        client_fds[client_count] = *fd;
        strncpy(client_ips[client_count], ip, INET_ADDRSTRLEN);
        client_count++;
        pthread_mutex_unlock(&mutex);

        printf("[Server] Client moi: %s (fd=%d, tong=%d)\n", ip, *fd, client_count);

        pthread_t tid;
        pthread_create(&tid, NULL, handle_client, fd);
        pthread_detach(tid);
    }

    close(server_fd);
    return 0;
}
