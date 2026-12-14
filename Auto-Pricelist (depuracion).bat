@echo off
rem Auto-Pricelist - modo depuracion: consola visible + selector "Empezar en el paso"
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv || goto :error
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto :error
)
".venv\Scripts\python.exe" -m auto_pricelist --dev %*
echo.
echo La aplicacion se ha cerrado. Los registros estan en %%LOCALAPPDATA%%\B^&R Industrial Automation\Auto-Pricelist\logs
pause
exit /b 0

:error
echo No se pudo preparar el entorno. Compruebe que Python 3.12+ esta instalado.
pause
exit /b 1
