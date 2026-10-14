@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0"

set "PY_VERSION=3.12.10"
set "NODE_VERSION=24.22.0"
set "OLLAMA_MODEL=qwen3:4b"
set "OLLAMA_EMBED=nomic-embed-text"
set "SETUP_TMP=%TEMP%\medcase-setup"

if not exist "backend\requirements.txt" goto :missing_root
if not exist "frontend\package-lock.json" goto :missing_root
if not exist "backend\.env.example" goto :missing_root

if /I "%PROCESSOR_ARCHITECTURE%"=="x86" (
  if /I not "%PROCESSOR_ARCHITEW6432%"=="AMD64" (
    echo Ce script demande Windows 64 bits.
    goto :failed
  )
)

mkdir "%SETUP_TMP%" 2>nul
call :refresh_path

echo.
echo MED CASE - preparation d'une machine Windows
echo Python %PY_VERSION%, Node.js %NODE_VERSION%, Ollama, modeles %OLLAMA_MODEL% et %OLLAMA_EMBED%.
echo Les modeles occupent plusieurs gigaoctets.
echo.

call :ensure_python
if errorlevel 1 goto :failed
call :ensure_node
if errorlevel 1 goto :failed
call :ensure_ollama
if errorlevel 1 goto :failed
call :setup_project
if errorlevel 1 goto :failed
call :pull_models
if errorlevel 1 goto :failed

echo.
echo Installation terminee.
echo.
echo Backend :
echo   backend\.venv\Scripts\python.exe backend\manage.py runserver
echo Frontend, dans un second terminal :
echo   npm run dev --prefix frontend
echo Application : http://localhost:5173
echo Verification IA :
echo   backend\.venv\Scripts\python.exe backend\manage.py check_ai
echo.
pause
exit /b 0

:missing_root
echo setup.bat doit rester a la racine du projet MED CASE.
goto :failed

:failed
echo.
echo Installation interrompue. Relancez setup.bat : les outils deja presents sont conserves.
echo.
pause
exit /b 1

:refresh_path
set "PATH=%LOCALAPPDATA%\Programs\Python\Python312;%LOCALAPPDATA%\Programs\Python\Python312\Scripts;%ProgramFiles%\Python312;%ProgramFiles%\Python312\Scripts;%ProgramFiles%\nodejs;%LOCALAPPDATA%\Programs\Ollama;%PATH%"
exit /b 0

:download
echo Telechargement de %~1
where.exe curl.exe >nul 2>&1
if errorlevel 1 goto :download_powershell
curl.exe -fL --retry 3 --retry-delay 2 -o "%~2" "%~1"
if not errorlevel 1 exit /b 0
:download_powershell
powershell.exe -NoProfile -Command "try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -Uri '%~1' -OutFile '%~2' -UseBasicParsing } catch { exit 1 }"
if errorlevel 1 (
  echo Echec du telechargement : %~1
  exit /b 1
)
exit /b 0

:python_ok
set "PY_CANDIDATE=%~1"
if not exist "!PY_CANDIDATE!" exit /b 1
echo !PY_CANDIDATE! | findstr /I "WindowsApps" >nul
if not errorlevel 1 exit /b 1
"!PY_CANDIDATE!" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)" >nul 2>&1
exit /b !ERRORLEVEL!

:find_python
set "PYTHON="
call :python_ok "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if not errorlevel 1 (
  set "PYTHON=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
  exit /b 0
)
call :python_ok "%ProgramFiles%\Python312\python.exe"
if not errorlevel 1 (
  set "PYTHON=%ProgramFiles%\Python312\python.exe"
  exit /b 0
)
where.exe python >nul 2>&1
if errorlevel 1 exit /b 0
for /f "delims=" %%P in ('where.exe python') do (
  call :python_ok "%%~P"
  if not errorlevel 1 (
    set "PYTHON=%%~P"
    exit /b 0
  )
)
exit /b 0

