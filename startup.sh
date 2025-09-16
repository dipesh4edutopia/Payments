#!/bin/bash
# Set the path to the service account file
SERVICE_ACCOUNT_FILE="./service_account.json"

# Check if service account file exists
if [ ! -f "$SERVICE_ACCOUNT_FILE" ]; then
    echo "Error: Service account file not found at $SERVICE_ACCOUNT_FILE"
    echo "Current directory: $(pwd)"
    echo "Files in current directory:"
    ls -la
    exit 1
fi

# Debug information
echo "Starting application with service account: $SERVICE_ACCOUNT_FILE"

# Start the application
exec gunicorn -b :$PORT --timeout 300 --workers 2 --worker-class sync src.index:app
