# Tracky InfraBridge — Infrastructure Project Management System

> **Intelligent Data Capture & Schedule-Linking Layer for Infrastructure Project Management: Real-Time Actual Progress Tracking (Planning-to-Execution Bridge)**  
> Warm-paper Tracky design system · Django 5 Templates · Django REST Framework · PostgreSQL

**Live Deployment:** https://tracky-infrabridge.onrender.com/login/?next=/  
**GitHub Repository:** https://github.com/SaakshiJha29/TRACKY-infrabridge.git  
**Course:** INT253 — Web Development in Python Using Django (EM) | **Group 13**

A fully dynamic, real-time Infrastructure Project Monitoring System. All project, schedule, and field progress data is persisted in PostgreSQL and evaluated through a live linear variance engine.

---

## 🎯 Project Overview & Objectives

Infrastructure projects often suffer from a disconnect between **what was planned** (master schedules and activity timelines) and **what is happening on site** (daily field progress). **Tracky InfraBridge** bridges this gap by combining schedule management, role-based field reporting, and real-time variance tracking in one unified platform.

### Core Objectives
- **Close the Planning-to-Execution Gap:** Link planned activity timelines directly to verified field progress updates so delays are spotted early rather than at project end.
- **Standardize Field Data Capture:** Give site inspectors a structured workflow to submit completion percentages, notes, and photo links, routed through a manager/admin approval queue.
- **Deliver Real-Time Schedule Visibility:** Automatically compute planned progress, actual approved progress, and schedule variance (`AHEAD`, `ON_TRACK`, `DELAYED`) as of any reference date.
- **Simplify Audit & Reporting:** Provide one-click CSV and PDF audit exports alongside live executive charts for quick stakeholder reviews.

### How Tracky InfraBridge Helps
- **For Project Administrators & Leadership:** Gain a live executive overview of all infrastructure packages, budget/timeline health, and instant CSV/PDF audit reports without manual spreadsheet consolidation.
- **For Project Managers:** Break projects into weighted activities and milestones, assign team members, review pending field submissions, and filter delayed activities in the Bridge Variance Matrix.
- **For Field Engineers & Site Inspectors:** Submit on-site progress updates with photo evidence from a clean interface and track approval status and notifications in real time.

---

## 🚀 Quick Start

### 1. Clone the Repository
```bash
git clone https://github.com/SaakshiJha29/TRACKY-infrabridge.git
cd TRACKY-infrabridge
```

### 2. Install Dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 3. Configure Environment
Copy `.env.example` to `.env` and fill in your PostgreSQL credentials:
```bash
cp .env.example .env
```

| Variable | Description | Example / Default |
|----------|-------------|-------------------|
| `DATABASE_URL` | Primary PostgreSQL connection string | `postgresql://<DB_USER>:<DB_PASSWORD>@127.0.0.1:5432/neondb` |
| `NEON_DATABASE_URL` | Optional Neon Cloud PostgreSQL URL (auto-probed) | `postgresql://<DB_USER>:<DB_PASSWORD>@<NEON_HOST>/neondb?sslmode=require` |
| `LOCAL_DATABASE_URL` | Local PostgreSQL fallback URL | `postgresql://<DB_USER>:<DB_PASSWORD>@127.0.0.1:5432/neondb` |
| `SECRET_KEY` | Django cryptographic signing key | `your-secret-key-here` |
| `DEBUG` | Enable debug mode (`True` locally, `False` in production) | `True` |
| `ALLOWED_HOSTS` | Comma-separated allowed hostnames | `localhost,127.0.0.1` |
| `CORS_ALLOW_ALL_ORIGINS` | Allow cross-origin API requests | `True` |

### 4. Run Migrations & Start Server
```bash
python manage.py migrate
python manage.py seed_demo_data   # Optional: loads sample users, projects & activities
python manage.py runserver 8000
```

Open: **http://127.0.0.1:8000/**

---

## 🔑 Demo Credentials

| Role | Username | Password | Access |
|------|----------|----------|--------|
| **Admin** | `admin` | `admin123` | Full CRUD, approve/reject updates, all pages |
| **Manager** | `pm_rajesh` | `pm123` | Create projects & schedules, review field updates |
| **Manager** | `pm_sarah` | `pm123` | Create projects & schedules, review field updates |
| **Inspector** | `site_arun` | `site123` | Submit progress updates, view assigned activities |
| **Inspector** | `site_meera` | `site123` | Submit progress updates, view assigned activities |

