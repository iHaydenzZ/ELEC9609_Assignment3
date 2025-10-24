# Test Suite Guide

This document explains how to run and extend the automated tests for the Dental Appointment Scheduling System.

---

## 1. Environment Prerequisites

- **Python**: 3.13 (matches `.venv`)
- **Dependencies**: `pip install -r requirements.txt`
- (Optional) **Virtualenv**: `python -m venv .venv && .venv\Scripts\activate`

The dedicated test settings (`config/settings/test.py`) keep everything isolated:

- In-memory SQLite database (fast, no external services)
- Locmem email backend
- MD5 password hasher (speeds up user creation)

---

## 2. Run the Test Suite

```powershell
python manage.py test --settings=config.settings.test
```

Key points:

- Uses Django’s built-in runner; no extra tooling required.
- Logs from legacy-table fallbacks are expected (the code gracefully handles missing `medical_appointment.*` tables).
- If a stale `debug.log` is locked by another process, close the process or delete the file before re-running.

---

## 3. Run with Coverage (Target ≥ 85%)

```powershell
python -m coverage run manage.py test --settings=config.settings.test
python -m coverage report
```

Notes:

- `.coveragerc` excludes migrations, `manage.py`, and routing glue, so coverage focuses on meaningful code.
- Current suite hits ~85% overall (accounts/appointments/common/clinics/dashboard apps).
- To inspect individual files: `python -m coverage report -m path/to/file.py`

---

## 4. Test Suite Overview

| Directory                               | Purpose                                                                                 |
|-----------------------------------------|-----------------------------------------------------------------------------------------|
| `accounts/tests/`                       | API auth flows, admin/user management, forms (MFA, OTP), templates, helper utilities   |
| `appointments/tests/`                   | Admin endpoints, patient dashboards, summary calculations, serializer helpers          |
| `clinics/tests/test_views.py`           | Dentist/specialty placeholders plus external weather endpoint                          |
| `common/tests/test_utils.py`            | Decorators, middleware, password validator behaviour, pagination helpers               |
| `dashboard/tests/test_views.py`         | Role-based dashboard access checks                                                     |

All tests avoid real PostgreSQL access by patching unmanaged models—mirroring how the app handles legacy data in production.

---

## 5. Adding New Tests

1. **Choose the right app folder** (mirrors Django app layout).
2. **Base classes**: use `django.test.TestCase` for DB access, `SimpleTestCase` for pure helpers.
3. **Patch external dependencies** (network calls, unmanaged models) to keep tests deterministic.
4. **Re-run coverage** and ensure the overall percentage stays above the agreed threshold (≥ 85%).

---

Happy testing!
