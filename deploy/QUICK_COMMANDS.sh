#!/bin/bash
# Quick Reference Commands for EC2 Deployment
# Copy-paste these commands during deployment

echo "=== QUICK DEPLOYMENT COMMANDS REFERENCE ==="
echo ""
echo "1. SYSTEM UPDATE:"
echo "sudo apt update && sudo apt upgrade -y"
echo ""

echo "2. INSTALL ALL DEPENDENCIES:"
cat << 'EOF'
sudo apt install -y python3-pip python3-venv python3-dev build-essential \
  postgresql postgresql-contrib nginx uwsgi-plugin-python3 \
  certbot python3-certbot-nginx ufw git curl
EOF
echo ""

echo "3. CREATE APPLICATION USER:"
cat << 'EOF'
sudo useradd -m -s /bin/bash clinic
sudo usermod -aG www-data clinic
sudo mkdir -p /srv/clinic-platform /var/www/frontend /run/uwsgi
sudo chown -R clinic:www-data /srv/clinic-platform /var/www/frontend /run/uwsgi
EOF
echo ""

echo "4. SETUP DATABASE (run in psql):"
cat << 'EOF'
sudo -u postgres psql << SQL
CREATE DATABASE clinic_management;
CREATE USER clinic_app WITH PASSWORD 'YOUR_PASSWORD';
GRANT CONNECT ON DATABASE clinic_management TO clinic_app;
\c clinic_management
GRANT CREATE ON SCHEMA public TO clinic_app;
CREATE SCHEMA IF NOT EXISTS medical_appointment;
GRANT ALL ON SCHEMA medical_appointment TO clinic_app;
\q
SQL
EOF
echo ""

echo "5. GENERATE SECRET KEY:"
echo "python3 -c 'from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())'"
echo ""

echo "6. GET EC2 PUBLIC DNS:"
echo "curl http://169.254.169.254/latest/meta-data/public-hostname"
echo ""

echo "7. CLONE REPO:"
echo "cd /srv/clinic-platform"
echo "sudo -u clinic git clone YOUR_GITHUB_URL ."
echo ""

echo "8. SETUP PYTHON VENV:"
cat << 'EOF'
sudo -u clinic python3 -m venv /srv/clinic-platform/.venv
sudo -u clinic /srv/clinic-platform/.venv/bin/pip install --upgrade pip
sudo -u clinic /srv/clinic-platform/.venv/bin/pip install -r /srv/clinic-platform/requirements.txt
sudo -u clinic /srv/clinic-platform/.venv/bin/pip install uwsgi
EOF
echo ""

echo "9. CREATE ENVIRONMENT FILE:"
echo "sudo nano /etc/clinic-platform.env"
echo "(Paste content from .env.prod.example and update values)"
echo ""

echo "10. RUN MIGRATIONS:"
echo "sudo -u clinic bash -c 'source /etc/clinic-platform.env && /srv/clinic-platform/.venv/bin/python /srv/clinic-platform/manage.py migrate --settings=config.settings.prod'"
echo ""

echo "11. COLLECT STATIC FILES:"
echo "sudo -u clinic bash -c 'source /etc/clinic-platform.env && /srv/clinic-platform/.venv/bin/python /srv/clinic-platform/manage.py collectstatic --noinput --settings=config.settings.prod'"
echo ""

echo "12. GENERATE SSL CERTIFICATE:"
cat << 'EOF'
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
  -keyout /etc/ssl/private/clinic.key \
  -out /etc/ssl/certs/clinic.crt \
  -subj "/C=AU/ST=NSW/L=Sydney/O=USYD/CN=$(curl -s http://169.254.169.254/latest/meta-data/public-hostname)"
EOF
echo ""

echo "13. SETUP NGINX:"
cat << 'EOF'
sudo cp /srv/clinic-platform/deploy/nginx.conf.sample /etc/nginx/sites-available/clinic
sudo ln -s /etc/nginx/sites-available/clinic /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
EOF
echo ""

echo "14. SETUP SYSTEMD SERVICE:"
cat << 'EOF'
sudo cp /srv/clinic-platform/deploy/uwsgi.service /etc/systemd/system/uwsgi-clinic.service
sudo systemctl daemon-reload
sudo systemctl enable uwsgi-clinic.service
EOF
echo ""

echo "15. CONFIGURE FIREWALL:"
cat << 'EOF'
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw --force enable
sudo ufw status
EOF
echo ""

echo "16. START SERVICES:"
cat << 'EOF'
sudo systemctl start uwsgi-clinic
sudo systemctl status uwsgi-clinic
sudo systemctl restart nginx
sudo systemctl status nginx
EOF
echo ""

echo "17. TEST PERFORMANCE:"
cat << 'EOF'
sudo apt install -y apache2-utils
ab -n 10 -c 5 https://$(curl -s http://169.254.169.254/latest/meta-data/public-hostname)/api/ping
EOF
echo ""

echo "=== TROUBLESHOOTING COMMANDS ==="
echo ""
echo "Check uWSGI logs:"
echo "sudo journalctl -u uwsgi-clinic -n 50"
echo ""
echo "Check Nginx logs:"
echo "sudo tail -n 50 /var/log/nginx/error.log"
echo ""
echo "Restart services:"
echo "sudo systemctl restart uwsgi-clinic && sudo systemctl restart nginx"
echo ""
echo "Test database connection:"
echo "psql -h localhost -U clinic_app -d clinic_management"
echo ""

echo "=== SECURITY VERIFICATION ==="
echo ""
echo "1. Verify DEBUG is False:"
echo "grep DEBUG /srv/clinic-platform/config/settings/prod.py"
echo ""
echo "2. Test source code is not accessible:"
echo "curl -k https://\$(curl -s http://169.254.169.254/latest/meta-data/public-hostname)/config/settings/prod.py"
echo "(Should return 404)"
echo ""
echo "3. Verify HTTPS redirect:"
echo "curl -I http://\$(curl -s http://169.254.169.254/latest/meta-data/public-hostname)"
echo "(Should show 301 redirect to HTTPS)"
echo ""
