# 🔐 GitHub Secrets Configuration Guide

## Overview
This guide will help you configure the necessary secrets for your CI/CD pipeline to work with your AWS EC2 deployment.

## Required Secrets

### 1. Production Server Secrets
Navigate to your GitHub repository → Settings → Secrets and variables → Actions

Add the following secrets:

#### Production Environment
```
PRODUCTION_HOST=your-ec2-public-ip-or-domain
PRODUCTION_USER=ubuntu
PRODUCTION_SSH_KEY=your-private-ssh-key-content
PRODUCTION_PORT=22
```

#### Staging Environment (Optional)
```
STAGING_HOST=your-staging-server-ip-or-domain
STAGING_USER=ubuntu
STAGING_SSH_KEY=your-staging-ssh-key
STAGING_PORT=22
```

### 2. GitHub Token (for releases)
```
GITHUB_TOKEN=automatically-provided-by-github
```

## Step-by-Step Setup

### Step 1: SSH Key Configuration

1. **Generate SSH Key Pair** (if you don't have one):
   ```bash
   ssh-keygen -t ed25519 -C "github-actions@yourdomain.com" -f ~/.ssh/github_actions
   ```

2. **Copy Public Key to Server**:
   ```bash
   ssh-copy-id -i ~/.ssh/github_actions.pub ubuntu@your-server-ip
   ```

3. **Add Private Key to GitHub Secrets**:
   - Copy the content of your private key:
     ```bash
     cat ~/.ssh/github_actions
     ```
   - Go to GitHub → Repository → Settings → Secrets → New repository secret
   - Name: `PRODUCTION_SSH_KEY`
   - Value: Paste the entire private key content (including `-----BEGIN` and `-----END` lines)

### Step 2: Server Information

1. **PRODUCTION_HOST**:
   - Your EC2 instance's public IP or domain name
   - Example: `13.234.56.78` or `yourdomain.com`

2. **PRODUCTION_USER**:
   - Usually `ubuntu` for Ubuntu instances
   - Could be `ec2-user` for Amazon Linux

3. **PRODUCTION_PORT**:
   - Usually `22` (default SSH port)
   - Use your custom port if you've changed it

### Step 3: Environment Configuration

Create environment-specific configurations:

#### Production Environment
1. Go to Repository → Settings → Environments
2. Click "New environment"
3. Name: `production`
4. Add protection rules:
   - ✅ Required reviewers (optional)
   - ✅ Wait timer (optional)
   - ✅ Deployment branches: `main` only

#### Staging Environment (Optional)
1. Create another environment named `staging`
2. Configure for `develop` branch deployments

## Test SSH Connection

Before running the pipeline, test your SSH connection:

```bash
# Test from your local machine
ssh -i ~/.ssh/github_actions ubuntu@your-server-ip

# Test key authentication
ssh -i ~/.ssh/github_actions -o BatchMode=yes ubuntu@your-server-ip echo "Connection successful"
```

## Server Preparation

Make sure your server is prepared for automated deployments:

### 1. Server Directory Structure
```bash
sudo mkdir -p /opt/psychology-booking/{app,venv,logs,backups}
sudo chown -R psychology:psychology /opt/psychology-booking/
```

### 2. Git Configuration (if using git pull)
```bash
# On your server as the psychology user
sudo -u psychology git config --global user.name "GitHub Actions"
sudo -u psychology git config --global user.email "actions@github.com"

# Clone your repository
sudo -u psychology git clone https://github.com/dipesh4edutopia/Payments.git /opt/psychology-booking/app
```

### 3. Environment File
Make sure `.env` file exists and has correct permissions:
```bash
sudo touch /opt/psychology-booking/.env
sudo chown psychology:psychology /opt/psychology-booking/.env
sudo chmod 600 /opt/psychology-booking/.env
```

### 4. Service Configuration
Ensure your systemd service is properly configured:
```bash
# Check if service file exists
ls -la /etc/systemd/system/psychology-booking.service

# Reload systemd if you made changes
sudo systemctl daemon-reload
```

## Security Best Practices

### 1. SSH Key Security
- Use separate SSH keys for GitHub Actions
- Regularly rotate SSH keys
- Use Ed25519 keys for better security
- Never share private keys

### 2. Server Security
- Use non-standard SSH ports if possible
- Enable fail2ban for SSH protection
- Keep server updated
- Use firewall rules

### 3. Secrets Management
- Never commit secrets to repository
- Use GitHub Secrets for sensitive data
- Regularly audit and rotate secrets
- Use environment-specific secrets

## Troubleshooting

### Common Issues

1. **SSH Connection Failed**:
   ```bash
   # Test SSH key
   ssh -i ~/.ssh/github_actions -vvv ubuntu@your-server-ip
   
   # Check server SSH logs
   sudo tail -f /var/log/auth.log
   ```

2. **Permission Denied**:
   ```bash
   # Check SSH key permissions
   chmod 600 ~/.ssh/github_actions
   chmod 644 ~/.ssh/github_actions.pub
   
   # Check server authorized_keys
   ls -la ~/.ssh/authorized_keys
   ```

3. **Service Start Failed**:
   ```bash
   # Check service status
   sudo systemctl status psychology-booking
   
   # Check logs
   sudo journalctl -u psychology-booking -f
   ```

4. **Deployment Path Issues**:
   ```bash
   # Verify paths exist
   ls -la /opt/psychology-booking/
   
   # Check ownership
   ls -la /opt/psychology-booking/ | grep psychology
   ```

## Testing the Pipeline

### 1. Test with Feature Branch
```bash
git checkout -b test-pipeline
git push origin test-pipeline
# Check if tests run
```

### 2. Test Staging Deployment
```bash
git checkout develop
# Make a small change
git commit -am "Test staging deployment"
git push origin develop
# Check if staging deployment works
```

### 3. Test Production Deployment
```bash
git checkout main
git merge develop
git push origin main
# Check if production deployment works
```

## Monitoring and Alerts

### 1. GitHub Actions Monitoring
- Check Actions tab for pipeline status
- Set up email notifications for failed deployments
- Monitor deployment frequency and success rate

### 2. Server Monitoring
```bash
# Check application logs
sudo tail -f /opt/psychology-booking/logs/error.log

# Check system resources
htop
df -h
```

### 3. Health Checks
```bash
# Test application health
curl https://yourdomain.com/health

# Check SSL certificate
curl -I https://yourdomain.com
```

## Maintenance

### Regular Tasks
- [ ] Weekly: Review deployment logs
- [ ] Monthly: Update SSH keys
- [ ] Quarterly: Review and update secrets
- [ ] Annually: Full pipeline audit

### Backup Strategy
- Automated backups before each deployment
- Keep last 10 deployment backups
- Regular database backups (if applicable)
- Configuration backups

---

## Quick Setup Checklist

1. [ ] Generate SSH key pair
2. [ ] Add public key to server
3. [ ] Add private key to GitHub Secrets
4. [ ] Configure PRODUCTION_HOST secret
5. [ ] Configure PRODUCTION_USER secret
6. [ ] Test SSH connection
7. [ ] Prepare server directory structure
8. [ ] Test pipeline with feature branch
9. [ ] Test staging deployment
10. [ ] Test production deployment

Once all steps are completed, your CI/CD pipeline will be ready for automated deployments! 🚀