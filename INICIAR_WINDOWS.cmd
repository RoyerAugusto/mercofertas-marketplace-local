@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>nul
  if not errorlevel 1 (
    py -3 -m venv .venv
  ) else (
    python -m venv .venv
  )
  if errorlevel 1 goto error
)
if not exist ".venv\mercofertas_instalado" (
  ".venv\Scripts\python.exe" -m pip install -r requirements-local.txt
  if errorlevel 1 goto error
)
".venv\Scripts\python.exe" preparar_local.py
if errorlevel 1 goto error
echo.
echo Abre http://127.0.0.1:8000/ en tu navegador.
echo Para detener presiona Ctrl+C.
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000
pause
exit /b
:error
echo.
echo No se pudo iniciar. Revisa el error anterior y LEEME_PRIMERO.txt.
pause
exit /b 1
