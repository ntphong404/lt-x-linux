#!/bin/bash
# task_scheduler.sh — Quản lý lịch tác vụ bằng crontab + systemd timer
# Usage: bash task_scheduler.sh <command> [args...]
# Được gọi từ Python GUI (scheduler_view.py) với tham số đầu vào
#
# Commands:
#   view              — hiển thị crontab hiện tại
#   add-backup        — thêm cron job backup log lúc 2h sáng
#   add-disk          — thêm cron job check disk mỗi 5 phút
#   remove <pattern>  — xóa cron job theo pattern
#   clear             — xóa tất cả cron jobs
#   run-now           — chạy thử task check disk ngay
#   timers            — xem systemd timers đang chạy
#   explain           — giải thích cú pháp cron

CMD="$1"; shift

ok()   { echo "[OK] $*"; }
fail() { echo "[FAIL] $*"; exit 1; }

case "$CMD" in

    view)
        echo "$ crontab -l"
        echo ""
        CRON=$(crontab -l 2>/dev/null)
        if [ -z "$CRON" ]; then
            echo "(Chua co cron job nao)"
        else
            echo "$CRON"
        fi
        ;;

    add-backup)
        SCRIPT_FILE="/tmp/backup_log.sh"
        LOGFILE="$HOME/scheduler_demo.log"

        echo "$ cat > $SCRIPT_FILE << 'EOF'"
        cat > "$SCRIPT_FILE" << 'SCRIPT'
#!/bin/bash
BACKUP_DIR="$HOME/log_backups"
mkdir -p "$BACKUP_DIR"
cp "$HOME/scheduler_demo.log" "$BACKUP_DIR/backup_$(date +%Y%m%d_%H%M%S).log" 2>/dev/null
echo "[$(date '+%Y-%m-%d %H:%M:%S')] Backup completed" >> "$HOME/scheduler_demo.log"
SCRIPT
        chmod +x "$SCRIPT_FILE"
        echo "$ chmod +x $SCRIPT_FILE"

        # Thêm vào crontab, tránh trùng lặp
        echo "$ crontab -l | grep -v backup_log | { cat; echo '0 2 * * * $SCRIPT_FILE'; } | crontab -"
        (crontab -l 2>/dev/null | grep -v "backup_log.sh"; \
         echo "0 2 * * * $SCRIPT_FILE >> $LOGFILE 2>&1") | crontab -

        ok "Da them cron job:"
        echo "  Schedule : 0 2 * * *  (moi ngay luc 2:00 sang)"
        echo "  Script   : $SCRIPT_FILE"
        echo "  Log      : $LOGFILE"
        echo ""
        echo "Crontab hien tai:"
        echo "$ crontab -l"
        crontab -l 2>/dev/null
        ;;

    add-disk)
        SCRIPT_FILE="/tmp/check_disk.sh"
        LOGFILE="$HOME/scheduler_demo.log"

        echo "$ cat > $SCRIPT_FILE << 'EOF'"
        cat > "$SCRIPT_FILE" << 'SCRIPT'
