#!/bin/bash
# auto_install.sh — Quản lý phần mềm qua apt
# Usage: bash auto_install.sh <command> [args...]

CMD="$1"; shift

LOGFILE="/tmp/auto_install.log"
ok()   { echo "[OK] $*"; }
fail() { echo "[FAIL] $*"; exit 1; }
log()  { echo "[$(date '+%H:%M:%S')] $*" | tee -a "$LOGFILE"; }

case "$CMD" in

    status)
        # Kiểm tra trạng thái một hoặc nhiều package
        PKGS=("$@")
        [ ${#PKGS[@]} -eq 0 ] && fail "Thieu ten package"
        echo "$ dpkg-query -W -f='\${Package}\\t\${db:Status-Short}\\t\${Version}\\t\${binary:Summary}\\n' ${PKGS[*]}"
        echo ""
        printf "%-20s %-10s %-25s %s\n" "PACKAGE" "TRANG THAI" "PHIEN BAN" "MO TA"
        printf "%-20s %-10s %-25s %s\n" "-------" "----------" "---------" "-----"
        for pkg in "${PKGS[@]}"; do
            INFO=$(dpkg-query -W -f='${db:Status-Short}\t${Version}\t${binary:Summary}' "$pkg" 2>/dev/null)
            if [ -n "$INFO" ]; then
                STATUS=$(echo "$INFO" | cut -f1)
                VER=$(echo "$INFO" | cut -f2)
                DESC=$(echo "$INFO" | cut -f3 | cut -c1-40)
                printf "%-20s %-10s %-25s %s\n" "$pkg" "$STATUS" "$VER" "$DESC"
            else
                printf "%-20s %-10s %-25s %s\n" "$pkg" "chua cai" "-" "-"
            fi
        done
        ;;

    install)
        PKG="$1"; [ -z "$PKG" ] && fail "Thieu ten package"
        echo "$ sudo apt update"
        sudo apt update -qq 2>&1 | tail -3
        echo ""
        echo "$ sudo apt install -y $PKG"
        sudo apt install -y "$PKG" 2>&1 | tee -a "$LOGFILE"
        log "Ket qua cai dat $PKG: exit $?"
        echo ""
        echo "$ dpkg -l $PKG | grep '^ii'"
        dpkg -l "$PKG" 2>/dev/null | grep "^ii" || echo "(Kiem tra that bai)"
        ;;

    remove)
        PKG="$1"; [ -z "$PKG" ] && fail "Thieu ten package"
        echo "$ sudo apt remove --purge -y $PKG"
        sudo apt remove --purge -y "$PKG" 2>&1 | tee -a "$LOGFILE"
        echo ""
        echo "$ sudo apt autoremove -y"
        sudo apt autoremove -y 2>&1 | tail -5
        log "Da go bo: $PKG"
        ;;

    search)
        KW="$1"; [ -z "$KW" ] && fail "Thieu tu khoa"
        echo "$ apt-cache search $KW"
        echo ""
        apt-cache search "$KW" 2>/dev/null | head -25
        ;;

    info)
        PKG="$1"; [ -z "$PKG" ] && fail "Thieu ten package"
        echo "$ apt show $PKG"
        echo ""
        apt show "$PKG" 2>/dev/null || fail "Khong tim thay: $PKG"
        ;;

    update)
        echo "$ sudo apt update"
        sudo apt update 2>&1 | tee -a "$LOGFILE"
        log "apt update hoan tat"
        ;;

    upgrade)
        echo "$ sudo apt upgrade -y"
        sudo apt upgrade -y 2>&1 | tee -a "$LOGFILE"
        log "apt upgrade hoan tat"
        ;;

    log)
        echo "$ cat $LOGFILE"
        cat "$LOGFILE" 2>/dev/null || echo "(Log trong)"
        ;;

    *)
        echo "Lenh khong xac dinh: '$CMD'"
        echo "Dung: status <pkg...> | install <pkg> | remove <pkg> | search <kw> | info <pkg> | update | upgrade | log"
        exit 1
        ;;
esac
