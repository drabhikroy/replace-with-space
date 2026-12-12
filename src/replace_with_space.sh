#!/bin/bash
#
# Replace with Space. The Finder Quick Action runs this script with the
# selected files and folders as arguments.
#
# Underscores, plus signs, and %20 become spaces. A hyphen, dot, or percent
# sign becomes a space when it joins two words. Extensions, dates, version
# numbers, percentages, and separators that already have spaces around them
# are kept. Only the selected items are renamed, never the contents of a
# selected folder.
#
# It runs under /bin/bash 3.2, the version macOS ships, so it avoids anything
# newer such as associative arrays and ${var,,}.

# The Quick Action starts this script with an empty environment. The fixed
# PATH and absolute tool paths below mean nothing set elsewhere in the login
# session can swap in another program.
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
# Byte by byte. Only plain ASCII symbols are ever replaced, so accented and
# non-Latin names pass through untouched.
export LC_ALL=C

LOG_DIR="$HOME/Library/Logs/Replace with Space"
LOG="$LOG_DIR/renames.log"
LOG_LIMIT=1048576
TITLE="Replace with Space"
renamed=0
unchanged=0
failed=0

# Prints the cleaned form of a name, without its extension.
clean() {
    local s="$1" out="" c prev next run i j n
    # The %20 pattern is held in a variable so no version of Bash can read
    # its percent sign as an anchor.
    local encoded='%20'
    s="${s//$encoded/ }"
    s="${s//_/ }"
    s="${s//+/ }"
    n=${#s}
    i=0
    while (( i < n )); do
        c="${s:i:1}"
        if [[ "$c" == "-" || "$c" == "." ]]; then
            # Take the whole run of hyphens and dots together, so "a--b"
            # becomes one space and a leading "--" stays as written.
            j=$i
            while (( j < n )) && [[ "${s:j:1}" == "-" || "${s:j:1}" == "." ]]; do
                j=$(( j + 1 ))
            done
            run="${s:i:j-i}"
            prev=""
            next=""
            (( i > 0 )) && prev="${s:i-1:1}"
            (( j < n )) && next="${s:j:1}"
            # A run joining two words becomes a space. Digits on both sides
            # of a single symbol mean a date or a version number, and a space
            # on either side means it is already a separator such as
            # "Artist - Song". Both are kept as written.
            if [[ -n "$prev" && -n "$next" && "$prev" != " " && "$next" != " " ]] \
                && ! [[ ${#run} -eq 1 && "$prev" == [0-9] && "$next" == [0-9] ]]; then
                run=" "
            fi
            c="$run"
            i=$j
        elif [[ "$c" == "%" ]]; then
            # A percent sign joining two words, as in "you%can", stands in
            # for a space. After a number it means percent, as in "50% off",
            # and is kept.
            prev=""
            next=""
            (( i > 0 )) && prev="${s:i-1:1}"
            (( i + 1 < n )) && next="${s:i+1:1}"
            if [[ -n "$prev" && -n "$next" && "$prev" != " " && "$next" != " " && "$prev" != [0-9] ]]; then
                c=" "
            fi
            i=$(( i + 1 ))
        else
            i=$(( i + 1 ))
        fi
        # Spaces are collapsed as the name is built. A space never follows
        # another space and never starts the name.
        if [[ "$c" == " " ]]; then
            [[ -z "$out" || "${out:${#out}-1:1}" == " " ]] && continue
        fi
        out="$out$c"
    done
    out="${out% }"
    printf '%s' "$out"
}

# Sets STEM and EXT for one name. A folder has no extension unless it is a
# bundle that Finder shows as a single file, such as an app or a Pages file.
split_name() {
    local name="$1" path="$2" lower dbl
    STEM="$name"
    EXT=""
    lower="$(printf '%s' "$name" | /usr/bin/tr '[:upper:]' '[:lower:]')"
    for dbl in .tar.gz .tar.bz2 .tar.xz .tar.zst; do
        if [[ "$lower" == *"$dbl" && ${#name} -gt ${#dbl} ]]; then
            STEM="${name:0:${#name}-${#dbl}}"
            EXT="${name:${#name}-${#dbl}}"
            return
        fi
    done
    if [[ -d "$path" ]]; then
        case "$lower" in
            *.app|*.bundle|*.framework|*.plugin|*.pkg|*.mpkg|*.rtfd|*.workflow|*.photoslibrary|*.fcpbundle|*.logicx|*.band|*.key|*.pages|*.numbers|*.xcodeproj|*.xcworkspace|*.playground|*.musiclibrary|*.tvlibrary) ;;
            *) return ;;
        esac
    fi
    # Kept in a variable because Bash 3.2 and later versions treat a
    # backslash written straight into [[ =~ ]] differently.
    local pattern='^(.+)(\.[A-Za-z0-9]{1,10})$'
    if [[ "$name" =~ $pattern ]]; then
        STEM="${BASH_REMATCH[1]}"
        EXT="${BASH_REMATCH[2]}"
    fi
}

# Finder cannot undo a rename made by a script, so each one is written down
# with the old and new path. Past one megabyte only the newer half is kept.
log_rename() {
    /bin/mkdir -p "$LOG_DIR" 2>/dev/null || return
    printf '%s\t%s\t%s\n' "$(/bin/date '+%Y-%m-%d %H:%M:%S')" "$1" "$2" >> "$LOG"
    local size
    size="$(/usr/bin/wc -c < "$LOG" 2>/dev/null || echo 0)"
    size="${size//[!0-9]/}"
    if (( size > LOG_LIMIT )); then
        /usr/bin/tail -c $(( LOG_LIMIT / 2 )) "$LOG" | /usr/bin/sed 1d > "$LOG.tmp" && /bin/mv -f "$LOG.tmp" "$LOG"
    fi
}

for item in "$@"; do
    # Finder always passes absolute paths. Anything else is not from Finder.
    [[ "$item" == /* ]] || { failed=$((failed + 1)); continue; }
    item="${item%/}"
    [[ -e "$item" || -L "$item" ]] || continue
    dir="${item%/*}"
    [[ -n "$dir" ]] || dir="/"
    name="${item##*/}"
    # Hidden items are left alone. So are names holding a line break, which
    # would split one entry of the log into two.
    if [[ "$name" == .* || "$name" == *$'\n'* ]]; then
        unchanged=$((unchanged + 1))
        continue
    fi
    split_name "$name" "$item"
    newstem="$(clean "$STEM")"
    if [[ -z "$newstem" || "$newstem$EXT" == "$name" ]]; then
        unchanged=$((unchanged + 1))
        continue
    fi
    target="$dir/$newstem$EXT"
    # A name already in use gets " 2", " 3", and so on. A link at the name
    # counts as in use even when it points nowhere.
    count=2
    while [[ -e "$target" || -L "$target" ]]; do
        target="$dir/$newstem $count$EXT"
        count=$((count + 1))
    done
    # mv -n refuses to replace anything, even a file that appears at the new
    # name after the check above, and it reports no error when it refuses. So
    # success is judged by the result: the new name exists and the old is gone.
    /bin/mv -n "$item" "$target" 2>/dev/null
    if [[ -e "$target" || -L "$target" ]] && ! [[ -e "$item" || -L "$item" ]]; then
        renamed=$((renamed + 1))
        log_rename "$item" "$target"
    else
        failed=$((failed + 1))
    fi
done

if (( renamed == 1 )); then
    message="Renamed 1 item"
else
    message="Renamed $renamed items"
fi
(( unchanged > 0 )) && message="$message. $unchanged left alone"
(( failed > 0 )) && message="$message. $failed could not be renamed"

# The message reaches AppleScript as an argument, never as part of the
# script. It is sent in the background so a slow notification can never hold
# up Finder, and the tests turn it off so they do not fill the screen.
if [[ "${REPLACE_WITH_SPACE_QUIET:-}" != "1" ]]; then
    /usr/bin/osascript -e 'on run argv' -e 'display notification (item 1 of argv) with title (item 2 of argv)' -e 'end run' "$message." "$TITLE" </dev/null >/dev/null 2>&1 &
fi
exit 0