:ensure_python
call :find_python
if defined PYTHON (
  echo Python deja present : !PYTHON!
  exit /b 0
)
echo Installation de Python %PY_VERSION%...
set "PY_ARCH=amd64"
if /I "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "PY_ARCH=arm64"
if /I "%PROCESSOR_ARCHITEW6432%"=="ARM64" set "PY_ARCH=arm64"
set "ALLUSERS=0"
net session >nul 2>&1
if not errorlevel 1 set "ALLUSERS=1"
set "PY_EXE=%SETUP_TMP%\python-%PY_VERSION%-%PY_ARCH%.exe"
call :download "https://www.python.org/ftp/python/%PY_VERSION%/python-%PY_VERSION%-%PY_ARCH%.exe" "%PY_EXE%"
if errorlevel 1 exit /b 1
"%PY_EXE%" /quiet InstallAllUsers=%ALLUSERS% PrependPath=1 Include_pip=1 Include_test=0 Include_launcher=1 Shortcuts=0
set "INSTALL_EXIT=!ERRORLEVEL!"
if "!INSTALL_EXIT!"=="0" goto :python_installed
if "!INSTALL_EXIT!"=="3010" goto :python_installed
echo Echec de l'installateur Python. Code !INSTALL_EXIT!.
exit /b 1
:python_installed
call :refresh_path
call :find_python
if not defined PYTHON (
  echo Python est installe mais introuvable dans cette session.
  exit /b 1
)
echo Python installe : !PYTHON!
exit /b 0

:node_ok
set "NODE_CANDIDATE=%~1"
if not exist "!NODE_CANDIDATE!" exit /b 1
echo !NODE_CANDIDATE! | findstr /I "WindowsApps" >nul
if not errorlevel 1 exit /b 1
"!NODE_CANDIDATE!" -e "process.exit(Number(process.versions.node.split('.')[0]) >= 20 ? 0 : 1)" >nul 2>&1
exit /b !ERRORLEVEL!

:find_node
set "NODE="
where.exe node >nul 2>&1
if errorlevel 1 exit /b 0
for /f "delims=" %%P in ('where.exe node') do (
  call :node_ok "%%~P"
  if not errorlevel 1 (
    set "NODE=%%~P"
    exit /b 0
  )
)
exit /b 0

:ensure_node
call :find_node
if defined NODE (
  echo Node.js deja present : !NODE!
  exit /b 0
)
echo Installation de Node.js %NODE_VERSION%...
set "NODE_ARCH=x64"
if /I "%PROCESSOR_ARCHITECTURE%"=="ARM64" set "NODE_ARCH=arm64"
if /I "%PROCESSOR_ARCHITEW6432%"=="ARM64" set "NODE_ARCH=arm64"
set "NODE_DIR="
net session >nul 2>&1
if errorlevel 1 goto :node_zip
set "NODE_MSI=%SETUP_TMP%\node-v%NODE_VERSION%-%NODE_ARCH%.msi"
call :download "https://nodejs.org/dist/v%NODE_VERSION%/node-v%NODE_VERSION%-%NODE_ARCH%.msi" "%NODE_MSI%"
if errorlevel 1 exit /b 1
msiexec /i "%NODE_MSI%" /qn /norestart
set "INSTALL_EXIT=!ERRORLEVEL!"
if "!INSTALL_EXIT!"=="0" goto :node_finish
if "!INSTALL_EXIT!"=="3010" goto :node_finish
echo L'installateur MSI a echoue. Extraction de l'archive.
:node_zip
set "NODE_DIR=%LOCALAPPDATA%\Programs\node-v%NODE_VERSION%-win-%NODE_ARCH%"
set "NODE_ZIP=%SETUP_TMP%\node-v%NODE_VERSION%-win-%NODE_ARCH%.zip"
call :download "https://nodejs.org/dist/v%NODE_VERSION%/node-v%NODE_VERSION%-win-%NODE_ARCH%.zip" "%NODE_ZIP%"
if errorlevel 1 exit /b 1
mkdir "%LOCALAPPDATA%\Programs" 2>nul
tar.exe -xf "%NODE_ZIP%" -C "%LOCALAPPDATA%\Programs"
if errorlevel 1 (
  echo Extraction de Node.js impossible.
  exit /b 1
)
set "PATH=%NODE_DIR%;%PATH%"
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "$dir=$env:NODE_DIR; $user=[Environment]::GetEnvironmentVariable('Path','User'); if (-not $user) { $user='' }; if ($user.Split(';') -notcontains $dir) { $joined=($dir.TrimEnd(';') + ';' + $user.TrimStart(';')).Trim(';'); [Environment]::SetEnvironmentVariable('Path', $joined, 'User') }"
if errorlevel 1 echo Node.js fonctionne dans cette fenetre. Le PATH utilisateur n'a pas pu etre enregistre.
:node_finish
call :refresh_path
if defined NODE_DIR set "PATH=%NODE_DIR%;%PATH%"
call :find_node
if not defined NODE (
  echo Node.js est installe mais introuvable dans cette session.
  exit /b 1
)
echo Node.js installe : !NODE!
exit /b 0

