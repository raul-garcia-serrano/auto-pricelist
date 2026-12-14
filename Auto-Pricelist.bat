@echo off
rem Auto-Pricelist - lanzador (doble clic)
cd /d "%~dp0"
call :ensure_env || goto :error
start "" ".venv\Scripts\pythonw.exe" -m auto_pricelist %*
exit /b 0

:ensure_env
if exist ".venv\Scripts\python.exe" exit /b 0
echo Preparando el entorno de Python por primera vez (solo se hace una vez)...
python -m venv .venv || exit /b 1
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
".venv\Scripts\python.exe" -m pip install -r requirements.txt || exit /b 1
exit /b 0

:error
echo.
echo No se pudo preparar el entorno. Compruebe que Python 3.12+ esta instalado.
pause
exit /b 1
