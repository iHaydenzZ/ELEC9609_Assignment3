# AWS EC2 Deployment Guide for Dental Appointment System
## ELEC3609/9609 Assignment 3

**⚠️ IMPORTANT:** Follow this guide step-by-step. Do NOT skip steps.

---

## Pre-Deployment Checklist (Do on Local Machine)

### 1. Build React Frontend
```bash
cd frontend
npm install
npm run build
# This creates frontend/build/ directory
```

### 2. Test Production Settings Locally
```bash
python manage.py check --deploy --settings=config.settings.prod
```

---

## Part 1: AWS EC2 Instance Setup

### Step 1: Launch EC2 Instance
1. Go to AWS Academy Learner Lab
2. Start Lab and click "AWS Console"
3. Navigate to EC2 → Launch Instance
4. Configure:
   - **Name:** clinic-platform-deployment
   - **AMI:** Ubuntu Server 22.04 LTS
   - **Instance type:** t2.micro (or t3.micro)
   - **Storage:** 16 GB (need more than 8GB for PostgreSQL)

### Step 2: Create Key Pair
1. Click "Create new key pair"
2. **Name:** clinic-key (or your choice)
3. **Type:** RSA
4. **Format:** .pem
5. Download and save securely
6. **Set permissions:**
   ```bash
   # On Mac/Linux
   chmod 400 clinic-key.pem

   # On Windows: Right-click → Properties → Security → Advanced
   # Remove all users except yourself and SYSTEM
   ```

