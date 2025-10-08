#!/bin/bash

# CI/CD Pipeline Setup for Existing Deployment
# Run this script on your EC2 instance where application is already deployed

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

error() {
    echo -e "${RED}[ERROR] $1${NC}"
    exit 1
}

warning() {
    echo -e "${YELLOW}[WARNING] $1${NC}"
}

info() {
    echo -e "${BLUE}[INFO] $1${NC}"
}

log "🔧 Setting up CI/CD pipeline for existing deployment..."

# Check if application is already running
if pgrep -f "python.*src.*index" > /dev/null; then
    log "✅ Application is already running"
    EXISTING_APP=true
else
    warning "⚠️  Application doesn't seem to be running"
    EXISTING_APP=false
fi

# Create psychology user if not exists (for CI/CD automation)
log "Creating psychology user for CI/CD..."
if ! id "psychology" &>/dev/null; then
    sudo useradd --system --shell /bin/bash --home /opt/psychology-booking --create-home psychology
    log "User psychology created"
else
    log "User psychology already exists"
fi

# Setup CI/CD directories
log "Setting up CI/CD directory structure..."
sudo mkdir -p /opt/psychology-booking/{backups,logs}
sudo chown -R psychology:psychology /opt/psychology-booking/
sudo chmod 755 /opt/psychology-booking

# Setup git configuration for psychology user
log "Setting up git configuration for automated deployments..."
sudo -u psychology git config --global user.name "GitHub Actions"
sudo -u psychology git config --global user.email "actions@github.com"

# Create backup script for CI/CD
log "Creating backup script for deployments..."
sudo tee /opt/psychology-booking/backup.sh > /dev/null << 'EOF'
#!/bin/bash

# Backup script for CI/CD deployments
BACKUP_DIR="/opt/psychology-booking/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="pre-deploy-$DATE.tar.gz"

# Find the current application directory
APP_DIR=""
if [ -d "/home/ubuntu/Payments" ]; then
    APP_DIR="/home/ubuntu/Payments"
elif [ -d "/opt/psychology-booking/app" ]; then
    APP_DIR="/opt/psychology-booking/app"
else
    echo "❌ Application directory not found"
    exit 1
fi

echo "📦 Creating backup from: $APP_DIR"

# Create backup
tar -czf "$BACKUP_DIR/$BACKUP_FILE" \
    --exclude='venv' \
    --exclude='__pycache__' \
    --exclude='.git' \
    --exclude='*.pyc' \
    --exclude='logs' \
    -C "$(dirname "$APP_DIR")" "$(basename "$APP_DIR")"

# Also backup .env if it exists
if [ -f "$APP_DIR/.env" ]; then
    tar -rf "$BACKUP_DIR/$BACKUP_FILE" -C "$APP_DIR" .env
fi

# Keep only last 10 backups
find "$BACKUP_DIR" -name "pre-deploy-*.tar.gz" -type f | sort -r | tail -n +11 | xargs -r rm

echo "✅ Backup created: $BACKUP_FILE"
ls -la "$BACKUP_DIR/$BACKUP_FILE"
EOF

sudo chmod +x /opt/psychology-booking/backup.sh
sudo chown psychology:psychology /opt/psychology-booking/backup.sh

# Create deployment script for CI/CD
log "Creating deployment script for CI/CD..."
sudo tee /opt/psychology-booking/deploy.sh > /dev/null << 'EOF'
#!/bin/bash

# CI/CD Deployment Script
set -e

APP_DIR="/home/ubuntu/Payments"
BACKUP_DIR="/opt/psychology-booking/backups"

echo "🚀 Starting CI/CD deployment..."

# Create backup before deployment
/opt/psychology-booking/backup.sh

# Navigate to app directory
cd "$APP_DIR"

# Pull latest changes
echo "📥 Pulling latest changes..."
git fetch origin
git reset --hard origin/main

# Install/update dependencies if requirements.txt changed
if [ -f "requirements.txt" ]; then
    echo "📦 Updating dependencies..."
    if [ -d "venv" ]; then
        source venv/bin/activate
        pip install -r requirements.txt
        deactivate
    else
        pip3 install -r requirements.txt
    fi
fi

# Find and restart the application process
echo "🔄 Restarting application..."
if pgrep -f "python.*src.*index" > /dev/null; then
    pkill -f "python.*src.*index"
    sleep 3