#!/bin/bash
THRESHOLD=80
USAGE=$(df / | awk 'NR==2 {print $5}' | tr -d '%')
echo "[$(date '+%Y-%m-%d %H:%M:%S')] Disk usage: ${USAGE}%" >> "$HOME/scheduler_demo.log"
if [ "$USAGE" -gt "$THRESHOLD" ]; then
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] CANH BAO: Disk day ${USAGE}%" >> "$HOME/scheduler_demo.log"
fi
SCRIPT
        chmod +x "$SCRIPT_FILE"
        echo "$ chmod +x $SCRIPT_FILE"

        echo "$ crontab -l | grep -v check_disk | { cat; echo '*/5 * * * * $SCRIPT_FILE'; } | crontab -"
        (crontab -l 2>/dev/null | grep -v "check_disk.sh"; \
         echo "*/5 * * * * $SCRIPT_FILE") | crontab -

        ok "Da them cron job:"
        echo "  Schedule : */5 * * * *  (moi 5 phut)"
        echo "  Script   : $SCRIPT_FILE"
        echo "  Log      : $LOGFILE"
        echo ""
        echo "Crontab hien tai:"
        echo "$ crontab -l"
        crontab -l 2>/dev/null
        ;;

    remove)
        PATTERN="${1:-NOTHING_TO_REMOVE}"
        echo "$ crontab -l | grep -v '$PATTERN' | crontab -"
        crontab -l 2>/dev/null | grep -v "$PATTERN" | crontab -
        ok "Da xoa job khop pattern: $PATTERN"
        echo ""
        echo "Crontab con lai:"
        crontab -l 2>/dev/null || echo "(trong)"
        ;;

    clear)
        echo "$ crontab -r"
        crontab -r 2>/dev/null
        ok "Da xoa tat ca cron jobs"
        ;;

    run-now)
        LOGFILE="$HOME/scheduler_demo.log"
        THRESHOLD=80
        USAGE=$(df / | awk 'NR==2 {print $5}' | tr -d '%')

        echo "$ df / | awk 'NR==2 {print \$5}'"
        echo "Ket qua: ${USAGE}%"
        echo ""

        LOG_LINE="[$(date '+%Y-%m-%d %H:%M:%S')] Disk usage: ${USAGE}%"
        echo "$ echo '$LOG_LINE' >> $LOGFILE"
        echo "$LOG_LINE" >> "$LOGFILE"

        if [ "$USAGE" -gt "$THRESHOLD" ]; then
            WARN="[$(date '+%Y-%m-%d %H:%M:%S')] CANH BAO: Disk day ${USAGE}%"
            echo "$WARN" >> "$LOGFILE"
            echo "$WARN"
        else
            ok "Disk OK — su dung ${USAGE}% (nguong: ${THRESHOLD}%)"
        fi
        echo ""
        echo "$ tail -5 $LOGFILE"
        tail -5 "$LOGFILE" 2>/dev/null || echo "(log chua co)"
        ;;

    timers)
        echo "$ systemctl list-timers --no-pager"
        echo ""
        systemctl list-timers --no-pager 2>/dev/null || echo "(Khong co quyen xem systemd timers)"
        ;;

    explain)
        echo "Cu phap cron:"
        echo ""
        echo "  *    *    *    *    *    <lenh>"
        echo "  |    |    |    |    |"
        echo "  |    |    |    |    +-- Thu trong tuan (0=CN, 1=T2 ... 6=T7)"
        echo "  |    |    |    +------- Thang (1-12)"
        echo "  |    |    +------------ Ngay trong thang (1-31)"
        echo "  |    +----------------- Gio (0-23)"
        echo "  +---------------------- Phut (0-59)"
        echo ""
        echo "Vi du:"
        echo "  */5 * * * *    — moi 5 phut"
        echo "  0 2 * * *      — 2:00 sang moi ngay"
        echo "  0 9 * * 1      — 9h sang moi Thu Hai"
        echo "  0 0 1 * *      — nua dem ngay dau thang"
        ;;

    add-custom)
        SCHEDULE="$1"; shift; COMMAND="$*"
        if [ -z "$SCHEDULE" ] || [ -z "$COMMAND" ]; then
            fail "Thieu tham so: add-custom <schedule> <command>"
        fi
        ENTRY="$SCHEDULE $COMMAND"
        echo "$ crontab -l | { cat; echo '$ENTRY'; } | crontab -"
        (crontab -l 2>/dev/null; echo "$ENTRY") | crontab -
        ok "Da them cron job:"
        echo "  Schedule : $SCHEDULE"
        echo "  Command  : $COMMAND"
        echo ""
        echo "Crontab hien tai:"
        echo "$ crontab -l"
        crontab -l 2>/dev/null
        ;;

    *)
        echo "Lenh khong xac dinh: '$CMD'"
        echo "Dung: view | add-disk | add-custom | remove | clear | run-now | timers | explain"
        exit 1
        ;;
esac
