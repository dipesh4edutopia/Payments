@echo off
REM Windows batch file to run the application locally

echo Starting application...
set FLASK_APP=src.index:app
set FLASK_ENV=development
set PORT=8080

REM Set the service account path (update this to your actual path)
set GOOGLE_APPLICATION_CREDENTIALS=%~dp0service_account.json

REM Check if service account file exists
if not exist "%GOOGLE_APPLICATION_CREDENTIALS%" (
    echo Error: Service account file not found at %GOOGLE_APPLICATION_CREDENTIALS%
    echo Current directory: %CD%
    dir /a
    pause
    exit /b 1
)

echo Using service account: %GOOGLE_APPLICATION_CREDENTIALS%
echo Starting Gunicorn...

REM Start the application
gunicorn -b :%PORT% --timeout 300 --workers 2 --worker-class sync src.index:app

if errorlevel 1 (
    echo.
    echo Application failed to start. Check the error above.
    pause
)
