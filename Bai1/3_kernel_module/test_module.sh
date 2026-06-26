#!/bin/bash
# Script kiem tra kernel module

MODULE="sysinfo_mod"
PROC_FILE="/proc/sysmod"

check_deps() {
    echo "--- Kiem tra dependencies ---"
    if ! dpkg -l linux-headers-$(uname -r) 2>/dev/null | grep -q "^ii"; then
        echo "Chua co linux-headers, dang cai..."
        sudo apt install -y linux-headers-$(uname -r) build-essential
    else
        echo "[OK] linux-headers da co"
    fi
}

build() {
    echo ""
    echo "--- Build module ---"
    make clean 2>/dev/null
    make && echo "[OK] Build thanh cong: ${MODULE}.ko" || { echo "[FAIL] Build that bai"; exit 1; }
    ls -lh "${MODULE}.ko"
}

load() {
    echo ""
    echo "--- Nap module vao kernel ---"
    if lsmod | grep -q "^$MODULE"; then
        echo "Module dang chay, go truoc..."
        sudo rmmod "$MODULE"
    fi
    sudo insmod "${MODULE}.ko" && echo "[OK] Module da nap" || { echo "[FAIL] Nap that bai"; exit 1; }
}

test_module() {
    echo ""
    echo "--- Kiem tra module ---"
    echo "1. lsmod:"
    lsmod | grep "$MODULE"

    echo ""
    echo "2. /proc/sysmod/sysinfo:"
    cat /proc/sysmod/sysinfo
    echo ""
    echo "3. /proc/sysmod/processes (5 dong dau):"
    head -6 /proc/sysmod/processes

    echo ""
    echo "4. dmesg (sysmod entries):"
    dmesg | grep sysmod | tail -5
}

unload() {
    echo ""
    echo "--- Go bo module ---"
    sudo rmmod "$MODULE" && echo "[OK] Module da go bo" || echo "[FAIL] Go bo that bai"
    echo "Kiem tra /proc/sysmod da mat chua:"
    [ ! -d /proc/sysmod ] && echo "[OK] /proc/sysmod da xoa" || echo "[WARN] Van con ton tai"
    echo ""
    echo "dmesg sau khi go:"
    dmesg | tail -3
}

case "$1" in
    deps)  check_deps ;;
    build) build ;;
    load)  load ;;
    test)  test_module ;;
    unload) unload ;;
    all)
        check_deps
        build
        load
        test_module
        echo ""
        echo -n "Go bo module? (y/n): "
        read -r ans
        [ "$ans" = "y" ] && unload
        ;;
    *)
        echo "Su dung: $0 {deps|build|load|test|unload|all}"
        echo ""
        echo "Thu tu chay: $0 all"
        ;;
esac
