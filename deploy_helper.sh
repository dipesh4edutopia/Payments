#!/bin/bash

# ============================================================================
# Psychology Booking System - CI/CD Deployment Helper
# ============================================================================
# This script helps manage deployments and provides utilities for the CI/CD pipeline
# 
# Usage: 
#   ./deploy_helper.sh [command] [options]
#
# Commands:
#   setup-server      - Prepare server for CI/CD deployments
#   generate-keys     - Generate SSH keys for GitHub Actions
#   test-connection   - Test SSH connection to deployment server
#   rollback         - Manual rollback to previous version
#   health-check     - Check application health
#   logs             - View application logs
#   backup           - Create manual backup
#   restore          - Restore from backup
# ============================================================================

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Default values
DEFAULT_USER="ubuntu"
DEFAULT_PORT="22"
DEFAULT_APP_DIR="/opt/psychology-booking"
DEFAULT_SERVICE="psychology-booking"

# Functions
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

# Help function
show_help() {
    cat << EOF
🚀 Psychology Booking System - CI/CD Deployment Helper

USAGE:
    $0 [COMMAND] [OPTIONS]

COMMANDS:
    setup-server      Prepare server for CI/CD deployments
    generate-keys     Generate SSH keys for GitHub Actions
    test-connection   Test SSH connection to deployment server
    rollback         Manual rollback to previous version
    health-check     Check application health
    logs             View application logs
    backup           Create manual backup
    restore          Restore from backup
    help             Show this help message

OPTIONS:
    -h, --host       Server hostname or IP address
    -u, --user       SSH username (default: $DEFAULT_USER)
    -p, --port       SSH port (default: $DEFAULT_PORT)
    -k, --key        SSH private key file path
    -d, --dir        Application directory (default: $DEFAULT_APP_DIR)
    -s, --service    Service name (default: $DEFAULT_SERVICE)
    -e, --env        Environment (production/staging)

EXAMPLES:
    # Setup server for CI/CD
    $0 setup-server --host 13.234.56.78 --user ubuntu

    # Generate SSH keys
    $0 generate-keys

    # Test connection
    $0 test-connection --host your-server.com --key ~/.ssh/github_actions

    # Check application health
    $0 health-check --host your-domain.com

    # View logs
    $0 logs --host 13.234.56.78 --user ubuntu

    # Create backup
    $0 backup --host 13.234.56.78 --user ubuntu

    # Rollback to previous version
    $0 rollback --host 13.234.56.78 --user ubuntu

EOF
}

# Parse command line arguments
parse_args() {
    COMMAND=""
    HOST=""
    USER="$DEFAULT_USER"
    PORT="$DEFAULT_PORT"
    KEY=""
    APP_DIR="$DEFAULT_APP_DIR"
    SERVICE="$DEFAULT_SERVICE"
    ENVIRONMENT="production"

    while [[ $# -gt 0 ]]; do
        case $1 in
            setup-server|generate-keys|test-connection|rollback|health-check|logs|backup|restore|help)
                COMMAND="$1"
                shift
                ;;
            -h|--host)
                HOST="$2"
                shift 2
                ;;
            -u|--user)
                USER="$2"
                shift 2
                ;;
            -p|--port)
                PORT="$2"
                shift 2
                ;;
            -k|--key)
                KEY="$2"
                shift 2
                ;;
            -d|--dir)
                APP_DIR="$2"
                shift 2
                ;;
            -s|--service)
                SERVICE="$2"
                shift 2
                ;;
            -e|--env)
                ENVIRONMENT="$2"
                shift 2
                ;;
            *)
                error "Unknown option: $1"
                ;;
        esac
    done

    if [[ -z "$COMMAND" ]]; then
        show_help
        exit 0
    fi
}

# Setup server for CI/CD
setup_server() {
    log "Setting up server for CI/CD deployments..."
    
    if [[ -z "$HOST" ]]; then
        error "Host is required for server setup. Use --host option."
    fi

    info "Connecting to $USER@$HOST:$PORT"
    
    # Prepare SSH command
    SSH_CMD="ssh"
    if [[ -n "$KEY" ]]; then
        SSH_CMD="$SSH_CMD -i $KEY"
    fi
    SSH_CMD="$SSH_CMD -p $PORT $USER@$HOST"

    # Execute server setup
    $SSH_CMD << 'EOF'
        set -e
        
        echo "🔧 Preparing server for CI/CD deployments..."
        
        # Update system
        sudo apt update && sudo apt upgrade -y
        
        # Install required packages
        sudo apt install -y git curl wget htop tree
        
        # Setup application directory structure
        sudo mkdir -p /opt/psychology-booking/{app,venv,logs,backups}
        
        # Create psychology user if not exists
        if ! id "psychology" &>/dev/null; then
            sudo useradd --system --shell /bin/bash --home /opt/psychology-booking --create-home psychology
        fi
        
        # Set ownership
        sudo chown -R psychology:psychology /opt/psychology-booking/
        
        # Setup git configuration for psychology user
        sudo -u psychology git config --global user.name "GitHub Actions"
        sudo -u psychology git config --global user.email "actions@github.com"
        
        # Setup log rotation
        if [[ ! -f /etc/logrotate.d/psychology-booking ]]; then
            sudo tee /etc/logrotate.d/psychology-booking > /dev/null << 'LOGROTATE'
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
LOGROTATE
        fi
        
        # Setup backup cron job
        (sudo -u psychology crontab -l 2>/dev/null; echo "0 2 * * * /opt/psychology-booking/backup.sh") | sudo -u psychology crontab -
        
        echo "✅ Server setup completed successfully!"
EOF

    log "Server setup completed successfully!"
}

