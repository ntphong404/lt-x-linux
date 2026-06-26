#!/bin/bash
# file_manager.sh — Quản lý file bằng shell script
# Usage: bash file_manager.sh <command> [args...]
# Được gọi từ Python GUI (file_view.py) với tham số đầu vào
#
# Commands:
#   setup                  — tạo cấu trúc thư mục demo ~/shell_demo
#   create  <file>         — touch <file>
#   mkdir   <dir>          — mkdir -p <dir>
#   delete  <path>         — rm -f hoặc rm -rf
#   rename  <old> <new>    — mv <old> <new>
#   copy    <src> <dest>   — cp -v hoặc cp -rv
#   move    <src> <dest>   — mv -v
#   info    <path>         — stat + wc
#   list    [path]         — ls -lh
#   find    <pattern>      — find . -name
#   chmod   <mode> <path>  — chmod
#   write   <file> <text>  — echo > file
#   read    <file>         — cat

CMD="$1"; shift

ok()   { echo "[OK] $*"; }
fail() { echo "[FAIL] $*"; exit 1; }

case "$CMD" in

    setup)
        echo "$ mkdir -p /tmp/file_shell/{docs,scripts,backup}"
        mkdir -p /tmp/file_shell/{docs,scripts,backup}
        echo "$ echo 'Hello World' > /tmp/file_shell/docs/readme.txt"
        echo "Hello World" > /tmp/file_shell/docs/readme.txt
        echo "$ printf '#!/bin/bash\\n...' > /tmp/file_shell/scripts/hello.sh"
        printf '#!/bin/bash\necho "Hello from shell script!"\n' > /tmp/file_shell/scripts/hello.sh
        chmod +x /tmp/file_shell/scripts/hello.sh
        ok "Da tao cau truc /tmp/file_shell/"
        ls -lhR /tmp/file_shell/
        ;;

    create)
        FILE="$1"
        echo "$ touch \"$FILE\""
        touch "$FILE" && ok "Da tao file: $FILE" || fail "Khong tao duoc $FILE"
        ;;

    mkdir)
        DIR="$1"
        echo "$ mkdir -p \"$DIR\""
        mkdir -p "$DIR" && ok "Da tao thu muc: $DIR" || fail "Khong tao duoc $DIR"
        ;;

    delete)
        TARGET="$1"
        if [ -d "$TARGET" ]; then
            echo "$ rm -rf \"$TARGET\""
            rm -rf "$TARGET" && ok "Da xoa thu muc: $TARGET" || fail
        else
            echo "$ rm -f \"$TARGET\""
            rm -f "$TARGET" && ok "Da xoa file: $TARGET" || fail
        fi
        ;;

    rename)
        OLD="$1"; NEW="$2"
        echo "$ mv \"$OLD\" \"$NEW\""
        mv "$OLD" "$NEW" && ok "Doi ten: $OLD  ->  $NEW" || fail "mv that bai"
        ;;

    copy)
        SRC="$1"; DEST="$2"
        if [ -d "$SRC" ]; then
            echo "$ cp -rv \"$SRC\" \"$DEST\""
            cp -rv "$SRC" "$DEST" && ok "Da copy thu muc: $SRC -> $DEST" || fail
        else
            echo "$ cp -v \"$SRC\" \"$DEST\""
            cp -v "$SRC" "$DEST" && ok "Da copy: $SRC -> $DEST" || fail
        fi
        ;;

    move)
        SRC="$1"; DEST="$2"
        echo "$ mv -v \"$SRC\" \"$DEST\""
        mv -v "$SRC" "$DEST" && ok "Da chuyen: $SRC -> $DEST" || fail
        ;;

    info)
        F="$1"
        echo "$ stat \"$F\""
        if [ ! -e "$F" ]; then fail "Khong tim thay: $F"; fi
        stat "$F"
        if [ -f "$F" ]; then
            echo ""
            echo "So dong  : $(wc -l < "$F")"
            echo "Kich thuoc: $(wc -c < "$F") bytes"
        fi
        ;;

    list)
        DIR="${1:-.}"
        echo "$ ls -lh \"$DIR\""
        ls -lh "$DIR"
        ;;

    find)
        PATTERN="$1"; DIR="${2:-.}"
        echo "$ find \"$DIR\" -name \"$PATTERN\""
        find "$DIR" -name "$PATTERN" 2>/dev/null
        ;;

    chmod)
        MODE="$1"; TARGET="$2"
        echo "$ chmod $MODE \"$TARGET\""
        chmod "$MODE" "$TARGET" || fail "chmod that bai"
        # Hiển thị quyền sau khi đổi
        PERM=$(stat -c "%A %a" "$TARGET")
        ok "Quyen $TARGET -> $MODE  ($PERM)"
        echo ""
        echo "Giai thich:"
        case "$MODE" in
            +x|a+x) echo "  +x  : them quyen thuc thi cho tat ca" ;;
            u+x)    echo "  u+x : them quyen thuc thi cho owner" ;;
            -x|a-x) echo "  -x  : bo quyen thuc thi" ;;
            755)    echo "  755 : rwxr-xr-x  (script/thu muc — owner full, group+others doc+chay)" ;;
            644)    echo "  644 : rw-r--r--  (file thuong — owner doc+ghi, others chi doc)" ;;
            600)    echo "  600 : rw-------  (file nhay cam — chi owner doc+ghi)" ;;
            777)    echo "  777 : rwxrwxrwx  (moi nguoi full quyen)" ;;
            *)      echo "  $MODE = $(echo $MODE | awk 'BEGIN{s="rwx"} {for(i=1;i<=length($0);i++){c=substr($0,i,1)+0; printf "%s%s%s ",substr(s,1,1)==(c>=4?"r":"-")?substr(s,1,1):"-", (c%4>=2?"w":"-"), (c%2==1?"x":"-")}}')" ;;
        esac
        ;;

    write)
        FILE="$1"; shift; CONTENT="$*"
        echo "$ echo '<noi dung>' > \"$FILE\""
        printf '%s' "$CONTENT" > "$FILE" && ok "Da ghi $(wc -c < "$FILE") bytes vao: $FILE" || fail
        ;;

    read)
        FILE="$1"
        echo "$ cat \"$FILE\""
        cat "$FILE"
        ;;

    *)
        echo "Lenh khong xac dinh: '$CMD'"
        echo "Dung: setup | create | mkdir | delete | rename | copy | move | info | list | find | chmod | write | read"
        exit 1
        ;;
esac
