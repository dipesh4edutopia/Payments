#!/bin/bash

# ============================================================================
# Psychology Booking System - AWS Ubuntu Deployment Script
# ============================================================================
# This script deploys the Psychology Booking System on AWS Ubuntu instance
# 
# Prerequisites:
# - Ubuntu 20.04+ server
# - Domain name pointing to your server IP
# - Root or sudo access
# 
# Usage: sudo bash deploy_aws_ubuntu.sh
# ============================================================================

set -e  # Exit on any error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration variables
APP_NAME="psychology-booking"
APP_USER="psychology"
APP_DIR="/opt/psychology-booking"
DOMAIN_NAME=""  # Will be prompted
EMAIL=""        # Will be prompted for SSL
PYTHON_VERSION="3.12"  # Updated for Ubuntu 24.04

# Logging function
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

# Check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        error "This script must be run as root (use sudo)"
    fi
}

# Get user input
get_user_input() {
    echo -e "${BLUE}============================================================================${NC}"
    echo -e "${BLUE}                    Psychology Booking System Deployment${NC}"
    echo -e "${BLUE}============================================================================${NC}"
    
    read -p "Enter your domain name (e.g., yourdomain.com): " DOMAIN_NAME
    if [[ -z "$DOMAIN_NAME" ]]; then
        error "Domain name is required"
    fi
    
    read -p "Enter your email for SSL certificate (Let's Encrypt): " EMAIL
    if [[ -z "$EMAIL" ]]; then
        error "Email is required for SSL certificate"
    fi
    
    echo -e "${GREEN}Configuration:${NC}"
    echo "Domain: $DOMAIN_NAME"
    echo "Email: $EMAIL"
    echo "App Directory: $APP_DIR"
    echo ""
    
    read -p "Continue with deployment? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
}

# Update system packages
update_system() {
    log "Updating system packages..."
    apt update && apt upgrade -y
    apt install -y software-properties-common curl wget git unzip
}

# Install Python and dependencies
install_python() {
    log "Installing Python $PYTHON_VERSION and dependencies..."
    
    # Install Python and essential packages
    apt install -y python3 python3-pip python3-venv python3-dev python3-full
    
    # Install system dependencies for Python packages
    apt install -y build-essential libssl-dev libffi-dev python3-setuptools
    apt install -y libpq-dev pkg-config  # For PostgreSQL client and package config
    
    # Install additional dependencies for Ubuntu 24.04
    apt install -y python3-wheel python3-setuptools-scm
    
    # Update pip to latest version
    python3 -m pip install --upgrade pip --break-system-packages || python3 -m pip install --upgrade pip
}

# Install Nginx
install_nginx() {
    log "Installing and configuring Nginx..."
    apt install -y nginx
    
    # Enable and start Nginx
    systemctl enable nginx
    systemctl start nginx
    
    # Allow Nginx through firewall
    ufw allow 'Nginx Full'
}

# Install Certbot for SSL
install_certbot() {
    log "Installing Certbot for SSL certificates..."
    
    # Install snapd if not present (recommended method for Ubuntu 24.04)
    apt install -y snapd
    
    # Install certbot via snap (recommended for Ubuntu 24.04)
    snap install core; snap refresh core
    snap install --classic certbot
    
    # Create symlink for certbot command
    ln -sf /snap/bin/certbot /usr/bin/certbot
    
    # Fallback: install via apt if snap fails
    if ! command -v certbot &> /dev/null; then
        log "Snap installation failed, trying apt..."
        apt install -y certbot python3-certbot-nginx
    fi
}

# Create application user
create_app_user() {
    log "Creating application user: $APP_USER"
    
    if ! id "$APP_USER" &>/dev/null; then
        useradd --system --shell /bin/bash --home $APP_DIR --create-home $APP_USER
        log "User $APP_USER created"
    else
        log "User $APP_USER already exists"
    fi
}

# Setup application directory
setup_app_directory() {
    log "Setting up application directory..."
    
    # Create directories
    mkdir -p $APP_DIR
    mkdir -p $APP_DIR/logs
    mkdir -p $APP_DIR/backups
    
    # Set ownership
    chown -R $APP_USER:$APP_USER $APP_DIR
    chmod 755 $APP_DIR
}

# Deploy application code
deploy_application() {
    log "Deploying application code..."
    
    # Copy application files (assuming script is run from project directory)
    if [[ -f "src/index.py" ]]; then
        log "Copying application files..."
        cp -r . $APP_DIR/app/
        
        # Remove unnecessary files
        rm -rf $APP_DIR/app/venv
        rm -rf $APP_DIR/app/.git
        rm -rf $APP_DIR/app/__pycache__
        rm -rf $APP_DIR/app/temp_cache
        
        # Set ownership
        chown -R $APP_USER:$APP_USER $APP_DIR/app/
    else
        error "Application files not found. Please run this script from the project root directory."
    fi
}

