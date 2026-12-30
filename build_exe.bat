@echo off
REM Builds dist\Soundboard.exe on Windows. Run from this folder.
python -m pip install -r requirements.txt pyinstaller || goto :error
python -m PyInstaller --onefile --windowed --noconfirm --clean --name Soundboard soundboard.py || goto :error
echo.
echo Built: %CD%\dist\Soundboard.exe
exit /b 0
:error
echo Build failed.
exit /b 1
