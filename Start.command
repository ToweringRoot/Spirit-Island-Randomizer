#!/bin/sh
# ---------------------------------------------------------------------------
#  Spirit Island Randomizer - starter for macOS and Linux.
#  The Windows counterpart is Start.bat; both do the same thing.
#  On macOS: double click. If macOS refuses the first time, right click ->
#  Open, or run  chmod +x Start.command  once in Terminal.
# ---------------------------------------------------------------------------
cd "$(dirname "$0")" || exit 1

die() {
    printf '\n  %s\n\n' "$1"
    printf '  Press Return to close ... '
    read -r _dummy
    exit 1
}

# --- a built bundle wins, if there is one ----------------------------------
for candidate in \
    "dist/SpiritIslandRandomizer.app" \
    "dist/SpiritIslandRandomizer/SpiritIslandRandomizer"
do
    if [ -d "$candidate" ]; then
        open "$candidate" && exit 0
    elif [ -x "$candidate" ]; then
        "$candidate" && exit 0
    fi
done

[ -f "app/main.py" ] || die "app/main.py not found. This file belongs in the app's main folder, next to app/ and data/. Current folder: $(pwd)"

# --- find Python 3 ---------------------------------------------------------
PY=""
for try in python3 python; do
    if command -v "$try" >/dev/null 2>&1; then
        if "$try" -c 'import sys; sys.exit(0 if sys.version_info[0] == 3 else 1)' 2>/dev/null; then
            PY="$try"
            break
        fi
    fi
done
[ -n "$PY" ] || die "Python 3 was not found. Download: https://www.python.org/downloads/  (macOS: or 'brew install python')"

# --- run -------------------------------------------------------------------
# No separate PySide6 probe: it would load all of Qt in its own process and
# double the start. If Qt is missing, main.py says so with exit code 3.
"$PY" "app/main.py"
rc=$?

if [ "$rc" -eq 3 ]; then
    printf '\n  The UI library PySide6 is missing. Install it now? [y/N] '
    read -r answer
    case "$answer" in
        y|Y) : ;;
        *) exit 1 ;;
    esac
    printf '\n  Installing PySide6, this takes a minute or two ...\n\n'
    "$PY" -m pip install PySide6 || "$PY" -m pip install --user PySide6 \
        || die "Installation failed. See the message above."
    "$PY" "app/main.py"
    rc=$?
fi

[ "$rc" -eq 0 ] || die "The app exited with an error. See the message above."
exit 0