# Setup Python virtual environment
setup_python_env() {
    log "Setting up Python virtual environment..."
    
    # Switch to app user for virtual environment setup
    sudo -u $APP_USER bash << EOF
cd $APP_DIR
python3 -m venv venv --system-site-packages
source venv/bin/activate

# Upgrade pip in virtual environment
pip install --upgrade pip

# Install requirements with proper handling for Ubuntu 24.04
pip install -r app/requirements.txt

# Install gunicorn
pip install gunicorn

# Verify installation
python -c "import flask; print('Flask version:', flask.__version__)"
python -c "import gunicorn; print('Gunicorn installed successfully')"
EOF
    
    log "Python environment setup completed"
}

# Create environment file
create_env_file() {
    log "Creating environment configuration..."
    
    cat > $APP_DIR/.env << EOF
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
JWT_SECRET_KEY=$(openssl rand -base64 32)
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# ===========================================
# ADMIN CREDENTIALS
# ===========================================
ADMIN_EMAIL=admin@$DOMAIN_NAME
ADMIN_PASSWORD=$(openssl rand -base64 16)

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
SECRET_KEY=$(openssl rand -base64 32)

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
CORS_ORIGINS=https://$DOMAIN_NAME

# ===========================================
# GOOGLE PLAY INTEGRATION
# ===========================================
GOOGLE_SERVICE_ACCOUNT_FILE=$APP_DIR/app/service_account.json
GOOGLE_PLAY_PACKAGE_NAME=com.yourapp.package

# ===========================================
# SERVER CONFIGURATION
# ===========================================
PORT=8000
HOST=127.0.0.1
EOF
    
    # Set secure permissions
    chown $APP_USER:$APP_USER $APP_DIR/.env
    chmod 600 $APP_DIR/.env
    
    warning "IMPORTANT: Please edit $APP_DIR/.env and update all configuration values!"
}

# Create systemd service
create_systemd_service() {
    log "Creating systemd service..."
    
    cat > /etc/systemd/system/$APP_NAME.service << EOF
[Unit]
Description=Psychology Booking System
After=network.target

[Service]
Type=exec
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_DIR/app
Environment=PATH=$APP_DIR/venv/bin
EnvironmentFile=$APP_DIR/.env
ExecStart=$APP_DIR/venv/bin/gunicorn --workers 3 --bind 127.0.0.1:8000 --timeout 120 --access-logfile $APP_DIR/logs/access.log --error-logfile $APP_DIR/logs/error.log src.index:app
ExecReload=/bin/kill -s HUP \$MAINPID
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF
    
    # Reload systemd and enable service
    systemctl daemon-reload
    systemctl enable $APP_NAME
    
    log "Systemd service created and enabled"
}

# Configure Nginx
configure_nginx() {
    log "Configuring Nginx..."
    
    # Remove default site
    rm -f /etc/nginx/sites-enabled/default
    
    # Create site configuration
    cat > /etc/nginx/sites-available/$APP_NAME << EOF
server {
    listen 80;
    server_name $DOMAIN_NAME www.$DOMAIN_NAME;
    
    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;
    add_header Content-Security-Policy "default-src 'self' http: https: data: blob: 'unsafe-inline'" always;
    
    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_proxied expired no-cache no-store private must-revalidate auth;
    gzip_types text/plain text/css text/xml text/javascript application/x-javascript application/xml+rss application/javascript;
    
    # Rate limiting
    limit_req_zone \$binary_remote_addr zone=api:10m rate=10r/s;
    limit_req zone=api burst=20 nodelay;
    
    # Static files
    location /static/ {
        alias $APP_DIR/app/src/static/;
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
    
    # Main application
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
        
        # Handle WebSocket connections if needed
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
    }
    
    # Health check endpoint
    location /health {
        access_log off;
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
    }
    
    # Block access to sensitive files
    location ~ /\. {
        deny all;
    }
    
    location ~ \.(env|log|sql)$ {
        deny all;
    }
}
EOF
    
    # Enable site
    ln -sf /etc/nginx/sites-available/$APP_NAME /etc/nginx/sites-enabled/
    
    # Test Nginx configuration
    nginx -t
    
    # Reload Nginx
    systemctl reload nginx
    
    log "Nginx configured successfully"
}

