# AWS EC2 Deployment Checklist
## Assignment 3 - ELEC3609/9609

**Student Name:** _________________
**Student ID:** _________________
**EC2 Public DNS:** _________________
**Deployment Date:** _________________

---

## Part 1: Deployment Tasks (6%)

### First-Tier Tasks (Essential)

- [ ] **Deploy project on AWS EC2 Linux instance (Ubuntu)**
  - Instance type: _________________ (e.g., t2.micro)
  - Instance ID: _________________
  - Screenshot: ☐ Taken

- [ ] **Allow traffic on ports 22, 80, 443**
  - Security group configured: ☐
  - SSH restricted to specific IP: ☐
  - Screenshot of security group: ☐ Taken

- [ ] **Configure Nginx as reverse proxy**
  - Nginx installed: ☐
  - Configuration file created: ☐
  - `sudo nginx -t` passes: ☐
  - Screenshot: ☐ Taken

- [ ] **Use uWSGI to run Django application**
  - uWSGI installed: ☐
  - uwsgi.ini configured: ☐
  - uWSGI running: ☐
  - Screenshot of `systemctl status uwsgi-clinic`: ☐ Taken

- [ ] **Ensure all static files load correctly**
  - Static files collected: ☐
  - CSS loads in browser: ☐
  - JavaScript loads: ☐
  - Images load: ☐
  - Screenshot: ☐ Taken

- [ ] **Verify all functionalities work**
  - User registration works: ☐
  - User login works: ☐
  - Patient can book appointments: ☐
  - Doctor can set availability: ☐
  - API endpoints respond: ☐
  - React frontend works: ☐

### Second-Tier Tasks (Advanced)

- [ ] **No errors in deployed application**
  - No 500 errors: ☐
  - No 404 errors on valid pages: ☐
  - No JavaScript console errors: ☐
  - Screenshot: ☐ Taken

- [ ] **Auto-serve after reboot**
  - systemd service enabled: ☐
  - Tested reboot: ☐ (Optional but recommended)
  - Command: `sudo systemctl is-enabled uwsgi-clinic`
  - Output: _________________

- [ ] **DEBUG mode disabled**
  - DEBUG=False in prod.py: ☐
  - No stack traces on errors: ☐
  - Test: Visit non-existent page and verify generic error
  - Screenshot: ☐ Taken

- [ ] **Nginx serves static files**
  - `/static/` location configured: ☐
  - `/media/` location configured: ☐
  - Static files served by Nginx (not Django): ☐
  - Verified in nginx logs: ☐

- [ ] **Handle 5+ concurrent users**
  - Load test performed: ☐
  - Test tool used: _________________ (e.g., Apache Bench)
  - Test command: _________________
  - Results: Pass ☐ / Fail ☐
  - Screenshot: ☐ Taken

---

## Part 2: Security Requirements (6%)

### Security Checklist

- [ ] **1. Strong admin passwords**
  - Admin user created: ☐
  - Password strength: Strong ☐ / Weak ☐
  - Password not "password1", "test", "admin": ☐
  - Evidence for report: _________________

- [ ] **2. Non-root database user**
  - Database user: `clinic_app` ☐
  - Not postgres superuser: ☐
  - No CREATE/ALTER/DROP table permissions: ☐
  - Limited DELETE/UPDATE: ☐
  - How verified: _________________

- [ ] **3. HTTPS/SSL enabled**
  - SSL certificate generated: ☐
  - Certificate type: Self-signed ☐ / Let's Encrypt ☐
  - HTTP → HTTPS redirect works: ☐
  - HSTS header configured: ☐
  - Screenshot: ☐ Taken
  - Certificate location: _________________

- [ ] **4. DEBUG mode disabled**
  - `DEBUG=False` in production: ☐
  - Verified in settings file: ☐
  - Screenshot: ☐ Taken

- [ ] **5. No stack traces on errors**
  - Test error page: ☐
  - Generic error shown: ☐
  - No sensitive information exposed: ☐
  - Screenshot: ☐ Taken

- [ ] **6. No serious bugs**
  - All features tested: ☐
  - No permission issues: ☐
  - All API endpoints work: ☐
  - List of tested features: _________________

- [ ] **7. Secure authentication**
  - Session-based auth: ☐
  - CSRF protection enabled: ☐
  - Secure cookies (HTTPS only): ☐
  - No JWT tampering possible: ☐
  - How verified: _________________

- [ ] **8. XSS, SQLi, CSRF protection**
  - Django ORM used (prevents SQLi): ☐
  - Django templates escape HTML (prevents XSS): ☐
  - CSRF middleware enabled: ☐
  - CSRF tokens in forms: ☐
  - Evidence: _________________

- [ ] **9. Source code not accessible**
  - Test URL: `https://YOUR_DNS/config/settings/prod.py`
  - Returns 404: ☐
  - Test URL: `https://YOUR_DNS/manage.py`
  - Returns 404: ☐
  - Nginx configured to block .py files: ☐
  - Screenshot: ☐ Taken

- [ ] **10. Passwords not in command history**
  - Used environment files: ☐
  - Not in `.bash_history`: ☐
  - How ensured: _________________

