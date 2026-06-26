CC      = gcc
CFLAGS  = -Wall -Wextra -g
TARGETS = file_io server client process_mgr file_writer

all: $(TARGETS)

file_io: file_io.c
	$(CC) $(CFLAGS) -o $@ $<

server: server.c
	$(CC) $(CFLAGS) -o $@ $< -lpthread

client: client.c
	$(CC) $(CFLAGS) -o $@ $< -lpthread

process_mgr: process_mgr.c
	$(CC) $(CFLAGS) -o $@ $<

file_writer: file_writer.c
	$(CC) $(CFLAGS) -o $@ $<

clean:
	rm -f $(TARGETS)

.PHONY: all clean