### Step 3: Configure Security Group
1. **SSH (22):** Your IP only (get from https://whatismyip.com)
2. **HTTP (80):** 0.0.0.0/0 (anywhere)
3. **HTTPS (443):** 0.0.0.0/0 (anywhere)

### Step 4: Launch Instance
Click "Launch Instance" and wait for status to become "Running"

### Step 5: Connect to Instance
```bash
# Your EC2 connection command:
ssh -i "temp_files/clinic-key.pem" ubuntu@3.91.39.42

# Or using DNS:
ssh -i "temp_files/clinic-key.pem" ubuntu@ec2-3-91-39-42.compute-1.amazonaws.com
```

**⚠️ CRITICAL:** Do NOT upload your .pem file to the EC2 server (Security Requirement #11)

---

## Part 2: System Setup on EC2

### Step 1: Update System
```bash
sudo apt update
sudo apt upgrade -y
```

### Step 2: Install Dependencies
```bash
# Python and build tools
sudo apt install -y python3-pip python3-venv python3-dev build-essential

# PostgreSQL 15
sudo apt install -y postgresql postgresql-contrib

# Nginx
sudo apt install -y nginx

# uWSGI plugin
sudo apt install -y uwsgi-plugin-python3

# SSL certificate tool
sudo apt install -y certbot python3-certbot-nginx

# Firewall
sudo apt install -y ufw

# Additional tools
sudo apt install -y git curl
```

---

## Part 3: Create Application User

```bash
# Create clinic user (used by uWSGI)
sudo useradd -m -s /bin/bash clinic
sudo usermod -aG www-data clinic

# Create application directory
sudo mkdir -p /srv/clinic-platform
sudo chown -R clinic:www-data /srv/clinic-platform

# Create frontend directory
sudo mkdir -p /var/www/frontend
sudo chown -R clinic:www-data /var/www/frontend

# Create uWSGI socket directory
sudo mkdir -p /run/uwsgi
sudo chown -R clinic:www-data /run/uwsgi
```

---

## Part 4: PostgreSQL Database Setup

### Step 1: Create Database and User
```bash
# Switch to postgres user
sudo -u postgres psql

# In PostgreSQL prompt, run:
```

```sql
-- Create database
CREATE DATABASE clinic_management;

-- Create non-root user (Security Requirement #2)
CREATE USER clinic_app WITH PASSWORD 'YOUR_STRONG_PASSWORD_HERE';

-- Grant necessary permissions (limited, not superuser)
GRANT CONNECT ON DATABASE clinic_management TO clinic_app;
GRANT USAGE ON SCHEMA public TO clinic_app;

-- Switch to clinic_management database
\c clinic_management

-- Grant permissions on public schema
GRANT CREATE ON SCHEMA public TO clinic_app;

-- Exit
\q
```

### Step 2: Create medical_appointment Schema
```bash
# Copy the init.sql content (you'll need to upload it)
# For now, you can manually connect and run:
sudo -u postgres psql -d clinic_management -c "CREATE SCHEMA IF NOT EXISTS medical_appointment;"
sudo -u postgres psql -d clinic_management -c "GRANT ALL ON SCHEMA medical_appointment TO clinic_app;"
```

### Step 3: Verify Database Connection
```bash
# Test connection with psql (required for marker access)
psql -h localhost -U clinic_app -d clinic_management
# Enter password when prompted
# Type \q to exit
```

**📝 Note:** Save your database password securely. You'll need it for the .env file.

---

## Part 5: Clone and Setup Application

### Step 1: Clone Repository
```bash
cd /srv/clinic-platform
sudo -u clinic git clone https://github.sydney.edu.au/2025S2-INTERNET-SOFTWARE-PLATFORM/Thu-13-16-06.git .
# Or use the GitHub URL from your repository
```

### Step 2: Setup Python Virtual Environment
```bash
sudo -u clinic python3 -m venv /srv/clinic-platform/.venv
sudo -u clinic /srv/clinic-platform/.venv/bin/pip install --upgrade pip
sudo -u clinic /srv/clinic-platform/.venv/bin/pip install -r /srv/clinic-platform/requirements.txt
sudo -u clinic /srv/clinic-platform/.venv/bin/pip install uwsgi
```

---

## Part 6: Environment Configuration

### Step 1: Generate SECRET_KEY
```bash
# Generate a strong secret key
/srv/clinic-platform/.venv/bin/python3 -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'
```
**Copy the output - you'll need it below**

### Step 2: Get EC2 Public DNS
```bash
# Run this to get your public DNS:
curl http://169.254.169.254/latest/meta-data/public-hostname
```
**Copy the output - looks like: ec2-XX-XX-XX-XX.compute-1.amazonaws.com**

### Step 3: Create Production Environment File
```bash
sudo nano /etc/clinic-platform.env
```

**Paste this content (REPLACE the values in ALL CAPS):**
```bash
# Django settings
DJANGO_SETTINGS_MODULE=config.settings.prod
SECRET_KEY=z99!=ezxehgdq!0+wh7o6vv3)o390**(3j1w#to##ek13cy*l3

# Your EC2 public IP and DNS
ALLOWED_HOSTS=3.91.39.42,ec2-3-91-39-42.compute-1.amazonaws.com
CSRF_TRUSTED_ORIGINS=https://3.91.39.42,https://ec2-3-91-39-42.compute-1.amazonaws.com

# Database (use the password you set earlier)
DB_NAME=clinic_management
DB_USER=clinic_app
DB_PASSWORD=postgres
DB_HOST=127.0.0.1
DB_PORT=5432

# Security
SECURE_HSTS_SECONDS=31536000
```

**Save and exit:** Ctrl+X, then Y, then Enter

### Step 4: Secure Environment File
```bash
sudo chown root:clinic /etc/clinic-platform.env
sudo chmod 640 /etc/clinic-platform.env
```

---

## Part 7: Database Migration

```bash
# Source the environment file and run migrations
sudo -u clinic bash -c 'source /etc/clinic-platform.env && /srv/clinic-platform/.venv/bin/python /srv/clinic-platform/manage.py migrate --settings=config.settings.prod'
```

### Optional: Load Sample Data
```bash
sudo -u clinic bash -c 'source /etc/clinic-platform.env && /srv/clinic-platform/.venv/bin/python /srv/clinic-platform/manage.py loaddata /srv/clinic-platform/sample_data.json --settings=config.settings.prod'
```

---

## Part 8: Frontend Deployment

### Step 1: Upload Frontend Build

**On your LOCAL machine** (not EC2), run these commands:

```bash
# Navigate to project directory
cd "/Users/xitong/Local Document/ELEC9609/Assigenment 2/Thu-13-16-06"

# Verify build exists
ls -la frontend/build/

# Create temp directory on EC2
ssh -i "temp_files/clinic-key.pem" ubuntu@3.91.39.42 "mkdir -p /tmp/frontend"

# Upload React build to EC2
scp -i "temp_files/clinic-key.pem" -r frontend/build/* ubuntu@3.91.39.42:/tmp/frontend/
```

**On EC2** (in your SSH session), move files to production location:

```bash
# Move files to /var/www/frontend
sudo mkdir -p /var/www/frontend
sudo mv /tmp/frontend/* /var/www/frontend/

# Set correct ownership
sudo chown -R clinic:www-data /var/www/frontend

# Verify files
ls -la /var/www/frontend/
```

**Alternative: Single command (on LOCAL machine):**
```bash
cd "/Users/xitong/Local Document/ELEC9609/Assigenment 2/Thu-13-16-06" && \
scp -i "temp_files/clinic-key.pem" -r frontend/build/* ubuntu@3.91.39.42:/tmp/frontend/ && \
ssh -i "temp_files/clinic-key.pem" ubuntu@3.91.39.42 "sudo mkdir -p /var/www/frontend && sudo mv /tmp/frontend/* /var/www/frontend/ && sudo chown -R clinic:www-data /var/www/frontend && ls -la /var/www/frontend/"
```

---

## Part 9: Static Files Collection

```bash
sudo -u clinic bash -c 'source /etc/clinic-platform.env && /srv/clinic-platform/.venv/bin/python /srv/clinic-platform/manage.py collectstatic --noinput --settings=config.settings.prod'
```

---

## Part 10: Configure uWSGI

The uwsgi.ini file is already configured. Just verify paths:
```bash
cat /srv/clinic-platform/deploy/uwsgi.ini
```

Install systemd service:
```bash
sudo cp /srv/clinic-platform/deploy/uwsgi.service /etc/systemd/system/uwsgi-clinic.service
sudo systemctl daemon-reload
sudo systemctl enable uwsgi-clinic.service
```

**Don't start it yet** - we need Nginx configured first.

---

## Part 11: Configure Nginx

### Step 1: Create Nginx Configuration
```bash
sudo cp /srv/clinic-platform/deploy/nginx.conf.sample /etc/nginx/sites-available/clinic
```

### Step 2: Generate Self-Signed SSL Certificate (Temporary)
```bash
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /etc/ssl/private/clinic.key \
  -out /etc/ssl/certs/clinic.crt \
  -subj "/C=AU/ST=NSW/L=Sydney/O=USYD/CN=$(curl -s http://169.254.169.254/latest/meta-data/public-hostname)"
```

### Step 3: Enable Site
```bash
sudo ln -s /etc/nginx/sites-available/clinic /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
```

### Step 4: Test Nginx Configuration
```bash
sudo nginx -t
```
**Should output:** "syntax is ok" and "test is successful"

---

## Part 12: Configure Firewall

```bash
# Allow SSH, HTTP, HTTPS
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Enable firewall
sudo ufw --force enable

# Check status
sudo ufw status
```

---

## Part 13: Start Services

```bash
# Start uWSGI
sudo systemctl start uwsgi-clinic

# Check status
sudo systemctl status uwsgi-clinic

# Start Nginx
sudo systemctl restart nginx

# Check status
sudo systemctl status nginx
```

---

## Part 14: Verify Deployment

### Test in Browser:
1. Go to: `http://3.91.39.42` or `http://ec2-3-91-39-42.compute-1.amazonaws.com` (should redirect to HTTPS)
2. Go to: `https://3.91.39.42` or `https://ec2-3-91-39-42.compute-1.amazonaws.com` (accept self-signed certificate warning)
3. Test React app: `https://ec2-3-91-39-42.compute-1.amazonaws.com/app/`
4. Test API: `https://ec2-3-91-39-42.compute-1.amazonaws.com/api/ping`

### Check Logs if Issues:
```bash
# uWSGI logs
sudo journalctl -u uwsgi-clinic -n 50

# Nginx error logs
sudo tail -f /var/log/nginx/error.log

# Nginx access logs
sudo tail -f /var/log/nginx/access.log
```

---

## Part 15: Optional - Get Real SSL Certificate

If you have a domain name, use Let's Encrypt:
```bash
sudo certbot --nginx -d your-domain.com
```

Otherwise, the self-signed certificate meets Assignment 3 requirements.

---

## Part 16: Security Checklist

- [ ] DEBUG=False verified (check settings)
- [ ] Strong admin password set
- [ ] Non-root database user (clinic_app)
- [ ] HTTPS enabled
- [ ] Firewall configured (ports 22, 80, 443 only)
- [ ] SSH key-only access (no password login)
- [ ] .pem file NOT on server
- [ ] Database passwords not in command history
- [ ] Source code not accessible via browser (test: https://ec2-3-91-39-42.compute-1.amazonaws.com/config/settings/prod.py should give 404)

---

## Part 17: Performance Testing

Test 5 concurrent users:
```bash
# Install Apache Bench
sudo apt install -y apache2-utils

# Test with 10 requests, 5 concurrent
ab -n 10 -c 5 https://ec2-3-91-39-42.compute-1.amazonaws.com/api/ping

# Alternative: Test with IP
ab -n 10 -c 5 https://3.91.39.42/api/ping
```

---

## Part 18: Documentation for Report

Take screenshots of:
1. `sudo systemctl status uwsgi-clinic`
2. `sudo systemctl status nginx`
3. `sudo nginx -t` output
4. `sudo ufw status` output
5. Browser showing your working application
6. Load test results
7. psql connection showing you can access database

---

## Troubleshooting

### Application Not Loading:
```bash
# Check if services are running
sudo systemctl status uwsgi-clinic
sudo systemctl status nginx

# Check logs
sudo journalctl -u uwsgi-clinic -n 100
sudo tail -n 100 /var/log/nginx/error.log
```

### Database Connection Error:
```bash
# Test database connection
psql -h localhost -U clinic_app -d clinic_management

# Check PostgreSQL is running
sudo systemctl status postgresql
```

### Static Files Not Loading:
```bash
# Verify static files were collected
ls -la /srv/clinic-platform/staticfiles/

# Check nginx has read permissions
sudo namei -l /srv/clinic-platform/staticfiles/
```

### Permission Errors:
```bash
# Fix ownership
sudo chown -R clinic:www-data /srv/clinic-platform
sudo chown -R clinic:www-data /var/www/frontend
sudo chown -R clinic:www-data /run/uwsgi
```

---

## Common Commands Reference

```bash
# Restart services
sudo systemctl restart uwsgi-clinic
sudo systemctl restart nginx

# View logs
sudo journalctl -u uwsgi-clinic -f  # Follow uWSGI logs
sudo tail -f /var/log/nginx/error.log  # Follow Nginx errors

# Check if services auto-start on boot
sudo systemctl is-enabled uwsgi-clinic
sudo systemctl is-enabled nginx

# Pull latest code changes
cd /srv/clinic-platform
sudo -u clinic git pull
sudo systemctl restart uwsgi-clinic
```

---

## Cost Management

- **t2.micro:** ~$0.0116/hour = ~$0.28/day
- **Stop instance** when not actively testing
- **Terminate** after assignment submission to avoid charges

---

## Assignment Submission

1. Complete deployment following this guide
2. Test all functionality
3. Take required screenshots
4. Write deployment report using Canvas template
5. Submit report to Canvas before deadline
6. Ensure application is running for in-lab marking in Week 13

---

**Good luck with your deployment! 🚀**

**Note:** Keep this EC2 instance running until after your Week 13 lab marking session.
