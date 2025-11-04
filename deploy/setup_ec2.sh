#!/bin/bash
# AWS EC2 Setup Script for Dental Appointment System
# Run this on your EC2 instance after connecting via SSH

set -e  # Exit on any error

echo "================================"
echo "EC2 Deployment Setup Script"
echo "================================"
echo ""

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Check if running as ubuntu user
if [ "$USER" != "ubuntu" ]; then
    echo -e "${RED}Error: This script should be run as the ubuntu user${NC}"
    exit 1
fi

echo -e "${YELLOW}This script will set up your EC2 instance for Django deployment.${NC}"
echo "It will:"
echo "  1. Update system packages"
echo "  2. Install Python, PostgreSQL, Nginx, etc."
echo "  3. Create application user and directories"
echo "  4. Configure firewall"
echo ""
read -p "Continue? (y/n) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    exit 1
fi

# Step 1: Update system
echo ""
echo -e "${GREEN}[1/6] Updating system packages...${NC}"
sudo apt update
sudo apt upgrade -y

# Step 2: Install dependencies
echo ""
echo -e "${GREEN}[2/6] Installing dependencies...${NC}"
sudo apt install -y \
    python3-pip \
    python3-venv \
    python3-dev \
    build-essential \
    postgresql \
    postgresql-contrib \
    nginx \
    uwsgi-plugin-python3 \
    certbot \
    python3-certbot-nginx \
    ufw \
    git \
    curl \
    apache2-utils

echo -e "${GREEN}✓ All dependencies installed${NC}"

# Step 3: Create application user
echo ""
echo -e "${GREEN}[3/6] Creating application user and directories...${NC}"

# Create clinic user if it doesn't exist
if ! id "clinic" &>/dev/null; then
    sudo useradd -m -s /bin/bash clinic
    sudo usermod -aG www-data clinic
    echo -e "${GREEN}✓ Created clinic user${NC}"
else
    echo -e "${YELLOW}⚠ clinic user already exists${NC}"
fi

# Create directories
sudo mkdir -p /srv/clinic-platform
sudo mkdir -p /var/www/frontend
sudo mkdir -p /run/uwsgi
sudo chown -R clinic:www-data /srv/clinic-platform
sudo chown -R clinic:www-data /var/www/frontend
sudo chown -R clinic:www-data /run/uwsgi

echo -e "${GREEN}✓ Directories created${NC}"

# Step 4: Configure PostgreSQL
echo ""
echo -e "${GREEN}[4/6] PostgreSQL setup...${NC}"
echo -e "${YELLOW}You need to set a database password manually.${NC}"
echo ""
read -p "Enter password for database user 'clinic_app': " -s DB_PASSWORD
echo ""
read -p "Confirm password: " -s DB_PASSWORD_CONFIRM
echo ""

if [ "$DB_PASSWORD" != "$DB_PASSWORD_CONFIRM" ]; then
    echo -e "${RED}Error: Passwords don't match${NC}"
    exit 1
fi

# Create database and user
sudo -u postgres psql << EOF
-- Drop if exists (for clean reinstall)
DROP DATABASE IF EXISTS clinic_management;
DROP USER IF EXISTS clinic_app;

-- Create database
CREATE DATABASE clinic_management;

-- Create user
CREATE USER clinic_app WITH PASSWORD '$DB_PASSWORD';

-- Grant permissions
GRANT CONNECT ON DATABASE clinic_management TO clinic_app;

-- Connect to database
\c clinic_management

-- Grant schema permissions
GRANT USAGE ON SCHEMA public TO clinic_app;
GRANT CREATE ON SCHEMA public TO clinic_app;

-- Create medical_appointment schema
CREATE SCHEMA IF NOT EXISTS medical_appointment;
GRANT ALL ON SCHEMA medical_appointment TO clinic_app;
EOF

echo -e "${GREEN}✓ PostgreSQL database and user created${NC}"

# Step 5: Configure firewall
echo ""
echo -e "${GREEN}[5/6] Configuring firewall...${NC}"
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
echo "y" | sudo ufw enable

echo -e "${GREEN}✓ Firewall configured${NC}"

# Step 6: Get EC2 metadata
echo ""
echo -e "${GREEN}[6/6] Gathering EC2 metadata...${NC}"
EC2_DNS=$(curl -s http://169.254.169.254/latest/meta-data/public-hostname)
EC2_IP=$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4)

echo ""
echo -e "${GREEN}================================${NC}"
echo -e "${GREEN}Setup Complete!${NC}"
echo -e "${GREEN}================================${NC}"
echo ""
echo "EC2 Public DNS: $EC2_DNS"
echo "EC2 Public IP: $EC2_IP"
echo ""
echo -e "${YELLOW}Next Steps:${NC}"
echo ""
echo "1. Clone your repository:"
echo "   cd /srv/clinic-platform"
echo "   sudo -u clinic git clone YOUR_GITHUB_URL ."
echo ""
echo "2. Generate Django SECRET_KEY:"
echo "   python3 -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'"
echo ""
echo "3. Create environment file:"
echo "   sudo nano /etc/clinic-platform.env"
echo ""
echo "   Use this template:"
echo "   ---"
echo "   DJANGO_SETTINGS_MODULE=config.settings.prod"
echo "   SECRET_KEY=<paste generated key>"
echo "   ALLOWED_HOSTS=$EC2_DNS"
echo "   CSRF_TRUSTED_ORIGINS=https://$EC2_DNS"
echo "   DB_NAME=clinic_management"
echo "   DB_USER=clinic_app"
echo "   DB_PASSWORD=$DB_PASSWORD"
echo "   DB_HOST=127.0.0.1"
echo "   DB_PORT=5432"
echo "   SECURE_HSTS_SECONDS=31536000"
echo "   ---"
echo ""
echo "4. Set file permissions:"
echo "   sudo chown root:clinic /etc/clinic-platform.env"
echo "   sudo chmod 640 /etc/clinic-platform.env"
echo ""
echo "5. Continue with DEPLOYMENT_GUIDE.md"
echo ""
echo -e "${YELLOW}Database credentials saved. Keep them secure!${NC}"
echo "Database user: clinic_app"
echo "Database password: [hidden]"
echo ""
echo "Test database connection:"
echo "  psql -h localhost -U clinic_app -d clinic_management"
echo ""
