#!/usr/bin/env bash
# Builds dist/Soundboard/ (Soundboard.exe + bundled Windows Python 3.12, Tk and pygame)
# on Linux, without Wine. Needs: curl, 7z, zstd, unzip, zip, /usr/bin/python3.12 with pip,
# and the MinGW cross compiler (apt: p7zip-full zstd unzip zip gcc-mingw-w64-x86-64).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${WORK:-$ROOT/build/windows}"
OUT="$ROOT/dist/Soundboard"
PY_PKG="python-3.12.16-hb12b558_0_cpython.conda"
TK_PKG="tk-8.6.13-h967ab96_4.conda"
PYGAME="pygame==2.6.1"
PYTHON_HOST="${PYTHON_HOST:-/usr/bin/python3.12}"

rm -rf "$WORK" "$OUT"; mkdir -p "$WORK/py" "$WORK/tk" "$WORK/wheels" "$OUT"
cd "$WORK"

curl -fsSL -o py.conda "https://conda.anaconda.org/conda-forge/win-64/$PY_PKG"
curl -fsSL -o tk.conda "https://conda.anaconda.org/conda-forge/win-64/$TK_PKG"
unpack() { # $1 = .conda file, $2 = target dir
  (cd "$2" && unzip -q "$WORK/$1" && zstd -dq pkg-*.tar.zst -o pkg.tar && tar -xf pkg.tar)
}
unpack py.conda py; unpack tk.conda tk

"$PYTHON_HOST" -m pip download -q --platform win_amd64 --python-version 3.12 \
  --implementation cp --only-binary=:all: --no-deps "$PYGAME" -d wheels

# Python runtime (python.exe, pythonw.exe, python312.dll, Lib, DLLs incl. _tkinter)
cp -r py/Lib py/DLLs py/python.exe py/pythonw.exe py/python312.dll py/python3.dll "$OUT/"
# Tk/Tcl runtime
mkdir -p "$OUT/tcl"
cp -r tk/Library/lib/tcl8.6 "$OUT/tcl/tcl8.6"
cp -r tk/Library/lib/tk8.6 "$OUT/tcl/tk8.6"
cp tk/Library/bin/tcl86t.dll tk/Library/bin/tk86t.dll tk/Library/bin/zlib1.dll "$OUT/"
# pygame (Windows wheel is a zip)
7z x -y -o"$OUT/Lib/site-packages" wheels/pygame-*win_amd64.whl >/dev/null
# vcruntime comes from the NuGet python package, which ships the MSVC runtime DLLs.
curl -fsSL -o nuget.zip https://www.nuget.org/api/v2/package/python/3.12.7
7z x -y -o"$WORK/nuget" nuget.zip >/dev/null
cp "$WORK"/nuget/tools/vcruntime140*.dll "$OUT/"

cp "$ROOT/soundboard.py" "$OUT/"
x86_64-w64-mingw32-gcc -O2 -mwindows -o "$OUT/Soundboard.exe" \
  "$ROOT/windows-launcher/launcher.c" -lkernel32 -luser32

find "$OUT" -name '__pycache__' -prune -exec rm -rf {} +
rm -rf "$OUT/Lib/test"
echo "Built $OUT"
