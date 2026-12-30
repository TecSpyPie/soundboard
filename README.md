# Soundboard

A small Windows app for playing sound effects. Click a pad, or press keys `1`–`0`,
to play a sound. Sounds can overlap, so you can layer several effects at once.

## Features

- Add any number of WAV, MP3 or OGG files as pads (`+ Add sounds`).
- Keys `1`–`9` and `0` trigger the first ten pads.
- Overlapping playback (up to 32 sounds at once).
- `Stop all` silences everything that is playing.
- Volume slider for the output level.
- Right-click a pad to remove it.
- Pads and volume are saved automatically to `%APPDATA%\Soundboard\config.json`.

## Run from source

1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/).
   In the installer, keep **tcl/tk and IDLE** ticked (it is on by default).
2. Open a terminal in this folder and run:

   ```bash
   pip install -r requirements.txt
   python soundboard.py
   ```

## Build a standalone .exe

This makes a single `Soundboard.exe` you can run without Python installed.

- **On Windows:** double-click `build_exe.bat`. The program is written to `dist\Soundboard.exe`.
- **Without a Windows machine:** push this folder to GitHub. The workflow in
  `.github/workflows/build-exe.yml` builds the exe on a Windows runner. Download it from
  the run's **Artifacts** section under the Actions tab.

## Notes

- The app stores the **path** of each sound. If you move or rename a file, its pad
  shows "(file missing)". Right-click the pad and remove it, then add the file again.
- Supported formats are whatever pygame's audio mixer reads: WAV, MP3 and OGG.

## Build the Windows bundle without Windows (Linux)

`scripts/build_windows_bundle.sh` makes `dist/Soundboard/`: a folder with
`Soundboard.exe`, a bundled Python 3.12 runtime, Tk and pygame. Run it on Linux with
MinGW installed (`sudo apt install p7zip-full zstd unzip zip gcc-mingw-w64-x86-64`).
Keep the whole folder together when you move it. `Soundboard.exe` is a small launcher
(`windows-launcher/launcher.c`) that starts the bundled `pythonw.exe` on `soundboard.py`.