# Setup SSL certificate
setup_ssl() {
    log "Setting up SSL certificate with Let's Encrypt..."
    
    # Get SSL certificate
    certbot --nginx -d $DOMAIN_NAME -d www.$DOMAIN_NAME --non-interactive --agree-tos --email $EMAIL --redirect
    
    # Setup auto-renewal
    (crontab -l 2>/dev/null; echo "0 12 * * * /usr/bin/certbot renew --quiet") | crontab -
    
    log "SSL certificate installed and auto-renewal configured"
}

# Setup firewall
setup_firewall() {
    log "Configuring firewall..."
    
    # Install and configure UFW
    apt install -y ufw
    
    # Default policies
    ufw default deny incoming
    ufw default allow outgoing
    
    # Allow SSH (be careful not to lock yourself out)
    ufw allow ssh
    
    # Allow HTTP and HTTPS
    ufw allow 'Nginx Full'
    
    # Enable firewall
    ufw --force enable
    
    log "Firewall configured"
}

# Create backup script
create_backup_script() {
    log "Creating backup script..."
    
    cat > $APP_DIR/backup.sh << 'EOF'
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
    
    chmod +x $APP_DIR/backup.sh
    chown $APP_USER:$APP_USER $APP_DIR/backup.sh
    
    # Setup daily backup cron job
    (crontab -u $APP_USER -l 2>/dev/null; echo "0 2 * * * $APP_DIR/backup.sh") | crontab -u $APP_USER -
    
    log "Backup script created and scheduled"
}

# Setup log rotation
setup_log_rotation() {
    log "Setting up log rotation..."
    
    cat > /etc/logrotate.d/$APP_NAME << EOF
$APP_DIR/logs/*.log {
    daily
    missingok
    rotate 52
    compress
    delaycompress
    notifempty
    create 644 $APP_USER $APP_USER
    postrotate
        systemctl reload $APP_NAME
    endscript
}
EOF
    
    log "Log rotation configured"
}

# Start services
start_services() {
    log "Starting services..."
    
    # Start the application
    systemctl start $APP_NAME
    
    # Check status
    if systemctl is-active --quiet $APP_NAME; then
        log "Application started successfully"
    else
        error "Failed to start application. Check logs: journalctl -u $APP_NAME"
    fi
    
    # Show status
    systemctl status $APP_NAME --no-pager
}

# Display final information
show_final_info() {
    echo -e "${GREEN}============================================================================${NC}"
    echo -e "${GREEN}                    DEPLOYMENT COMPLETED SUCCESSFULLY!${NC}"
    echo -e "${GREEN}============================================================================${NC}"
    echo ""
    echo -e "${BLUE}Application Details:${NC}"
    echo "• URL: https://$DOMAIN_NAME"
    echo "• Application Directory: $APP_DIR"
    echo "• User: $APP_USER"
    echo "• Service: $APP_NAME"
    echo ""
    echo -e "${BLUE}Important Files:${NC}"
    echo "• Environment Config: $APP_DIR/.env"
    echo "• Application Logs: $APP_DIR/logs/"
    echo "• Nginx Config: /etc/nginx/sites-available/$APP_NAME"
    echo "• Service Config: /etc/systemd/system/$APP_NAME.service"
    echo ""
    echo -e "${BLUE}Useful Commands:${NC}"
    echo "• Check app status: systemctl status $APP_NAME"
    echo "• View app logs: journalctl -u $APP_NAME -f"
    echo "• Restart app: systemctl restart $APP_NAME"
    echo "• Check nginx: nginx -t && systemctl reload nginx"
    echo "• Run backup: $APP_DIR/backup.sh"
    echo ""
    echo -e "${YELLOW}NEXT STEPS:${NC}"
    echo "1. Edit $APP_DIR/.env with your actual configuration values"
    echo "2. Restart the service: systemctl restart $APP_NAME"
    echo "3. Test your application at https://$DOMAIN_NAME"
    echo "4. Setup monitoring and alerting"
    echo ""
    echo -e "${RED}SECURITY REMINDER:${NC}"
    echo "• Change default admin password in .env file"
    echo "• Configure your Supabase database connection"
    echo "• Setup payment gateway credentials"
    echo "• Review and update CORS origins"
    echo ""
}

# Main deployment function
main() {
    log "Starting Psychology Booking System deployment..."
    
    check_root
    get_user_input
    
    update_system
    install_python
    install_nginx
    install_certbot
    
    create_app_user
    setup_app_directory
    deploy_application
    setup_python_env
    create_env_file
    
    create_systemd_service
    configure_nginx
    setup_ssl
    setup_firewall
    
    create_backup_script
    setup_log_rotation
    
    start_services
    show_final_info
    
    log "Deployment completed successfully!"
}

# Run main function
main "$@"
