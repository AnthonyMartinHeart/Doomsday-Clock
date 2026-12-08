@echo off
setlocal
cd /d "%~dp0"

echo === DOOMSDAY AUTOSTREAM ===
where python >nul 2>nul
if errorlevel 1 (
  echo No se encontro Python. Instala Python 3.10 o superior.
  pause
  exit /b 1
)

where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo No se encontro FFmpeg en PATH.
  echo Instala FFmpeg y agrega su carpeta bin al PATH de Windows.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creando entorno virtual local para evitar errores de permisos...
  python -m venv .venv
  if errorlevel 1 (
    echo No se pudo crear el entorno virtual.
    echo Comprueba que Python este instalado correctamente y que tengas permisos en esta carpeta.
    pause
    exit /b 1
  )
)

set "PY=.venv\Scripts\python.exe"

echo Instalando dependencias dentro de .venv...
"%PY%" -m pip install --upgrade pip
if errorlevel 1 (
  echo No se pudo actualizar pip. Se intentara continuar con la version instalada.
)

"%PY%" -m pip install -r requirements.txt
if errorlevel 1 (
  echo Error instalando dependencias dentro del entorno virtual.
  pause
  exit /b 1
)

echo Instalando Chromium de Playwright...
"%PY%" -m playwright install chromium
if errorlevel 1 (
  echo Error instalando Chromium.
  pause
  exit /b 1
)

echo.
echo Iniciando Doomsday AutoStream...
"%PY%" stream.py
pause
