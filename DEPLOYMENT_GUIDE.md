# Psychology Booking System - AWS Ubuntu Deployment Guide

## Overview

This guide provides step-by-step instructions for deploying the Psychology Booking System on an AWS Ubuntu instance. The deployment includes a complete production setup with Nginx, SSL certificates, systemd services, and security configurations.

## Prerequisites

### AWS Instance Requirements
- **Instance Type**: t3.medium or higher (2 vCPU, 4GB RAM minimum)
- **Operating System**: Ubuntu 20.04 LTS or 22.04 LTS
- **Storage**: 20GB+ SSD storage
- **Security Group**: Allow ports 22 (SSH), 80 (HTTP), 443 (HTTPS)

### Domain and DNS
- A registered domain name
- DNS A record pointing to your AWS instance's public IP
- Access to domain DNS management

### Required Information
- Domain name (e.g., `yourdomain.com`)
- Email address for SSL certificate registration
- Supabase project credentials
- Payment gateway credentials (Razorpay)
- SMTP email credentials (optional)

## Pre-Deployment Setup

### 1. AWS Instance Setup

1. **Launch EC2 Instance**:
   ```bash
   # Choose Ubuntu 20.04/22.04 LTS
   # Instance type: t3.medium or higher
   # Configure security group with ports 22, 80, 443
   ```

2. **Connect to Instance**:
   ```bash
   ssh -i your-key.pem ubuntu@your-instance-ip
   ```

3. **Update System**:
   ```bash
   sudo apt update && sudo apt upgrade -y
   ```

### 2. Domain Configuration

1. **Set DNS A Record**:
   - Point your domain to the AWS instance public IP
   - Add both `yourdomain.com` and `www.yourdomain.com`

2. **Verify DNS Propagation**:
   ```bash
   nslookup yourdomain.com
   ```

## Deployment Process

### 1. Upload Project Files

Upload your project files to the server:

```bash
# Option 1: Using SCP
scp -i your-key.pem -r /path/to/psychology_booking_system ubuntu@your-instance-ip:~/

# Option 2: Using Git (recommended)
git clone https://github.com/yourusername/psychology_booking_system.git
cd psychology_booking_system
```

### 2. Run Deployment Script

1. **Make Script Executable**:
   ```bash
   chmod +x deploy_aws_ubuntu.sh
   ```

2. **Run Deployment**:
   ```bash
   sudo ./deploy_aws_ubuntu.sh
   ```

3. **Follow Prompts**:
   - Enter your domain name
   - Enter your email for SSL certificate
   - Confirm deployment settings

### 3. Configure Environment Variables

After deployment, edit the environment file:

```bash
sudo nano /opt/psychology-booking/.env
```

**Required Configuration**:

```env
# Database (Supabase)
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_anon_key
SUPABASE_SERVICE_KEY=your_service_role_key

# Admin Credentials
ADMIN_EMAIL=admin@yourdomain.com
ADMIN_PASSWORD=your_secure_password

# Payment Gateway (Razorpay)
RAZORPAY_KEY_ID=your_razorpay_key_id
RAZORPAY_KEY_SECRET=your_razorpay_key_secret

# SMS Service
BHASH_SMS_PASSWORD=your_sms_password

# Email Configuration (Optional)
SMTP_USERNAME=your_email@gmail.com
SMTP_PASSWORD=your_app_password

# Google Play Integration (Optional)
GOOGLE_SERVICE_ACCOUNT_FILE=/opt/psychology-booking/app/service_account.json
GOOGLE_PLAY_PACKAGE_NAME=com.yourapp.package
```

### 4. Restart Services

After configuration:

```bash
sudo systemctl restart psychology-booking
sudo systemctl reload nginx
```

## Post-Deployment Configuration

### 1. Database Setup

If you need to initialize the database:

```bash
cd /opt/psychology-booking/app
sudo -u psychology /opt/psychology-booking/venv/bin/python src/dataInitialization.py
```

### 2. SSL Certificate Verification

Check SSL certificate status:

```bash
sudo certbot certificates
```

### 3. Service Status Check

Verify all services are running:

```bash
# Check application
sudo systemctl status psychology-booking

# Check Nginx
sudo systemctl status nginx

# Check logs
sudo journalctl -u psychology-booking -f
```

## Application Structure

### Directory Layout
```
/opt/psychology-booking/
├── app/                    # Application code
│   ├── src/               # Source code
│   ├── requirements.txt   # Python dependencies
│   └── service_account.json
├── venv/                  # Python virtual environment
├── logs/                  # Application logs
├── backups/              # Automated backups
├── .env                  # Environment variables
└── backup.sh             # Backup script
```