> The login page has **Quick Role Selector** buttons that auto-fill credentials instantly.

---

## 🗄️ Database (PostgreSQL)

**Local PostgreSQL** (always active):
- Host: `127.0.0.1:5432`
- DB: `neondb`
- User: `neondb_owner`

**Neon Cloud** (optional, auto-detected):
- Automatically probed on startup with 1-second timeout
- Falls back to local PostgreSQL if unreachable (ISP/firewall blocking port 5432)
- Force Neon: `FORCE_NEON=True python manage.py runserver`

### Management Commands
- **Ensure default accounts** (automatically run during Render build via `backend/build.sh`):
  ```bash
  python manage.py ensure_admin
  ```
  Creates `admin`, `pm_rajesh`, and `site_arun` if they do not already exist.
- **Seed fresh demo data**:
  ```bash
  python manage.py seed_demo_data
  ```
  Creates: 5 users · 4 projects · 15 activities · 12 progress updates · dependencies · milestones · notifications

---

## 📋 Pages & Features

| URL | Page | Features |
|-----|------|----------|
| `/` | **Executive Dashboard** | Live KPI cards, Chart.js bar + doughnut, real-time date-driven recompute via API |
| `/projects/` | **Infrastructure Packages** | Cards with dual progress bars, create/edit/delete modals, team assignment, variance badge |
| `/schedules/` | **Activity Schedule** | Gantt-style dual bar per activity, milestone bar, add/edit/delete activities, dependency display |
| `/progress/` | **Field Data Capture** | Submit progress updates, photo URL, Approve/Reject inline review queue |
| `/monitoring/` | **Bridge Variance Matrix** | Full activity variance table, date filter, project/status filter, delayed rows highlighted |
| `/reports/` | **Audit Reports** | Per-project audit cards, **CSV export**, **PDF export** (ReportLab) |
| `/teams/` | **Team Directory** | Role-based user cards, department, designation |
| `/profile/` | **My Profile** | Edit personal details, **Account Type / Role switcher**, password change, activity stats |

---

## ⚙️ RBAC (Role-Based Access Control)

| Feature | Admin | Manager | Inspector |
|---------|-------|---------|-----------|
| Create / Edit / Delete Projects | ✅ | ✅ | ❌ |
| Create / Edit / Delete Activities | ✅ | ✅ | ❌ |
| Submit Progress Updates | ✅ (auto-approved) | ✅ (auto-approved) | ✅ (goes to PENDING) |
| Approve / Reject Progress Updates | ✅ | ✅ | ❌ |
| View All Pages | ✅ | ✅ | ✅ |
| Assign / Remove Team Members | ✅ | ✅ | ❌ |

---

## 🧮 Mathematical Variance Engine

The **BridgeCalculationService** (`monitoring/services.py`) calculates in real-time:

```
Planned Progress (%) = (Days Elapsed / Total Duration) × 100   [linear interpolation]
Actual Progress (%)  = Latest APPROVED progress update ≤ as-of-date
Variance (%)         = Actual − Planned

Status Classification:
  Actual ≥ 100%          → COMPLETED
  Variance > +5%         → AHEAD OF SCHEDULE
  Variance ±5%           → ON TRACK
  Variance < -5%         → DELAYED
  Before start date      → NOT STARTED
```

---

## 🏗️ Project Architecture

```
backend/
├── config/            # Django settings, URLs, WSGI
├── accounts/          # Custom User model (ADMIN/MANAGER/INSPECTOR roles)
├── projects/          # Project + ProjectTeam models & CRUD
├── schedules/         # Activity + ActivityDependency + Milestone
├── progress/          # ProgressUpdate with review workflow
├── monitoring/        # BridgeCalculationService + all frontend views
├── reports/           # CSV/PDF export views
├── templates/         # Django templates (Tracky warm-paper design)
│   ├── base.html
│   ├── auth/          # login.html, signup.html
│   ├── projects/      # list.html, edit.html
│   ├── schedules/     # schedule.html, edit_activity.html
│   ├── progress/      # updates.html
│   ├── monitoring/    # dashboard.html, bridge_matrix.html
│   ├── reports/       # reports.html
│   ├── teams/         # teams.html
│   └── accounts/      # profile.html
└── static/
    └── css/tracky.css # Complete Tracky design system tokens
```

---

## 🎨 Design System (Tracky Warm Paper)

