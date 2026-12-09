# CollegeTracker — College Project Tracking & Mentor Management System

A full-stack academic project management platform built with **Django 5 + Django REST Framework + SQLite** on the backend and **React + Vite + Tailwind CSS** on the frontend.

## Core Capabilities
- **Four Role-Based Dashboards & Permissions:** `ADMIN`, `COORDINATOR`, `MENTOR`, and `STUDENT`.
- **Secure Invitation Onboarding:** Expiring, single-use SHA-256 hashed invitation links allowing invited users to set their own passwords.
- **Team-Based Registration:** Custom min/max team size per project cycle, enrollment-number teammate search, duplicate membership prevention, draft/submission/revision/resubmission workflows, and atomic (`transaction.atomic()`) approval creating official `Project`, `Team`, and `TeamMember` records.
- **Post-Approval Governance:** Coordinator-only official team edits with mandatory audit reasons, leader replacement, and formal withdrawal request approval while preserving academic records.
- **Mentor Supervision:** Strict 1-active-mentor-per-team constraint (`MentorAssignment`), assigned-team isolation, and multi-team supervision.
- **Milestones & Versioned Submissions:** Multipart file uploads (`.pdf`, `.docx`, `.pptx`, `.zip`, `.txt`, `.md`) with size/type validation, version auto-incrementing, protected downloads, and mentor review feedback.
- **Evaluations & Audit History:** Coordinator-defined Team & Individual criteria, Mentor scoring with validation, immutable `EvaluationHistory` snapshots, and private individual marks isolation.
- **Notifications & CSV Reports:** Event-driven in-app notifications, Recharts dashboards, and Team-wise, Student-wise, Mentor-wise, Cycle-wise, and Evaluation reports with CSV export.

---

## Project Structure

```text
CollegeTracker/
├── backend/              # Django project (config) + 11 domain apps + db.sqlite3
├── frontend/             # React + Vite + Tailwind CSS SaaS frontend
├── docs/                 # Mermaid UML/ERD/sequence diagrams, DB & API docs
├── .env.example          # Environment configuration template
├── requirements.txt      # Backend Python dependencies
└── README.md
```

---

## Installation & Setup

### 1. Environment Configuration
Copy `.env.example` to `backend/.env` and `frontend/.env` (local defaults are already configured for development).

### 2. Backend Setup (Django + SQLite)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

python manage.py migrate
python manage.py seed_admin
python manage.py runserver
```
Default seeded Admin credentials (from `.env`):
- Email: `admin@collegetracker.edu`
- Password: `ChangeMeAdmin123!`

API documentation is available at `http://localhost:8000/api/docs/`.

### 3. Frontend Setup (React + Vite)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## Running Tests

### Backend (`pytest` + `pytest-django`)
```powershell
cd backend
.\.venv\Scripts\pytest.exe
```

### Frontend (`Vitest` + React Testing Library)
```powershell
cd frontend
npm run test
```

### Production Frontend Build Check
```powershell
cd frontend
npm run build
```

---

## Architecture & UML Documentation
- [Use-Case Diagram](docs/use_case_diagram.md)
- [Class Diagram](docs/class_diagram.md)
- [Database ER Diagram](docs/er_diagram.md)
- [Registration Activity Diagram](docs/registration_activity_diagram.md)
- [Registration Approval Sequence Diagram](docs/registration_approval_sequence.md)
- [Mentor Assignment Sequence Diagram](docs/mentor_assignment_sequence.md)
- [Component Architecture Diagram](docs/component_architecture.md)
- [Database Documentation](docs/database.md)
- [API Documentation](docs/api.md)
