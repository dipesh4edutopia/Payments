#!/bin/bash
# Setup cron job for Psychology Booking System - Daily 60-day rolling window maintenance

echo "Psychology Booking System - Cron Setup"
echo "======================================"

# Configuration
API_URL="${API_BASE_URL:-http://localhost:5000}"
CRON_ENDPOINT="$API_URL/api/availability/cron/daily-maintenance"

echo "API URL: $API_URL"
echo "Cron Endpoint: $CRON_ENDPOINT"

# Check if ADMIN_TOKEN is set
if [ -z "$ADMIN_TOKEN" ]; then
    echo "❌ Error: ADMIN_TOKEN environment variable not set"
    echo "Please set it with: export ADMIN_TOKEN='your_admin_jwt_token'"
    exit 1
fi

echo "✅ ADMIN_TOKEN is set"

# Create the cron job entry
CRON_JOB="0 3 * * * curl -X POST -H \"Authorization: Bearer $ADMIN_TOKEN\" -H \"Content-Type: application/json\" \"$CRON_ENDPOINT\" >> /var/log/psychology_cron.log 2>&1"

echo ""
echo "Cron job to be added:"
echo "$CRON_JOB"
echo ""

# Ask for confirmation
read -p "Do you want to add this cron job? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    # Add the cron job
    (crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -
    
    if [ $? -eq 0 ]; then
        echo "✅ Cron job added successfully!"
        echo ""
        echo "The cron job will run daily at 3:00 AM and:"
        echo "- Maintain 60-day rolling availability window for all psychologists"
        echo "- Create missing slots for existing psychologists"
        echo "- Create full 60 days for new psychologists"
        echo "- Handle holidays and weekends automatically"
        echo ""
        echo "Logs will be written to: /var/log/psychology_cron.log"
        echo ""
        echo "To view current cron jobs: crontab -l"
        echo "To remove this cron job: crontab -e (then delete the line)"
    else
        echo "❌ Error adding cron job"
        exit 1
    fi
else
    echo "Cron setup cancelled"
fi

# Test the endpoint
echo ""
read -p "Do you want to test the cron endpoint now? (y/n): " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Testing cron endpoint..."
    curl -X POST \
        -H "Authorization: Bearer $ADMIN_TOKEN" \
        -H "Content-Type: application/json" \
        "$CRON_ENDPOINT"
    echo ""
    echo "Test completed. Check the response above for any errors."
fi
