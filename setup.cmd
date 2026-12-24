@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PYTHONHOME="
set "PYTHONPATH="
set "PY=bpyenv\Scripts\python.exe"
set "REQ=requirements.txt"
set "CHECKS=studio build images"
if not "%~2"=="" goto usage
if "%~1"=="" goto prepare
if /i not "%~1"=="--2d" goto usage
set "REQ=requirements-2d.txt"
set "CHECKS=studio images"

:prepare
if exist "bpyenv" goto check
py -3.13 -c "import sys; sys.exit(sys.maxsize < 2**32)" >nul 2>&1
if errorlevel 1 goto fallback
py -3.13 -m venv bpyenv
if errorlevel 1 goto failed
goto check

:fallback
python -c "import sys; sys.exit(sys.version_info[:2] != (3, 13) or sys.maxsize < 2**32)" >nul 2>&1
if errorlevel 1 goto python_missing
python -m venv bpyenv
if errorlevel 1 goto failed

:check
if not exist "bpyenv\pyvenv.cfg" goto invalid
if not exist "%PY%" goto invalid
"%PY%" -c "import sys; sys.exit(sys.prefix == sys.base_prefix)"
if errorlevel 1 goto invalid
"%PY%" -c "import sys; sys.exit(sys.version_info[:2] != (3, 13) or sys.maxsize < 2**32)"
if errorlevel 1 goto python_missing
"%PY%" -I -m pip --version >nul 2>&1
if not errorlevel 1 goto install
echo Restoring pip in the project virtual environment...
"%PY%" -I -m ensurepip --upgrade
if errorlevel 1 goto pip_missing

:install
"%PY%" -I -m pip --require-virtualenv install --disable-pip-version-check -r "%REQ%"
if errorlevel 1 goto failed
"%PY%" -I -m pip check
if errorlevel 1 goto conflict
"%PY%" shipkit.py doctor --only %CHECKS%
if errorlevel 1 goto failed
echo Ready. Run studio.cmd to open Shipkit Studio.
echo Run bpyenv\Scripts\python.exe shipkit.py doctor to check Godot and slice tools.
popd
exit /b 0

:usage
echo Usage: setup.cmd [--2d]
goto failed
:invalid
echo The existing bpyenv is not a working virtual environment. Check it or move it aside before retrying.
goto failed
:pip_missing
echo Could not restore pip. Check your Python 3.13 installation and ensurepip, then rerun setup.cmd.
goto failed
:conflict
echo Dependency conflicts found in bpyenv. Keep the current folder and install in a fresh Shipkit folder.
goto failed
:python_missing
echo Setup needs 64-bit Python 3.13 with Tcl/Tk. Install it and check the Python version in bpyenv.
:failed
echo Setup stopped. See docs\guide\README.md for manual installation.
popd
pause
exit /b 1
