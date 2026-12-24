@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PYTHONHOME="
set "PYTHONPATH="
if not exist "bpyenv\pyvenv.cfg" goto missing
if not exist "bpyenv\Scripts\python.exe" goto missing
"bpyenv\Scripts\python.exe" -I -c "import sys; sys.exit(sys.prefix == sys.base_prefix or sys.version_info[:2] != (3,13) or sys.maxsize < 2**32)"
if errorlevel 1 goto invalid
"bpyenv\Scripts\python.exe" shipkit.py studio
if errorlevel 1 goto failed
popd
exit /b 0

:missing
echo Run setup.cmd first. For existing GLBs and planets only, use setup.cmd --2d.
goto finish
:invalid
echo This bpyenv needs 64-bit Python 3.13. Keep the original folder and run setup.cmd in a fresh copy.
goto finish
:failed
echo Run bpyenv\Scripts\python.exe shipkit.py doctor to check your installation.
:finish
popd
pause
exit /b 1
