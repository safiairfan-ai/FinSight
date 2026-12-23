@echo off
setlocal
cd /d "%~dp0"
title FinSight AI Financial Intelligence
py -3.12 -c "import sys;sys.exit(0 if sys.maxsize > 2**32 else 1)" >nul 2>&1
if not errorlevel 1 (
  py -3.12 bootstrap.py %*
  goto done
)
py -3.11 -c "import sys;sys.exit(0 if sys.maxsize > 2**32 else 1)" >nul 2>&1
if not errorlevel 1 (
  py -3.11 bootstrap.py %*
  goto done
)
python -c "import sys;sys.exit(0 if sys.version_info[:2] in [(3,11),(3,12)] else 1)" >nul 2>&1
if not errorlevel 1 (
  python bootstrap.py %*
  goto done
)
echo Install 64-bit Python 3.12 or 3.11 from python.org with the Python Launcher.
echo Then reopen this file. You can keep your other Python versions.
pause
exit /b 1
:done
if errorlevel 1 (
  echo See the messages above and README.md for troubleshooting.
  pause
  exit /b 1
)
exit /b 0