| Token | Color | Usage |
|-------|-------|-------|
| `--color-inkwell-navy` | `#151b31` | Primary text, buttons, borders |
| `--color-coral-emphasis` | `#ff5858` | Accent, delayed status, delete |
| `--color-mint-pulse` | `#86e0c1` | Completed/approved badges |
| `--color-butter-yellow` | `#fedf89` | Announcement banner, highlights |
| `--color-ash-canvas` | `#f2f2f2` | Page background |

Fonts: **Bagel Fat One** (display headings) · **Inter** (all UI text)

---

## 🔐 Authentication & User Model

- **Dual Authentication:** Session-based authentication for the Django templates frontend (`/login/`, `/signup/`, `/logout/`) and JWT (`djangorestframework-simplejwt`) for REST API clients.
- **Custom User Model (`accounts.User`):** Extends `AbstractUser` with `role` (`ADMIN`, `MANAGER`, `INSPECTOR`), `phone_number`, `department`, and `designation`.
- **Unique Constraints:** Both `username` and `email` are enforced as unique. Duplicate usernames are rejected during web signup (case-insensitively, `"Username '<name>' is already taken."`), API registration (`400 Bad Request`), and database writes (`IntegrityError`).

---

## 🔌 REST API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login/` | JWT access & refresh token obtain (with user profile payload) |
| POST | `/api/auth/refresh/` | Refresh JWT access token |
| GET | `/api/users/me/` | Current authenticated user profile |
| CRUD | `/api/users/` | User registration (`POST`, public) & management (Admin) |
| GET | `/api/monitoring/dashboard/` | Aggregated dashboard JSON |
| GET | `/api/monitoring/bridge-activities/` | All activities with live variance |
| GET | `/api/reports/projects/` | Project-level metrics JSON |
| GET | `/api/reports/export/csv/` | Download CSV report |
| GET | `/api/reports/export/pdf/` | Download PDF report (ReportLab) |
| CRUD | `/api/projects/` | DRF ViewSet for projects |
| CRUD | `/api/project-teams/` | DRF ViewSet for project team assignments |
| CRUD | `/api/activities/` | DRF ViewSet for schedule activities |
| CRUD | `/api/dependencies/` | DRF ViewSet for activity dependencies |
| CRUD | `/api/milestones/` | DRF ViewSet for milestones |
| CRUD | `/api/progress-updates/` | DRF ViewSet for field progress updates |
| CRUD | `/api/notifications/` | DRF ViewSet for user notifications |

---

## 🧪 Running Tests & Verification

Run Django system checks and the automated unit test suite (`accounts` & `monitoring`):

```bash
cd backend
python manage.py check
python manage.py test
```

*(If running tests offline without PostgreSQL, set `DATABASE_URL=sqlite:///:memory:` and `NEON_DATABASE_URL=sqlite:///:memory:`.)*

**Verified feature coverage:**

**34/34 automated tests pass:**
- All 8 frontend pages render HTTP 200
- All 5 API endpoints return HTTP 200
- Full project CRUD (create → edit → delete with cascade)
- Full activity CRUD
- Milestone create + toggle
- Progress submit (admin auto-approved, inspector PENDING)
- Review workflow (approve + reject)
- Team assignment + removal
- Profile update
- Signup new user
- Logout redirect
- CSV export with correct headers
- PDF export working

---

## 📦 Dependencies

```
Django >= 5.x
djangorestframework
djangorestframework-simplejwt
django-cors-headers
psycopg (psycopg3)
dj-database-url
python-dotenv
reportlab
Pillow
```

Install: `pip install -r requirements.txt`

---

## ☁️ Deploy on Render

This repository includes a `render.yaml` Blueprint and `backend/build.sh` configured for `gunicorn` + `whitenoise` + PostgreSQL.

1. Click **[Deploy to Render](https://render.com/deploy?repo=https://github.com/SaakshiJha29/TRACKY-infrabridge)** (or go to Render Dashboard → **New + → Blueprint** and select `SaakshiJha29/TRACKY-infrabridge`).
2. Render automatically provisions the `tracky-infrabridge` Web Service and `tracky-infrabridge-db` PostgreSQL database, runs `./build.sh` (`collectstatic` + `migrate`), and exposes your live `https://*.onrender.com` URL.
3. *(Optional)* To load sample data on the deployed instance, open the service **Shell** tab in Render and run:
   ```bash
   python manage.py seed_demo_data
   ```
