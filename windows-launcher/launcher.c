/* Soundboard.exe launcher: sets Tcl/Tk library paths next to this exe,
   then starts the bundled pythonw.exe on soundboard.py without a console. */
#include <windows.h>
#include <stdio.h>
#include <string.h>

int WINAPI WinMain(HINSTANCE inst, HINSTANCE prev, LPSTR cmd, int show)
{
    char dir[MAX_PATH], tcl[MAX_PATH], tk[MAX_PATH], py[MAX_PATH], script[MAX_PATH], line[MAX_PATH * 3];
    char *slash;
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;

    (void)inst; (void)prev; (void)cmd; (void)show;
    if (!GetModuleFileNameA(NULL, dir, MAX_PATH)) return 1;
    slash = strrchr(dir, '\\');
    if (slash) *slash = '\0';

    snprintf(tcl, MAX_PATH, "%s\\tcl\\tcl8.6", dir);
    snprintf(tk, MAX_PATH, "%s\\tcl\\tk8.6", dir);
    snprintf(py, MAX_PATH, "%s\\pythonw.exe", dir);
    snprintf(script, MAX_PATH, "%s\\soundboard.py", dir);
    SetEnvironmentVariableA("TCL_LIBRARY", tcl);
    SetEnvironmentVariableA("TK_LIBRARY", tk);
    snprintf(line, sizeof(line), "\"%s\" \"%s\"", py, script);

    memset(&si, 0, sizeof(si));
    si.cb = sizeof(si);
    memset(&pi, 0, sizeof(pi));
    if (!CreateProcessA(py, line, NULL, NULL, FALSE, 0, NULL, dir, &si, &pi)) {
        MessageBoxA(NULL, "Could not start Python. Keep all files in this folder.", "Soundboard", MB_ICONERROR);
        return 1;
    }
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return 0;
}