### System Services
- **Application**: `psychology-booking.service`
- **Web Server**: `nginx.service`
- **SSL**: Automatic renewal via cron

## Monitoring and Maintenance

### 1. Log Monitoring

```bash
# Application logs
sudo tail -f /opt/psychology-booking/logs/error.log
sudo tail -f /opt/psychology-booking/logs/access.log

# System logs
sudo journalctl -u psychology-booking -f
sudo journalctl -u nginx -f
```

### 2. Performance Monitoring

```bash
# Check system resources
htop
df -h
free -m

# Check application performance
curl -I https://yourdomain.com/health
```

### 3. Backup Management

```bash
# Manual backup
sudo /opt/psychology-booking/backup.sh

# List backups
ls -la /opt/psychology-booking/backups/

# Restore from backup
cd /opt/psychology-booking
sudo tar -xzf backups/psychology_backup_YYYYMMDD_HHMMSS.tar.gz
```

## Security Considerations

### 1. Firewall Configuration
- Only ports 22, 80, 443 are open
- Rate limiting configured in Nginx
- UFW firewall enabled

### 2. SSL/TLS
- Let's Encrypt SSL certificates
- Automatic renewal configured
- HTTPS redirect enabled

### 3. Application Security
- Environment variables secured (600 permissions)
- Application runs as non-root user
- Security headers configured in Nginx

### 4. Regular Updates

```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Update Python packages
cd /opt/psychology-booking
sudo -u psychology /opt/psychology-booking/venv/bin/pip install --upgrade -r app/requirements.txt

# Restart application
sudo systemctl restart psychology-booking
```

## Troubleshooting

### Common Issues

1. **Application Won't Start**:
   ```bash
   # Check logs
   sudo journalctl -u psychology-booking -n 50
   
   # Check environment file
   sudo -u psychology cat /opt/psychology-booking/.env
   
   # Test configuration
   cd /opt/psychology-booking/app
   sudo -u psychology /opt/psychology-booking/venv/bin/python -c "from src.config import *"
   ```

2. **SSL Certificate Issues**:
   ```bash
   # Renew certificate manually
   sudo certbot renew --dry-run
   
   # Check certificate status
   sudo certbot certificates
   ```

3. **Database Connection Issues**:
   ```bash
   # Test Supabase connection
   cd /opt/psychology-booking/app
   sudo -u psychology /opt/psychology-booking/venv/bin/python -c "
   import os
   from dotenv import load_dotenv
   load_dotenv('/opt/psychology-booking/.env')
   print('SUPABASE_URL:', os.getenv('SUPABASE_URL'))
   "
   ```

4. **Permission Issues**:
   ```bash
   # Fix ownership
   sudo chown -R psychology:psychology /opt/psychology-booking/
   
   # Fix permissions
   sudo chmod 600 /opt/psychology-booking/.env
   sudo chmod +x /opt/psychology-booking/backup.sh
   ```

### Performance Optimization

1. **Increase Gunicorn Workers**:
   ```bash
   sudo nano /etc/systemd/system/psychology-booking.service
   # Change --workers 3 to --workers 4 (or more based on CPU cores)
   sudo systemctl daemon-reload
   sudo systemctl restart psychology-booking
   ```

2. **Nginx Optimization**:
   ```bash
   sudo nano /etc/nginx/sites-available/psychology-booking
   # Adjust worker_connections and other parameters
   sudo nginx -t
   sudo systemctl reload nginx
   ```

## Scaling Considerations

### Horizontal Scaling
- Use AWS Application Load Balancer
- Deploy multiple instances
- Shared database (Supabase handles this)
- Shared file storage (AWS S3)

### Vertical Scaling
- Upgrade instance type (t3.large, t3.xlarge)
- Increase Gunicorn workers
- Optimize database queries

## Support and Maintenance

### Regular Tasks
- [ ] Weekly: Check logs and system resources
- [ ] Monthly: Update system packages
- [ ] Quarterly: Review security configurations
- [ ] Annually: Renew domain and review architecture

### Monitoring Setup (Optional)
Consider implementing:
- AWS CloudWatch for system metrics
- Application performance monitoring (APM)
- Log aggregation service
- Uptime monitoring service

## Contact and Support

For deployment issues or questions:
1. Check application logs first
2. Review this documentation
3. Check the project's GitHub issues
4. Contact the development team

---

**Note**: This deployment script and guide are designed for production use. Always test in a staging environment first and ensure you have proper backups before deploying to production.
