@echo off
REM Setup Windows Task Scheduler for Psychology Booking System - Daily 60-day rolling window maintenance

echo Psychology Booking System - Windows Cron Setup
echo ===============================================

REM Configuration
set API_URL=%API_BASE_URL%
if "%API_URL%"=="" set API_URL=http://localhost:5000
set CRON_ENDPOINT=%API_URL%/api/availability/cron/daily-maintenance

echo API URL: %API_URL%
echo Cron Endpoint: %CRON_ENDPOINT%

REM Check if ADMIN_TOKEN is set
if "%ADMIN_TOKEN%"=="" (
    echo ❌ Error: ADMIN_TOKEN environment variable not set
    echo Please set it with: set ADMIN_TOKEN=your_admin_jwt_token
    pause
    exit /b 1
)

echo ✅ ADMIN_TOKEN is set

REM Create the task
echo.
echo Creating Windows Task Scheduler job...

schtasks /create /tn "Psychology_Daily_Availability_Maintenance" /tr "curl -X POST -H \"Authorization: Bearer %ADMIN_TOKEN%\" -H \"Content-Type: application/json\" \"%CRON_ENDPOINT%\"" /sc daily /st 03:00 /f

if %errorlevel% equ 0 (
    echo ✅ Windows Task Scheduler job created successfully!
    echo.
    echo The task will run daily at 3:00 AM and:
    echo - Maintain 60-day rolling availability window for all psychologists
    echo - Create missing slots for existing psychologists
    echo - Create full 60 days for new psychologists
    echo - Handle holidays and weekends automatically
    echo.
    echo To view the task: schtasks /query /tn "Psychology_Daily_Availability_Maintenance"
    echo To delete the task: schtasks /delete /tn "Psychology_Daily_Availability_Maintenance" /f
) else (
    echo ❌ Error creating Windows Task Scheduler job
    pause
    exit /b 1
)

REM Test the endpoint
echo.
set /p test="Do you want to test the cron endpoint now? (y/n): "
if /i "%test%"=="y" (
    echo Testing cron endpoint...
    curl -X POST -H "Authorization: Bearer %ADMIN_TOKEN%" -H "Content-Type: application/json" "%CRON_ENDPOINT%"
    echo.
    echo Test completed. Check the response above for any errors.
)

pause
