# PowerShell script to deploy the application
Write-Host "Starting deployment..." -ForegroundColor Green

# Check if gcloud is installed
if (-not (Get-Command gcloud -ErrorAction SilentlyContinue)) {
    Write-Host "Error: Google Cloud SDK is not installed or not in PATH" -ForegroundColor Red
    exit 1
}

# Check if service account file exists
$serviceAccountPath = ".\service_account.json"
if (-not (Test-Path $serviceAccountPath)) {
    Write-Host "Error: service_account.json not found in the current directory" -ForegroundColor Red
    Write-Host "Please ensure the service account file is in the project root"
    exit 1
}

# Show current directory contents for debugging
Write-Host "Current directory: $(Get-Location)"
Write-Host "Files in current directory:"
Get-ChildItem | Format-Table Name, Length, LastWriteTime

# Deploy the application
Write-Host "Deploying to Google App Engine..." -ForegroundColor Cyan
try {
    gcloud app deploy --quiet
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Deployment completed successfully!" -ForegroundColor Green
    } else {
        Write-Host "Deployment failed. Check the error messages above." -ForegroundColor Red
    }
} catch {
    Write-Host "An error occurred during deployment: $_" -ForegroundColor Red
    exit 1
}
