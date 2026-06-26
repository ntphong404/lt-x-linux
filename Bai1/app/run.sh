#!/bin/bash
set -e

echo "=== SYSMOD System Monitor ==="
echo ""

# Kiem tra python3
if ! command -v python3 &>/dev/null; then
    echo "[!] Chua co Python3. Chay: sudo apt install python3"
    exit 1
fi

# Cai pip neu chua co
if ! python3 -m pip --version &>/dev/null; then
    echo "[*] Chua co pip, dang cai..."
    sudo apt install -y python3-pip
fi

# Kiem tra thu vien
if ! python3 -c "import customtkinter, psutil" &>/dev/null; then
    echo "[*] Dang cai thu vien Python..."
    # Thu cach 1: break-system-packages (Ubuntu 24.04+)
    python3 -m pip install customtkinter psutil Pillow --break-system-packages 2>/dev/null \
    || python3 -m pip install customtkinter psutil Pillow \
    || { echo "[!] Cai that bai. Chay thu: sudo apt install python3-pip"; exit 1; }
    echo "[OK] Cai xong."
fi

# Kiem tra kernel module
echo ""
if [ -d /proc/sysmod ]; then
    echo "[OK] Kernel module: DA NAP (/proc/sysmod/ ton tai)"
else
    echo "[!] Kernel module: CHUA NAP"
    echo "    Chay: sudo insmod ../3_kernel_module/sysinfo_mod.ko"
    echo "    (App van chay duoc, dung psutil thay the)"
fi

echo ""
echo "[*] Khoi dong app..."
python3 "$(dirname "$0")/sysapp.py"
