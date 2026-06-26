#!/bin/bash
# Setup Bai2: Buildroot + QEMU
# Tham khao: https://blog.conan.io/2019/08/27/Creating-small-Linux-images-with-Buildroot.html
# Thay the: raspberrypi3_defconfig -> qemu_arm_virt_defconfig (vi khong co RPi)
set -e

echo "============================================"
echo "  BAI 2: Creating small Linux images"
echo "  with Buildroot (chay tren QEMU)"
echo "============================================"
echo ""

# ── Buoc 1: Cai dependencies ──────────────────
echo "[1/4] Cai build dependencies..."
sudo apt install -y \
  build-essential libncurses-dev bison flex \
  libssl-dev libelf-dev git cpio rsync bc \
  qemu-system-arm qemu-system-x86 file python3
echo "[OK] Done"

# ── Buoc 2: Clone Buildroot tu GitHub ─────────
# (Giong bai viet: git clone https://github.com/buildroot/buildroot.git)
echo ""
echo "[2/4] Clone Buildroot tu GitHub..."
cd ~/Documents/Baitaplon/Bai2

if [ ! -d buildroot ]; then
    git clone --depth=1 https://github.com/buildroot/buildroot.git
    echo "[OK] Clone xong"
else
    echo "[OK] Da co thu muc buildroot/ roi"
fi

cd buildroot

# ── Buoc 3: Chon defconfig ────────────────────
# Bai viet dung: make raspberrypi3_defconfig
# Ta dung:       make qemu_arm_virt_defconfig   (vi khong co RPi, dung QEMU)
echo ""
echo "[3/4] Cau hinh target (QEMU x86_64)..."
echo ""
echo "  Blog dung: make raspberrypi3_defconfig"
echo "  Ta dung:   make qemu_x86_64_defconfig  (QEMU x86_64, chay tren may tinh thong thuong)"
echo ""
make qemu_x86_64_defconfig
echo "[OK] Config da tao: .config"

# ── Buoc 4: Huong dan tiep theo ───────────────
echo ""
echo "============================================"
echo "  SETUP HOAN THANH!"
echo "============================================"
echo ""
echo "Cac buoc tiep theo (lam trong terminal):"
echo ""
echo "  cd ~/Documents/Baitaplon/Bai2/buildroot"
echo ""
echo "  [BUOC 4a] Tuy chinh image (make menuconfig):"
echo "  make menuconfig"
echo ""
echo "  Cac thay doi can thiet:"
echo "  - System configuration -> System hostname  : sysmod-linux"
echo "  - System configuration -> System banner    : Welcome to SYSMOD Linux"
echo "  - System configuration -> Root password    : root123"
echo "  - Toolchain -> C library                   : musl (nho hon glibc)"
echo "  - Target packages -> System tools -> htop  : [*] bat"
echo "  - Filesystem images -> exact size          : 32M"
echo "  Luu: Save -> Exit"
echo ""
echo "  [BUOC 4b] Build image (30-60 phut):"
echo "  make -j\$(nproc)"
echo ""
echo "  [BUOC 4c] Ket qua sau khi build:"
echo "  output/images/"
echo "    ├── bzImage        <- Linux kernel"
echo "    ├── rootfs.ext2    <- Root filesystem (32MB)"
echo "    └── start-qemu.sh  <- Script chay QEMU tu dong"
echo ""
echo "  [BUOC 4d] Chay QEMU:"
echo "  cd output/images && ./start-qemu.sh"
echo ""
echo "  Dang nhap:"
echo "    login   : root"
echo "    password: root123"
echo ""
echo "  Lenh demo sau khi vao:"
echo "    uname -a          <- xem kernel version"
echo "    htop              <- xem process (da cai san)"
echo "    df -h             <- filesystem chi 32MB"
echo "    ip addr           <- network (10.0.2.15)"
echo "    cat /etc/hostname <- in ra: sysmod-linux"
echo ""
echo "  Thoat htop : nhan q hoac F10 (KHONG dung Ctrl+C se thoat ca QEMU)
  Thoat QEMU : nhan Ctrl+A roi nhan X"
echo ""
