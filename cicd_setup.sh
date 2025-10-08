#!/bin/bash

# Simple CI/CD Setup for Automatic Deployment
# This script sets up automatic deployment when you push to main branch

set -e

echo "🚀 Setting up automatic deployment from GitHub..."

# Create simple deployment script
echo "📝 Creating deployment script..."
cat > ~/deploy.sh << 'EOF'
#!/bin/bash

# Simple Auto Deployment Script
set -e

echo "🚀 Starting automatic deployment..."

# Go to app directory
cd ~/Payments

# Pull latest changes from main branch
echo "📥 Pulling latest changes..."
git pull origin main

# Install/update dependencies if needed
if [ -f "requirements.txt" ]; then
    echo "📦 Installing dependencies..."
    if [ -d "venv" ]; then
        source venv/bin/activate
        pip install -r requirements.txt
        deactivate
    else
        pip3 install -r requirements.txt
    fi
fi

# Restart application
echo "🔄 Restarting application..."
if pgrep -f "python.*src.*index" > /dev/null; then
    pkill -f "python.*src.*index"
    sleep 2
fi

# Start application
mkdir -p logs
if [ -d "venv" ]; then
    nohup venv/bin/python src/index.py > logs/app.log 2>&1 &
else
    nohup python3 src/index.py > logs/app.log 2>&1 &
fi

echo "✅ Deployment completed successfully!"
EOF

chmod +x ~/deploy.sh

echo "✅ Deployment script created!"
echo
echo "� Now setting up SSH keys for GitHub Actions..."

# Generate SSH keys for GitHub Actions
if [ ! -f ~/.ssh/github_actions ]; then
    ssh-keygen -t ed25519 -C 'github-actions' -f ~/.ssh/github_actions -N ''
    echo "� SSH keys generated!"
else
    echo "� SSH keys already exist!"
fi

# Add public key to authorized_keys
cat ~/.ssh/github_actions.pub >> ~/.ssh/authorized_keys
echo "🔐 Public key added to authorized_keys!"

echo
echo "🎉 Setup completed! Here's what you need to do:"
echo
echo "1. 📋 Copy this PRIVATE key and add it to GitHub Secrets as 'PRODUCTION_SSH_KEY':"
echo "----------------------------------------"
cat ~/.ssh/github_actions
echo "----------------------------------------"
echo
echo "2. 🌐 Add these GitHub Secrets in your repository:"
echo "   PRODUCTION_HOST: $(curl -s ifconfig.me 2>/dev/null || echo 'YOUR_SERVER_IP')"
echo "   PRODUCTION_USER: ubuntu"
echo "   PRODUCTION_SSH_KEY: (the private key above)"
echo "   PRODUCTION_PORT: 22"
echo
echo "3. 🧪 Test deployment manually:"
echo "   ~/deploy.sh"
echo
echo "✅ Now whenever you push to main branch, it will automatically deploy!"