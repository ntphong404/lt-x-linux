#!/bin/bash
# system_time.sh — Quản lý thời gian hệ thống
# Usage: bash system_time.sh <command> [args...]

CMD="$1"; shift

ok()   { echo "[OK] $*"; }
fail() { echo "[FAIL] $*"; exit 1; }

case "$CMD" in

    view)
        echo "$ timedatectl status"
        timedatectl status
        echo ""
        echo "$ date '+%s  |  %Y-%m-%d %H:%M:%S %Z'"
        echo "Unix timestamp : $(date +%s)"
        echo "Dinh dang day du: $(date '+%Y-%m-%d %H:%M:%S %Z')"
        ;;

    set-timezone)
        TZ="${1:-Asia/Ho_Chi_Minh}"
        echo "$ sudo timedatectl set-timezone $TZ"
        sudo timedatectl set-timezone "$TZ"
        ok "Timezone da dat:"
        timedatectl | grep "Time zone"
        ;;

    enable-ntp)
        echo "$ sudo timedatectl set-ntp true"
        sudo timedatectl set-ntp true
        ok "NTP da bat:"
        timedatectl | grep -E "NTP|synchronized"
        ;;

    set-time)
        TIME="$*"
        [ -z "$TIME" ] && fail "Thieu tham so: set-time <YYYY-MM-DD HH:MM:SS>"
        echo "$ sudo timedatectl set-ntp false"
        sudo timedatectl set-ntp false
        echo "$ sudo timedatectl set-time '$TIME'"
        sudo timedatectl set-time "$TIME"
        ok "Da dat thoi gian: $TIME"
        echo "(Lu y: NTP da bi tat. Bat lai bang enable-ntp)"
        timedatectl | grep "Local time"
        ;;

    list-timezones)
        echo "$ timedatectl list-timezones | grep Asia/"
        echo "--- Timezone khu vuc Asia ---"
        timedatectl list-timezones | grep "Asia/" | head -30
        echo "..."
        ;;

    sync-now)
        echo "$ sudo systemctl restart systemd-timesyncd"
        sudo systemctl restart systemd-timesyncd
        sleep 1
        echo "$ timedatectl show --property=NTPSynchronized,NTP"
        timedatectl show --property=NTPSynchronized,NTP
        echo ""
        ok "Thoi gian sau dong bo: $(date)"
        ;;

    ntp-status)
        echo "$ timedatectl show --property=NTPSynchronized,NTP,TimeUSec"
        timedatectl show --property=NTPSynchronized,NTP,TimeUSec
        echo ""
        echo "$ timedatectl timesync-status"
        timedatectl timesync-status 2>/dev/null || \
            systemctl status systemd-timesyncd --no-pager -l
        ;;

    *)
        echo "Lenh khong xac dinh: '$CMD'"
        echo "Dung: view | set-timezone [tz] | enable-ntp | set-time <YYYY-MM-DD HH:MM:SS> | list-timezones | sync-now | ntp-status"
        exit 1
        ;;
esac