# Generate SSH keys for GitHub Actions
generate_keys() {
    log "Generating SSH keys for GitHub Actions..."
    
    KEY_DIR="$HOME/.ssh"
    KEY_NAME="github_actions"
    PRIVATE_KEY="$KEY_DIR/$KEY_NAME"
    PUBLIC_KEY="$KEY_DIR/${KEY_NAME}.pub"
    
    # Create .ssh directory if it doesn't exist
    mkdir -p "$KEY_DIR"
    chmod 700 "$KEY_DIR"
    
    # Generate SSH key pair
    if [[ -f "$PRIVATE_KEY" ]]; then
        warning "SSH key already exists at $PRIVATE_KEY"
        read -p "Overwrite existing key? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            info "Using existing key"
        else
            rm -f "$PRIVATE_KEY" "$PUBLIC_KEY"
        fi
    fi
    
    if [[ ! -f "$PRIVATE_KEY" ]]; then
        ssh-keygen -t ed25519 -C "github-actions@$(hostname)" -f "$PRIVATE_KEY" -N ""
        chmod 600 "$PRIVATE_KEY"
        chmod 644 "$PUBLIC_KEY"
        log "SSH key pair generated successfully!"
    fi
    
    echo
    info "🔑 SSH Key Files Generated:"
    echo "Private key: $PRIVATE_KEY"
    echo "Public key:  $PUBLIC_KEY"
    echo
    
    info "📋 Public Key (add to your server's authorized_keys):"
    echo "----------------------------------------"
    cat "$PUBLIC_KEY"
    echo "----------------------------------------"
    echo
    
    info "🔐 Private Key (add to GitHub Secrets):"
    echo "----------------------------------------"
    echo "Secret Name: PRODUCTION_SSH_KEY"
    echo "Secret Value:"
    cat "$PRIVATE_KEY"
    echo "----------------------------------------"
    echo
    
    if [[ -n "$HOST" ]]; then
        info "📤 Copy public key to server? (requires password/existing key authentication)"
        read -p "Copy public key to $USER@$HOST? (y/N): " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            ssh-copy-id -i "$PUBLIC_KEY" "$USER@$HOST"
            log "Public key copied to server successfully!"
        fi
    fi
}

# Test SSH connection
test_connection() {
    log "Testing SSH connection..."
    
    if [[ -z "$HOST" ]]; then
        error "Host is required for connection test. Use --host option."
    fi
    
    SSH_CMD="ssh"
    if [[ -n "$KEY" ]]; then
        SSH_CMD="$SSH_CMD -i $KEY"
    fi
    SSH_CMD="$SSH_CMD -p $PORT -o BatchMode=yes -o ConnectTimeout=10"
    
    info "Testing connection to $USER@$HOST:$PORT"
    
    if $SSH_CMD "$USER@$HOST" "echo 'Connection successful!'"; then
        log "✅ SSH connection test passed!"
        
        # Test sudo access
        info "Testing sudo access..."
        if $SSH_CMD "$USER@$HOST" "sudo -n true 2>/dev/null"; then
            log "✅ Sudo access confirmed!"
        else
            warning "❌ Sudo access not available (may require password)"
        fi
        
        # Test application directory
        info "Checking application directory..."
        if $SSH_CMD "$USER@$HOST" "test -d $APP_DIR"; then
            log "✅ Application directory exists: $APP_DIR"
        else
            warning "❌ Application directory not found: $APP_DIR"
        fi
        
        # Test service status
        info "Checking service status..."
        if $SSH_CMD "$USER@$HOST" "systemctl is-active --quiet $SERVICE 2>/dev/null"; then
            log "✅ Service is running: $SERVICE"
        else
            warning "❌ Service is not running or doesn't exist: $SERVICE"
        fi
        
    else
        error "❌ SSH connection test failed!"
    fi
}