fi

# Start application in background
if [ -d "venv" ]; then
    nohup venv/bin/python src/index.py > logs/app.log 2>&1 &
else
    nohup python3 src/index.py > logs/app.log 2>&1 &
fi

sleep 5

# Check if application started successfully
if pgrep -f "python.*src.*index" > /dev/null; then
    echo "✅ Application restarted successfully"
else
    echo "❌ Application failed to start, checking logs..."
    tail -n 20 logs/app.log
    exit 1
fi

echo "🎉 Deployment completed successfully!"
EOF

sudo chmod +x /opt/psychology-booking/deploy.sh
sudo chown psychology:psychology /opt/psychology-booking/deploy.sh

# Setup log directory for application
log "Setting up log directory..."
if [ ! -d "/home/ubuntu/Payments/logs" ]; then
    mkdir -p /home/ubuntu/Payments/logs
    chown ubuntu:ubuntu /home/ubuntu/Payments/logs
fi

# Setup SSH access for psychology user
log "Setting up SSH access for CI/CD user..."
sudo mkdir -p /home/psychology/.ssh
sudo chown psychology:psychology /home/psychology/.ssh
sudo chmod 700 /home/psychology/.ssh

# Add ubuntu user to psychology group for file access
sudo usermod -a -G ubuntu psychology
sudo usermod -a -G psychology ubuntu

# Set appropriate permissions
sudo chmod -R g+rw /home/ubuntu/Payments
sudo chmod g+s /home/ubuntu/Payments

# Create a health check script
log "Creating health check script..."
sudo tee /opt/psychology-booking/health_check.sh > /dev/null << 'EOF'
#!/bin/bash

# Health check for CI/CD
HEALTH_URL="http://localhost:5000/health"
MAX_ATTEMPTS=10
ATTEMPT=1

echo "🔍 Checking application health..."

while [ $ATTEMPT -le $MAX_ATTEMPTS ]; do
    if curl -s -f "$HEALTH_URL" > /dev/null 2>&1; then
        echo "✅ Health check passed (attempt $ATTEMPT)"
        exit 0
    else
        echo "⏳ Health check failed, attempt $ATTEMPT/$MAX_ATTEMPTS"
        sleep 5
        ATTEMPT=$((ATTEMPT + 1))
    fi
done

echo "❌ Health check failed after $MAX_ATTEMPTS attempts"
exit 1
EOF

sudo chmod +x /opt/psychology-booking/health_check.sh
sudo chown psychology:psychology /opt/psychology-booking/health_check.sh

# Setup log rotation for CI/CD logs
log "Setting up log rotation..."
sudo tee /etc/logrotate.d/psychology-booking-cicd > /dev/null << 'EOF'
/opt/psychology-booking/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 psychology psychology
}

/home/ubuntu/Payments/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 ubuntu ubuntu
}
EOF

# Test the setup
log "Testing CI/CD setup..."

# Test backup
info "Testing backup functionality..."
sudo -u psychology /opt/psychology-booking/backup.sh

# Test health check
info "Testing health check..."
/opt/psychology-booking/health_check.sh

log "🎉 CI/CD pipeline setup completed successfully!"
echo
info "Summary:"
echo "• CI/CD user: psychology"
echo "• Backup script: /opt/psychology-booking/backup.sh"
echo "• Deploy script: /opt/psychology-booking/deploy.sh"
echo "• Health check: /opt/psychology-booking/health_check.sh"
echo "• Logs directory: /opt/psychology-booking/logs/"
echo
info "Next Steps:"
echo "1. Generate SSH keys for GitHub Actions:"
echo "   ssh-keygen -t ed25519 -C 'github-actions' -f ~/.ssh/github_actions"
echo
echo "2. Add public key to authorized_keys:"
echo "   cat ~/.ssh/github_actions.pub >> ~/.ssh/authorized_keys"
echo
echo "3. Configure GitHub Secrets:"
echo "   PRODUCTION_HOST: $(curl -s ifconfig.me)"
echo "   PRODUCTION_USER: ubuntu"
echo "   PRODUCTION_SSH_KEY: (content of ~/.ssh/github_actions)"
echo "   PRODUCTION_PORT: 22"
echo
echo "4. Test deployment manually:"
echo "   sudo -u psychology /opt/psychology-booking/deploy.sh"
echo
info "✅ Your application is ready for CI/CD automation!"