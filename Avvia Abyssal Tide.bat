@echo off
rem Doppio clic per avviare Abyssal Tide su Windows.
rem Al primo avvio crea l'ambiente .venv e installa le librerie.
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>nul
    if %errorlevel%==0 (
        py -3 -m venv .venv
    ) else (
        python -m venv .venv
    )
    if not exist ".venv\Scripts\python.exe" (
        echo Python 3.10 o superiore non trovato. Installalo da https://www.python.org/downloads/
        echo ricordandoti di spuntare "Add python.exe to PATH", poi riprova.
        pause
        exit /b 1
    )
)

fc /b requirements.txt .venv\requirements-installate.txt >nul 2>nul
if errorlevel 1 (
    echo Preparo le librerie del gioco, serve internet...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt || (pause & exit /b 1)
    copy /y requirements.txt .venv\requirements-installate.txt >nul
)

".venv\Scripts\python.exe" main.py %*
if errorlevel 1 pause
