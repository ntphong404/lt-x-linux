obj-m += sysinfo_mod.o

KDIR := /lib/modules/$(shell uname -r)/build
PWD  := $(shell pwd)

all:
	make -C $(KDIR) M=$(PWD) modules

clean:
	make -C $(KDIR) M=$(PWD) clean

load:
	sudo insmod sysinfo_mod.ko

unload:
	sudo rmmod sysinfo_mod 2>/dev/null || true

reload: unload all load

test:
	@echo "=== /proc/sysmod/sysinfo ===" && cat /proc/sysmod/sysinfo
	@echo "=== /proc/sysmod/processes (10 dong dau) ===" && head -11 /proc/sysmod/processes
	@echo "=== lsmod ===" && lsmod | grep sysinfo_mod
	@echo "=== dmesg ===" && dmesg | grep sysmod | tail -5

.PHONY: all clean load unload reload test
