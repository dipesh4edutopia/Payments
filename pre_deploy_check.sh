#!/bin/bash

# ============================================================================
# Psychology Booking System - Pre-Deployment System Check
# ============================================================================
# This script checks system compatibility before running the main deployment
# 
# Usage: bash pre_deploy_check.sh
# ============================================================================

set -e

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[CHECK] $1${NC}"
}

error() {
    echo -e "${RED}[ERROR] $1${NC}"
}

warning() {
    echo -e "${YELLOW}[WARNING] $1${NC}"
}

info() {
    echo -e "${BLUE}[INFO] $1${NC}"
}

# Check Ubuntu version
check_ubuntu_version() {
    log "Checking Ubuntu version..."
    
    if [[ -f /etc/lsb-release ]]; then
        source /etc/lsb-release
        echo "Detected: $DISTRIB_DESCRIPTION"
        
        if [[ "$DISTRIB_ID" == "Ubuntu" ]]; then
            version=$(echo $DISTRIB_RELEASE | cut -d. -f1)
            if [[ $version -ge 20 ]]; then
                log "✓ Ubuntu version is compatible (20.04+)"
            else
                error "✗ Ubuntu version too old. Minimum required: 20.04"
                exit 1
            fi
        else
            error "✗ This script is designed for Ubuntu only"
            exit 1
        fi
    else
        error "✗ Cannot detect Ubuntu version"
        exit 1
    fi
}

# Check if running as root
check_root() {
    log "Checking root privileges..."
    
    if [[ $EUID -eq 0 ]]; then
        log "✓ Running with root privileges"
    else
        error "✗ This script must be run as root (use sudo)"
        exit 1
    fi
}

# Check system resources
check_system_resources() {
    log "Checking system resources..."
    
    # Check RAM
    ram_mb=$(free -m | awk 'NR==2{printf "%.0f", $2}')
    if [[ $ram_mb -ge 2048 ]]; then
        log "✓ RAM: ${ram_mb}MB (minimum 2GB)"
    else
        warning "⚠ RAM: ${ram_mb}MB (recommended: 4GB+)"
    fi
    
    # Check disk space
    disk_gb=$(df -BG / | awk 'NR==2{print $4}' | sed 's/G//')
    if [[ $disk_gb -ge 10 ]]; then
        log "✓ Disk space: ${disk_gb}GB available"
    else
        error "✗ Insufficient disk space: ${disk_gb}GB (minimum: 10GB)"
        exit 1
    fi
    
    # Check CPU cores
    cpu_cores=$(nproc)
    log "✓ CPU cores: $cpu_cores"
}

# Check network connectivity
check_network() {
    log "Checking network connectivity..."
    
    if ping -c 1 google.com &> /dev/null; then
        log "✓ Internet connectivity available"
    else
        error "✗ No internet connectivity"
        exit 1
    fi
    
    if ping -c 1 archive.ubuntu.com &> /dev/null; then
        log "✓ Ubuntu repositories accessible"
    else
        warning "⚠ Ubuntu repositories may not be accessible"
    fi
}

# Check required ports
check_ports() {
    log "Checking port availability..."
    
    ports=(80 443 8000)
    for port in "${ports[@]}"; do
        if netstat -tuln 2>/dev/null | grep -q ":$port "; then
            warning "⚠ Port $port is already in use"
        else
            log "✓ Port $port is available"
        fi
    done
}

# Check if project files exist
check_project_files() {
    log "Checking project files..."
    
    required_files=("src/index.py" "requirements.txt" ".env.example")
    
    for file in "${required_files[@]}"; do
        if [[ -f "$file" ]]; then
            log "✓ Found: $file"
        else
            error "✗ Missing required file: $file"
            exit 1
        fi
    done
}

# Check Python availability
check_python() {
    log "Checking Python availability..."
    
    if command -v python3 &> /dev/null; then
        python_version=$(python3 --version | cut -d' ' -f2)
        log "✓ Python3 available: $python_version"
    else
        info "Python3 not installed (will be installed during deployment)"
    fi
}

# Main check function
main() {
    echo -e "${BLUE}============================================================================${NC}"
    echo -e "${BLUE}           Psychology Booking System - Pre-Deployment Check${NC}"
    echo -e "${BLUE}============================================================================${NC}"
    echo ""
    
    check_root
    check_ubuntu_version
    check_system_resources
    check_network
    check_ports
    check_python
    check_project_files
    
    echo ""
    echo -e "${GREEN}============================================================================${NC}"
    echo -e "${GREEN}                    PRE-DEPLOYMENT CHECK COMPLETED${NC}"
    echo -e "${GREEN}============================================================================${NC}"
    echo ""
    echo -e "${GREEN}✓ System is ready for deployment!${NC}"
    echo ""
    echo -e "${BLUE}Next steps:${NC}"
    echo "1. Run the main deployment script: sudo ./deploy_aws_ubuntu.sh"
    echo "2. Have your domain name and email ready"
    echo "3. Prepare your environment variables (Supabase, Razorpay, etc.)"
    echo ""
}

# Run main function
main "$@"
