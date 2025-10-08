#!/bin/bash

# Manual Server Setup for CI/CD - Psychology Booking System
# Run this script on your EC2 instance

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

log "🔧 Setting up server for CI/CD deployments..."

# Update system
log "Updating system packages..."
sudo apt update && sudo apt upgrade -y

# Install required packages
log "Installing required packages..."
sudo apt install -y git curl wget htop tree python3 python3-pip python3-venv python3-dev nginx

# Create psychology user if not exists
log "Creating psychology user..."
if ! id "psychology" &>/dev/null; then
    sudo useradd --system --shell /bin/bash --home /opt/psychology-booking --create-home psychology
    log "User psychology created"
else
    log "User psychology already exists"
fi

# Setup application directory structure
log "Setting up application directory structure..."
sudo mkdir -p /opt/psychology-booking/{app,venv,logs,backups}
sudo chown -R psychology:psychology /opt/psychology-booking/
sudo chmod 755 /opt/psychology-booking

# Setup git configuration for psychology user
log "Setting up git configuration..."
sudo -u psychology git config --global user.name "GitHub Actions"
sudo -u psychology git config --global user.email "actions@github.com"

# Copy current application to the app directory
log "Copying application files..."
sudo cp -r /home/ubuntu/Payments/* /opt/psychology-booking/app/
sudo chown -R psychology:psychology /opt/psychology-booking/app/

# Setup Python virtual environment
log "Setting up Python virtual environment..."
sudo -u psychology python3 -m venv /opt/psychology-booking/venv
sudo -u psychology /opt/psychology-booking/venv/bin/pip install --upgrade pip
sudo -u psychology /opt/psychology-booking/venv/bin/pip install -r /opt/psychology-booking/app/requirements.txt
sudo -u psychology /opt/psychology-booking/venv/bin/pip install gunicorn

# Create environment file template
log "Creating environment file template..."
sudo tee /opt/psychology-booking/.env > /dev/null << 'EOF'
# Psychology Booking System - Production Environment
# ===========================================
# DATABASE CONFIGURATION (SUPABASE)
# ===========================================
SUPABASE_URL=your_supabase_project_url_here
SUPABASE_KEY=your_supabase_anon_key_here
SUPABASE_SERVICE_KEY=your_supabase_service_role_key_here

# ===========================================
# JWT AUTHENTICATION
# ===========================================
JWT_SECRET_KEY=your_jwt_secret_key_here
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# ===========================================
# ADMIN CREDENTIALS
# ===========================================
ADMIN_EMAIL=admin@yourdomain.com
ADMIN_PASSWORD=your_admin_password_here

# ===========================================
# SMS SERVICE (BHASH SMS)
# ===========================================
BHASH_SMS_PASSWORD=your_bhash_sms_password_here

# ===========================================
# APPLICATION SETTINGS
# ===========================================
DEBUG=False
PAGE_SIZE=20
LOG_LEVEL=INFO
FLASK_ENV=production
FLASK_DEBUG=False
SECRET_KEY=your_flask_secret_key_here

# ===========================================
# SMTP EMAIL CONFIGURATION
# ===========================================
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_email_password_here
SMTP_USE_TLS=True

# ===========================================
# PAYMENT GATEWAY (RAZORPAY)
# ===========================================
RAZORPAY_KEY_ID=your_razorpay_key_id_here
RAZORPAY_KEY_SECRET=your_razorpay_key_secret_here

# ===========================================
# CORS CONFIGURATION
# ===========================================
CORS_ORIGINS=https://yourdomain.com

# ===========================================
# SERVER CONFIGURATION
# ===========================================
PORT=8000
HOST=127.0.0.1
EOF

sudo chown psychology:psychology /opt/psychology-booking/.env
sudo chmod 600 /opt/psychology-booking/.env

# Create systemd service
log "Creating systemd service..."
sudo tee /etc/systemd/system/psychology-booking.service > /dev/null << 'EOF'
[Unit]
Description=Psychology Booking System
After=network.target

[Service]
Type=exec
User=psychology
Group=psychology
WorkingDirectory=/opt/psychology-booking/app
Environment=PATH=/opt/psychology-booking/venv/bin
EnvironmentFile=/opt/psychology-booking/.env
ExecStart=/opt/psychology-booking/venv/bin/gunicorn --workers 3 --bind 127.0.0.1:8000 --timeout 120 --access-logfile /opt/psychology-booking/logs/access.log --error-logfile /opt/psychology-booking/logs/error.log src.index:app
ExecReload=/bin/kill -s HUP $MAINPID
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd and enable service
sudo systemctl daemon-reload
sudo systemctl enable psychology-booking

# Setup log rotation
log "Setting up log rotation..."
sudo tee /etc/logrotate.d/psychology-booking > /dev/null << 'EOF'
/opt/psychology-booking/logs/*.log {
    daily
    missingok
    rotate 52
    compress
    delaycompress
    notifempty
    create 644 psychology psychology
    postrotate
        systemctl reload psychology-booking
    endscript
}
EOF

# Create backup script
log "Creating backup script..."
sudo tee /opt/psychology-booking/backup.sh > /dev/null << 'EOF'
#!/bin/bash

# Backup script for Psychology Booking System
BACKUP_DIR="/opt/psychology-booking/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="psychology_backup_$DATE.tar.gz"

# Create backup
cd /opt/psychology-booking
tar -czf "$BACKUP_DIR/$BACKUP_FILE" \
    --exclude='venv' \
    --exclude='logs/*.log' \
    --exclude='__pycache__' \
    --exclude='.git' \
    app/ .env

# Keep only last 7 backups
find "$BACKUP_DIR" -name "psychology_backup_*.tar.gz" -type f -mtime +7 -delete

echo "Backup created: $BACKUP_FILE"
EOF

sudo chmod +x /opt/psychology-booking/backup.sh
sudo chown psychology:psychology /opt/psychology-booking/backup.sh

# Setup daily backup cron job
(sudo -u psychology crontab -l 2>/dev/null; echo "0 2 * * * /opt/psychology-booking/backup.sh") | sudo -u psychology crontab -

# Configure Nginx (basic configuration for now)
log "Configuring Nginx..."
sudo tee /etc/nginx/sites-available/psychology-booking > /dev/null << 'EOF'
server {
    listen 80;
    server_name _;
    
    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header X-Content-Type-Options "nosniff" always;
    
    # Static files
    location /static/ {
        alias /opt/psychology-booking/app/src/static/;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
    
    # Main application
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
    
    # Health check endpoint
    location /health {
        access_log off;
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
    }
}
EOF

# Enable site
sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -sf /etc/nginx/sites-available/psychology-booking /etc/nginx/sites-enabled/

# Test Nginx configuration
sudo nginx -t

# Start services
log "Starting services..."
sudo systemctl start psychology-booking
sudo systemctl reload nginx

# Check service status
log "Checking service status..."
if sudo systemctl is-active --quiet psychology-booking; then
    log "✅ Psychology Booking service is running"
else
    warning "❌ Psychology Booking service failed to start"
    sudo systemctl status psychology-booking --no-pager
fi

if sudo systemctl is-active --quiet nginx; then
    log "✅ Nginx is running"
else
    warning "❌ Nginx failed to start"
    sudo systemctl status nginx --no-pager
fi

log "🎉 Server setup completed successfully!"
echo
info "Next Steps:"
echo "1. Edit /opt/psychology-booking/.env with your actual configuration values"
echo "2. Restart the service: sudo systemctl restart psychology-booking"
echo "3. Test your application: curl http://localhost/health"
echo "4. Configure GitHub Secrets for CI/CD"
echo
info "Useful Commands:"
echo "• Check app status: sudo systemctl status psychology-booking"
echo "• View app logs: sudo journalctl -u psychology-booking -f"
echo "• Restart app: sudo systemctl restart psychology-booking"
echo "• Check nginx: sudo nginx -t && sudo systemctl reload nginx"
echo "• Run backup: sudo /opt/psychology-booking/backup.sh"