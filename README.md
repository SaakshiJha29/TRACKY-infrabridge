# Tracky InfraBridge — Infrastructure Project Management System

> **Intelligent Data Capture & Schedule-Linking Layer for Infrastructure Project Management: Real-Time Actual Progress Tracking (Planning-to-Execution Bridge)**  
> Warm-paper Tracky design system · Django 5 Templates · Django REST Framework · PostgreSQL

**Live Deployment:** https://tracky-infrabridge.onrender.com/login/?next=/  
**GitHub Repository:** https://github.com/SaakshiJha29/TRACKY-infrabridge.git  
**Course:** INT253 — Web Development in Python Using Django (EM) | **Group 13**

A fully dynamic, real-time Infrastructure Project Monitoring System. All project, schedule, and field progress data is persisted in PostgreSQL and evaluated through a live linear variance engine.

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

### Seed Fresh Demo Data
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

## 🔌 REST API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login/` | JWT token obtain |
| GET | `/api/monitoring/dashboard/` | Aggregated dashboard JSON |
| GET | `/api/monitoring/bridge-activities/` | All activities with live variance |
| GET | `/api/reports/projects/` | Project-level metrics JSON |
| GET | `/api/reports/export/csv/` | Download CSV report |
| GET | `/api/reports/export/pdf/` | Download PDF report (ReportLab) |
| CRUD | `/api/projects/` | DRF ViewSet |
| CRUD | `/api/activities/` | DRF ViewSet |
| CRUD | `/api/progress-updates/` | DRF ViewSet |

---

## 🧪 Verified Test Results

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