:find_ollama
set "OLLAMA="
if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" set "OLLAMA=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
if not defined OLLAMA if exist "%LOCALAPPDATA%\Ollama\ollama.exe" set "OLLAMA=%LOCALAPPDATA%\Ollama\ollama.exe"
if defined OLLAMA exit /b 0
where.exe ollama >nul 2>&1
if errorlevel 1 exit /b 0
for /f "delims=" %%P in ('where.exe ollama') do (
  if not defined OLLAMA set "OLLAMA=%%~P"
)
exit /b 0

:ensure_ollama
call :find_ollama
if defined OLLAMA (
  echo Ollama deja present : !OLLAMA!
  exit /b 0
)
echo Installation d'Ollama...
set "OLLAMA_SETUP=%SETUP_TMP%\OllamaSetup.exe"
call :download "https://ollama.com/download/OllamaSetup.exe" "%OLLAMA_SETUP%"
if errorlevel 1 exit /b 1
"%OLLAMA_SETUP%" /VERYSILENT /NORESTART /SUPPRESSMSGBOXES
set "OLLAMA_EXIT=%ERRORLEVEL%"
call :refresh_path
call :find_ollama
if defined OLLAMA (
  echo Ollama installe : !OLLAMA!
  exit /b 0
)
echo Echec de l'installateur Ollama. Code !OLLAMA_EXIT!.
exit /b 1

:wait_ollama
set /a WAIT_N=0
:wait_ollama_loop
curl.exe -fsS "http://127.0.0.1:11434/api/tags" >nul 2>&1
if not errorlevel 1 exit /b 0
set /a WAIT_N+=1
if !WAIT_N! GEQ 30 exit /b 1
ping -n 3 127.0.0.1 >nul
goto :wait_ollama_loop

:pull_models
call :wait_ollama
if not errorlevel 1 goto :models_ready
echo Demarrage d'Ollama...
start "Ollama" /MIN "!OLLAMA!" serve
call :wait_ollama
if errorlevel 1 (
  echo Ollama ne repond pas sur http://127.0.0.1:11434.
  exit /b 1
)
:models_ready
echo Telechargement du modele %OLLAMA_MODEL%...
"!OLLAMA!" pull %OLLAMA_MODEL%
if errorlevel 1 exit /b 1
echo Telechargement du modele %OLLAMA_EMBED%...
"!OLLAMA!" pull %OLLAMA_EMBED%
if errorlevel 1 exit /b 1
exit /b 0

:setup_project
if exist "backend\.venv\Scripts\python.exe" goto :project_pip
echo Creation de l'environnement Python...
"!PYTHON!" -m venv "backend\.venv"
if errorlevel 1 exit /b 1
:project_pip
echo Installation des paquets Python...
"backend\.venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 exit /b 1
"backend\.venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt"
if errorlevel 1 exit /b 1
if not exist "backend\.env" copy /Y "backend\.env.example" "backend\.env" >nul
echo Migrations et comptes de demonstration...
"backend\.venv\Scripts\python.exe" "backend\manage.py" migrate --noinput
if errorlevel 1 exit /b 1
"backend\.venv\Scripts\python.exe" "backend\manage.py" seed
if errorlevel 1 exit /b 1
echo Installation des paquets npm...
call npm.cmd ci --prefix "%CD%\frontend"
if errorlevel 1 exit /b 1
exit /b 0
