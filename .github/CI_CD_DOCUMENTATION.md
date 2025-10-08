# 🚀 CI/CD Pipeline Documentation

## Overview

This document provides comprehensive information about the CI/CD pipeline setup for the Psychology Booking System. The pipeline uses GitHub Actions to automate testing, security scanning, and deployment to AWS EC2 instances.

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Developer     │    │   GitHub        │    │   AWS EC2       │
│   Local Dev     │───▶│   Actions       │───▶│   Production    │
│                 │    │   Pipeline      │    │   Server        │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   Staging       │
                       │   Server        │
                       │   (Optional)    │
                       └─────────────────┘
```

## Pipeline Components

### 1. Main CI/CD Pipeline (`ci-cd-pipeline.yml`)

**Triggers:**
- Push to `main` branch → Production deployment
- Push to `develop` branch → Staging deployment
- Pull requests → Testing only

**Jobs:**
1. **Test & Code Quality** - Unit tests, linting, formatting
2. **Security Scanning** - Vulnerability checks, code security
3. **Deploy to Staging** - Automated staging deployment
4. **Deploy to Production** - Production deployment with approvals
5. **Notifications** - Team alerts on success/failure
6. **Post-deployment Tests** - Health checks and monitoring

### 2. Test & Code Quality Pipeline (`test-quality.yml`)

**Triggers:**
- All pushes and pull requests
- Multiple Python versions (3.10, 3.11, 3.12)

**Features:**
- Unit tests with coverage reporting
- Code formatting checks (Black, isort)
- Linting (flake8, pylint)
- Type checking (mypy)
- Security scanning (bandit, semgrep)
- Dependency analysis

### 3. Hotfix Pipeline (`hotfix-deployment.yml`)

**Triggers:**
- Push to `hotfix/*` branches
- Manual workflow dispatch for emergencies

**Features:**
- Emergency deployment with minimal testing
- Option to skip tests for critical fixes
- Automatic rollback capability
- Extended monitoring post-deployment
- Incident report generation

## Setup Instructions

### 1. Prerequisites

#### AWS EC2 Instance
- Ubuntu 20.04+ LTS
- Minimum: t3.medium (2 vCPU, 4GB RAM)
- Security groups: Allow ports 22, 80, 443
- Elastic IP or domain name

#### GitHub Repository
- Repository with admin access
- Secrets configuration capability
- Actions enabled

### 2. Server Preparation

Use the deployment helper script to prepare your server:

```bash
# Make script executable
chmod +x deploy_helper.sh

# Setup server for CI/CD
./deploy_helper.sh setup-server --host YOUR_SERVER_IP --user ubuntu

# Generate SSH keys for GitHub Actions
./deploy_helper.sh generate-keys
```

### 3. GitHub Secrets Configuration

Configure the following secrets in your GitHub repository:

#### Production Secrets
```
PRODUCTION_HOST=your-ec2-ip-or-domain
PRODUCTION_USER=ubuntu
PRODUCTION_SSH_KEY=your-private-ssh-key-content
PRODUCTION_PORT=22
```

#### Staging Secrets (Optional)
```
STAGING_HOST=staging-server-ip
STAGING_USER=ubuntu
STAGING_SSH_KEY=staging-ssh-key
STAGING_PORT=22
```

### 4. Environment Configuration

Create GitHub Environments:

1. **Production Environment**
   - Branch protection: `main` only
   - Required reviewers (recommended)
   - Deployment protection rules

2. **Staging Environment**
   - Branch protection: `develop` only
   - Auto-deployment enabled

## Deployment Process

### Normal Deployment Flow

1. **Feature Development**
   ```bash
   git checkout -b feature/new-feature
   # Make changes
   git commit -am "Add new feature"
   git push origin feature/new-feature
   # Create pull request to develop
   ```

2. **Staging Deployment**
   ```bash
   git checkout develop
   git merge feature/new-feature
   git push origin develop
   # Automatic staging deployment triggers
   ```

3. **Production Deployment**
   ```bash
   git checkout main
   git merge develop
   git push origin main
   # Production deployment triggers (with approvals)
   ```

### Emergency Hotfix Flow

1. **Create Hotfix Branch**
   ```bash
   git checkout -b hotfix/critical-fix main
   # Make urgent changes
   git commit -am "Fix critical issue"
   git push origin hotfix/critical-fix
   # Hotfix pipeline triggers automatically
   ```

2. **Manual Emergency Deployment**
   - Go to GitHub Actions
   - Select "Hotfix Deployment" workflow
   - Click "Run workflow"
   - Choose environment and options
   - Execute deployment

### Rollback Process

1. **Automatic Rollback**
   - If health checks fail, automatic rollback occurs
   - Previous backup is restored
   - Service is restarted

2. **Manual Rollback**
   ```bash
   # Using deployment helper
   ./deploy_helper.sh rollback --host YOUR_SERVER_IP --user ubuntu
   
   # Or using GitHub Actions
   # Run "Hotfix Deployment" workflow with rollback option
   ```

## Monitoring and Maintenance

### Health Monitoring

```bash
# Check application health
./deploy_helper.sh health-check --host yourdomain.com

# View application logs
./deploy_helper.sh logs --host YOUR_SERVER_IP --user ubuntu

# Create manual backup
./deploy_helper.sh backup --host YOUR_SERVER_IP --user ubuntu
```

### Pipeline Monitoring

1. **GitHub Actions Dashboard**
   - Monitor workflow runs
   - Check success/failure rates
   - Review deployment history

2. **Application Monitoring**
   - Health endpoint: `https://yourdomain.com/health`
   - Application logs: `/opt/psychology-booking/logs/`
   - System logs: `journalctl -u psychology-booking`

### Regular Maintenance

#### Daily
- [ ] Check pipeline status
- [ ] Monitor application health
- [ ] Review error logs

#### Weekly
- [ ] Review deployment metrics
- [ ] Check backup integrity
- [ ] Security scan reports

#### Monthly
- [ ] Update dependencies
- [ ] Review and rotate secrets
- [ ] Pipeline performance analysis

## Security Considerations

### SSH Key Management
- Use separate keys for CI/CD
- Rotate keys regularly (quarterly)
- Use Ed25519 keys for better security
- Store private keys securely in GitHub Secrets

### Server Security
- Keep system updated
- Use fail2ban for SSH protection
- Configure firewall rules
- Monitor access logs

### Pipeline Security
- Environment-specific secrets
- Branch protection rules
- Required approvals for production
- Security scanning in pipeline

## Troubleshooting

### Common Issues

#### 1. SSH Connection Failed
```bash
# Test SSH connection
./deploy_helper.sh test-connection --host YOUR_SERVER --key ~/.ssh/github_actions

# Check SSH key permissions
chmod 600 ~/.ssh/github_actions
chmod 644 ~/.ssh/github_actions.pub
```

#### 2. Deployment Failed
```bash
# Check service status
sudo systemctl status psychology-booking

# Check application logs
sudo journalctl -u psychology-booking -n 50

# Check disk space
df -h
```

#### 3. Health Check Failed
```bash
# Test health endpoint manually
curl -v https://yourdomain.com/health

# Check nginx configuration
sudo nginx -t
sudo systemctl status nginx
```

#### 4. Permission Issues
```bash
# Fix application directory ownership
sudo chown -R psychology:psychology /opt/psychology-booking/

# Fix environment file permissions
sudo chmod 600 /opt/psychology-booking/.env
```

### Emergency Procedures

#### Application Down
1. Check service status: `systemctl status psychology-booking`
2. Check logs: `journalctl -u psychology-booking -f`
3. Restart service: `systemctl restart psychology-booking`
4. If persistent, rollback: `./deploy_helper.sh rollback --host SERVER`

#### Database Issues
1. Check Supabase connection
2. Verify environment variables
3. Check network connectivity
4. Review application logs

#### SSL Certificate Issues
1. Check certificate expiry: `certbot certificates`
2. Renew if needed: `certbot renew`
3. Restart nginx: `systemctl reload nginx`

## Performance Optimization

### Pipeline Performance
- Use dependency caching
- Parallel job execution
- Optimized Docker images (if using containers)
- Artifact reuse across jobs

### Application Performance
- Gunicorn worker tuning
- Nginx optimization
- Database query optimization
- Caching implementation

### Server Performance
- Instance type optimization
- Auto-scaling groups
- Load balancer configuration
- CDN integration

## Advanced Features

### Multi-Environment Setup
```yaml
# Additional environments
environments:
  - development
  - testing  
  - staging
  - production
```

### Blue-Green Deployment
- Zero-downtime deployments
- Traffic switching
- Quick rollback capability

### Database Migrations
```bash
# Add to deployment pipeline
- name: Run Database Migrations
  run: |
    cd /opt/psychology-booking/app
    sudo -u psychology /opt/psychology-booking/venv/bin/python src/migrations.py
```

### Notifications
- Slack integration
- Email notifications
- Discord webhooks
- Custom notification services

## Best Practices

### Code Quality
- Maintain test coverage > 80%
- Follow PEP 8 style guidelines
- Use type hints
- Regular security updates

### Deployment Safety
- Always test in staging first
- Use feature flags for risky changes
- Maintain rollback capability
- Monitor post-deployment

### Security
- Regular dependency updates
- Security scanning in pipeline
- Secrets rotation
- Access logging

### Monitoring
- Application performance monitoring
- Error tracking
- Uptime monitoring
- Resource utilization tracking

## Support and Documentation

### Resources
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [AWS EC2 Documentation](https://docs.aws.amazon.com/ec2/)
- [Flask Deployment Guide](https://flask.palletsprojects.com/en/2.3.x/deploying/)

### Getting Help
1. Check pipeline logs in GitHub Actions
2. Review server logs using helper script
3. Consult troubleshooting section
4. Contact development team

---

**Last Updated:** $(date)
**Version:** 1.0
**Maintainer:** Development Team