- [ ] **11. No .pem file on server**
  - Key pair not uploaded: ☐
  - Verified with `find / -name "*.pem" 2>/dev/null`: ☐
  - Screenshot: ☐ Taken

- [ ] **12. SSH key-only access**
  - Password authentication disabled: ☐
  - Only key-based SSH: ☐
  - Verified in `/etc/ssh/sshd_config`: ☐
  - Screenshot: ☐ Taken

---

## Additional Configuration Details

### Database Configuration
- Database name: _________________
- Database user: _________________
- Database host: _________________
- PostgreSQL version: _________________
- psql access working: ☐

### Web Server Configuration
- Nginx version: _________________
- Nginx config location: _________________
- uWSGI socket: _________________
- Number of uWSGI processes: _________________
- Number of threads per process: _________________

### Environment Details
- Python version: _________________
- Django version: _________________
- React version: _________________
- Operating system: _________________
- Instance type: _________________

---

## Screenshots Required for Report

1. [ ] EC2 Instance dashboard showing running instance
2. [ ] Security group rules (ports 22, 80, 443)
3. [ ] `sudo systemctl status uwsgi-clinic` output
4. [ ] `sudo systemctl status nginx` output
5. [ ] `sudo nginx -t` output
6. [ ] `sudo ufw status` output
7. [ ] Browser showing working application (homepage)
8. [ ] Browser showing HTTPS connection (lock icon)
9. [ ] Load test results (Apache Bench or similar)
10. [ ] Database connection via psql
11. [ ] No stack trace on error (DEBUG=False verification)
12. [ ] Source code not accessible (404 error)
13. [ ] SSH connection using key file

---

## Testing Log

### Functional Tests
| Feature | Test Date | Result | Notes |
|---------|-----------|--------|-------|
| User Registration | _________ | ☐ Pass ☐ Fail | |
| User Login | _________ | ☐ Pass ☐ Fail | |
| Patient Dashboard | _________ | ☐ Pass ☐ Fail | |
| Doctor Dashboard | _________ | ☐ Pass ☐ Fail | |
| Book Appointment | _________ | ☐ Pass ☐ Fail | |
| Cancel Appointment | _________ | ☐ Pass ☐ Fail | |
| Set Availability | _________ | ☐ Pass ☐ Fail | |
| View Schedule | _________ | ☐ Pass ☐ Fail | |

### API Tests
| Endpoint | Test Date | Result | Notes |
|----------|-----------|--------|-------|
| `/api/ping` | _________ | ☐ Pass ☐ Fail | |
| `/api/auth/login` | _________ | ☐ Pass ☐ Fail | |
| `/api/auth/register` | _________ | ☐ Pass ☐ Fail | |
| `/api/clinics` | _________ | ☐ Pass ☐ Fail | |
| `/api/appointments` | _________ | ☐ Pass ☐ Fail | |
| `/api/availability` | _________ | ☐ Pass ☐ Fail | |

### Performance Tests
| Test | Concurrent Users | Total Requests | Success Rate | Avg Response Time | Date | Result |
|------|------------------|----------------|--------------|-------------------|------|--------|
| API Ping | _____ | _____ | _____ | _____ | _____ | ☐ Pass ☐ Fail |
| Homepage | _____ | _____ | _____ | _____ | _____ | ☐ Pass ☐ Fail |
| Book Appointment | _____ | _____ | _____ | _____ | _____ | ☐ Pass ☐ Fail |

---

## Issues Encountered and Solutions

| Issue | Date | Solution | Status |
|-------|------|----------|--------|
| | | | ☐ Resolved ☐ Pending |
| | | | ☐ Resolved ☐ Pending |
| | | | ☐ Resolved ☐ Pending |

---

## Pre-Submission Checklist

- [ ] All first-tier deployment tasks completed
- [ ] All second-tier deployment tasks completed
- [ ] All 12 security requirements met
- [ ] All screenshots taken and organized
- [ ] Application tested and working
- [ ] Load testing performed successfully
- [ ] Report written using Canvas template
- [ ] Code pushed to GitHub main branch
- [ ] EC2 instance will remain running until after Week 13 lab

---

## For In-Lab Marking (Week 13)

- [ ] EC2 instance running
- [ ] Application accessible via browser
- [ ] Database accessible via psql
- [ ] Can demonstrate all features
- [ ] Can answer questions about deployment
- [ ] Can explain security measures

**Preparation notes:**
_________________________________________________________________
_________________________________________________________________
_________________________________________________________________

---

## Post-Deployment Maintenance

**Important Commands:**
```bash
# Restart services after code changes
sudo systemctl restart uwsgi-clinic

# View logs
sudo journalctl -u uwsgi-clinic -n 50
sudo tail -f /var/log/nginx/error.log

# Pull latest code
cd /srv/clinic-platform
sudo -u clinic git pull
sudo systemctl restart uwsgi-clinic
```

---

**Completed By:** _________________
**Date:** _________________
**Signature:** _________________

---

## Notes for Report

_________________________________________________________________
_________________________________________________________________
_________________________________________________________________
_________________________________________________________________
_________________________________________________________________
