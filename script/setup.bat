@echo off
rem GitHub Copilot
rem setup.bat - installs uv, runs uv sync, extracts py_32 into .venv\python32 and uses that python to run uv pip install

setlocal enabledelayedexpansion
pushd "%~dp0"

rem Compute repository root (parent of this script folder)
for %%I in ("%~dp0..") do set "ROOT=%%~fI"
rem Strip trailing backslash if present
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"

rem --- Configuration: update these to change which embeddable Python is downloaded ---
rem PY_VERSION examples: 3.12.2, 3.11.4
set "PY_VERSION=3.13.9"
rem PY_ARCH can be win32 or amd64 depending on which embeddable build you need
set "PY_ARCH=win32"
set "PY_ZIP=py_32.zip"
set "PY_URL=https://www.python.org/ftp/python/%PY_VERSION%/python-%PY_VERSION%-embed-%PY_ARCH%.zip"

rem package to install (default: current folder)
set "PKG=%ROOT%\."

rem 1) Ensure Python is available
where python >nul 2>&1
if errorlevel 1 (
  echo ERROR: python not found on PATH.
  exit /b 1
)

rem 2) Install or upgrade uv using the system python
echo Installing/upgrading uv with system python...
python -m pip install --upgrade pip
if errorlevel 1 exit /b 1
python -m pip install --upgrade uv
if errorlevel 1 exit /b 1

rem 3) Run uv sync to setup environment
echo Running "uv sync"...
uv sync
if errorlevel 1 (
  echo WARNING: "uv sync" failed. Continuing anyway.
)

rem 4) Extract py_32 into <root>\.venv\python32
set "TARGET_DIR=%ROOT%\.venv\python32"

rem Always download the configured embeddable Python ZIP from python.org (overwrite any existing file)
del /f /q "%ROOT%\%PY_ZIP%" 2>nul
echo Downloading %PY_URL% -> %ROOT%\%PY_ZIP% using curl ...

rem Ensure curl is available
where curl >nul 2>&1
if errorlevel 1 (
  echo "ERROR: curl not found on PATH. Please install curl or add it to PATH."
  exit /b 1
)

rem Use curl with -f (fail on HTTP errors), -L (follow redirects), -s (silent), -S (show errors), -o output
curl -fSL -o "%ROOT%\%PY_ZIP%" "%PY_URL%"
if errorlevel 1 (
  echo ERROR: curl failed to download %PY_URL%.
  exit /b 1
)

echo Extracting %ROOT%\%PY_ZIP% -> %TARGET_DIR% using tar ...

rem Ensure tar is available (Windows 10+ includes bsdtar via libarchive or tar in PATH)
where tar >nul 2>&1
if errorlevel 1 (
  echo "ERROR: tar not found on PATH. Please install tar (bsdtar/libarchive or GNU tar) or add it to PATH."
  exit /b 1
)

rem Create the target directory then extract into it
mkdir "%TARGET_DIR%" 2>nul

rem Use tar to extract the zip file. On Windows tar (bsdtar) supports zip archives.
tar -xf "%ROOT%\%PY_ZIP%" -C "%TARGET_DIR%"
if errorlevel 1 (
  echo ERROR: tar failed to extract %PY_ZIP% into %TARGET_DIR%.
  exit /b 1
)

rem 5) Ensure the extracted folder has python.exe (python.exe will be inside a "python32" subfolder)
if not exist "%TARGET_DIR%\python.exe" (
  echo "ERROR: python.exe not found inside extracted py_32 (expected %TARGET_DIR%\python.exe)".
  exit /b 1
)

rem 6) Bootstrap pip in that python if necessary
echo Bootstrapping pip in %TARGET_DIR%\python.exe...
rem Append Lib\site-packages to python313._pth unconditionally
set "PTH_FILE=%TARGET_DIR%\python313._pth"
>> "%PTH_FILE%" echo Lib\site-packages
echo Appended Lib\site-packages to %PTH_FILE%.

set "GET_PIP=get-pip.py"
del /f /q "%GET_PIP%" 2>nul
echo Downloading get-pip.py using curl...
curl -fSL -o "%GET_PIP%" "https://bootstrap.pypa.io/get-pip.py"
if errorlevel 1 (
  echo ERROR: curl failed to download get-pip.py.
  exit /b 1
)

echo Running get-pip.py with %TARGET_DIR%\python.exe ...
"%TARGET_DIR%\python.exe" "%CD%\%GET_PIP%"
if errorlevel 1 (
  echo ERROR: get-pip.py failed when run with %TARGET_DIR%\python.exe.
  del /f /q "%GET_PIP%" 2>nul
  exit /b 1
)

echo Upgrading pip, setuptools, wheel...
"%TARGET_DIR%\python.exe" -m pip install --upgrade pip setuptools wheel
if errorlevel 1 (
  echo ERROR: Failed to upgrade pip/setuptools/wheel with %TARGET_DIR%\python.exe.
  del /f /q "%GET_PIP%" 2>nul
  exit /b 1
)

del /f /q "%GET_PIP%" 2>nul

rem 7) Install package using via that python: runs "python -m uv pip install <PKG>"
echo Installing package "%PKG%" using %TARGET_DIR%\python.exe -m uv pip install ...
"%TARGET_DIR%\python.exe" -m pip install uv
"%TARGET_DIR%\python.exe" -m uv pip install "%PKG%"
if errorlevel 1 (
  echo ERROR: Installation with pip failed.
  exit /b 1
)

echo Done.
popd
endlocal