# Health check
health_check() {
    if [[ -z "$HOST" ]]; then
        error "Host is required for health check. Use --host option."
    fi
    
    log "Performing health check on https://$HOST"
    
    # Basic health check
    if curl -s -f --max-time 10 "https://$HOST/health" > /dev/null; then
        log "✅ Health endpoint is responding"
        
        # Get detailed response
        RESPONSE=$(curl -s --max-time 10 "https://$HOST/health")
        info "Health response: $RESPONSE"
        
        # Check response time
        RESPONSE_TIME=$(curl -o /dev/null -s -w "%{time_total}" "https://$HOST/")
        info "Response time: ${RESPONSE_TIME}s"
        
        # Check SSL certificate
        SSL_INFO=$(curl -s -I "https://$HOST" | grep -i "strict-transport-security\|x-frame-options\|x-content-type-options" || true)
        if [[ -n "$SSL_INFO" ]]; then
            log "✅ Security headers present"
        else
            warning "⚠️  Some security headers may be missing"
        fi
        
    else
        error "❌ Health check failed - application may be down"
    fi
}

# View logs
view_logs() {
    if [[ -z "$HOST" ]]; then
        error "Host is required for viewing logs. Use --host option."
    fi
    
    log "Viewing application logs from $HOST"
    
    SSH_CMD="ssh"
    if [[ -n "$KEY" ]]; then
        SSH_CMD="$SSH_CMD -i $KEY"
    fi
    SSH_CMD="$SSH_CMD -p $PORT $USER@$HOST"
    
    info "Recent application logs:"
    $SSH_CMD "sudo journalctl -u $SERVICE -n 50 --no-pager"
    
    echo
    info "Recent error logs:"
    $SSH_CMD "sudo tail -n 20 $APP_DIR/logs/error.log 2>/dev/null || echo 'Error log not found'"
    
    echo
    info "Recent access logs:"
    $SSH_CMD "sudo tail -n 10 $APP_DIR/logs/access.log 2>/dev/null || echo 'Access log not found'"
}

# Create backup
create_backup() {
    if [[ -z "$HOST" ]]; then
        error "Host is required for backup. Use --host option."
    fi
    
    log "Creating manual backup on $HOST"
    
    SSH_CMD="ssh"
    if [[ -n "$KEY" ]]; then
        SSH_CMD="$SSH_CMD -i $KEY"
    fi
    SSH_CMD="$SSH_CMD -p $PORT $USER@$HOST"
    
    BACKUP_NAME="manual-backup-$(date +%Y%m%d_%H%M%S)"
    
    $SSH_CMD << EOF
        cd $APP_DIR
        sudo -u psychology tar -czf backups/$BACKUP_NAME.tar.gz app/ .env
        echo "✅ Backup created: backups/$BACKUP_NAME.tar.gz"
        ls -la backups/$BACKUP_NAME.tar.gz
EOF
    
    log "Manual backup completed: $BACKUP_NAME.tar.gz"
}

# Rollback
rollback() {
    if [[ -z "$HOST" ]]; then
        error "Host is required for rollback. Use --host option."
    fi
    
    warning "⚠️  ROLLBACK OPERATION - This will revert to the previous backup"
    read -p "Are you sure you want to proceed with rollback? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        info "Rollback cancelled"
        exit 0
    fi
    
    log "Performing rollback on $HOST"
    
    SSH_CMD="ssh"
    if [[ -n "$KEY" ]]; then
        SSH_CMD="$SSH_CMD -i $KEY"
    fi
    SSH_CMD="$SSH_CMD -p $PORT $USER@$HOST"
    
    $SSH_CMD << EOF
        set -e
        
        cd $APP_DIR/backups
        
        # Find the most recent backup
        LATEST_BACKUP=\$(ls -t pre-deploy-*.tar.gz 2>/dev/null | head -n1)
        
        if [ -z "\$LATEST_BACKUP" ]; then
            echo "❌ No backup found for rollback"
            exit 1
        fi
        
        echo "🔄 Rolling back to: \$LATEST_BACKUP"
        
        # Create rollback backup of current state
        ROLLBACK_BACKUP="before-rollback-\$(date +%Y%m%d_%H%M%S)"
        sudo -u psychology tar -czf \$ROLLBACK_BACKUP.tar.gz -C $APP_DIR app/ .env
        echo "📦 Current state backed up as: \$ROLLBACK_BACKUP.tar.gz"
        
        # Restore from backup
        sudo -u psychology tar -xzf \$LATEST_BACKUP -C $APP_DIR
        
        # Restart service
        echo "🔄 Restarting service..."
        sudo systemctl restart $SERVICE
        
        # Wait and verify
        sleep 10
        
        if sudo systemctl is-active --quiet $SERVICE; then
            echo "✅ Service is running after rollback"
        else
            echo "❌ Service failed to start after rollback"
            exit 1
        fi
        
        echo "✅ Rollback completed successfully"
EOF
    
    log "Rollback completed successfully!"
}

# Main execution
main() {
    parse_args "$@"
    
    case $COMMAND in
        setup-server)
            setup_server
            ;;
        generate-keys)
            generate_keys
            ;;
        test-connection)
            test_connection
            ;;
        health-check)
            health_check
            ;;
        logs)
            view_logs
            ;;
        backup)
            create_backup
            ;;
        rollback)
            rollback
            ;;
        help)
            show_help
            ;;
        *)
            error "Unknown command: $COMMAND"
            ;;
    esac
}

# Run main function
main "$@"