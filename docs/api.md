# API Documentation

Interactive OpenAPI documentation is served automatically by `drf-spectacular`:
- **Swagger UI:** `GET /api/docs/`
- **ReDoc:** `GET /api/redoc/`
- **OpenAPI Schema:** `GET /api/schema/`

All protected endpoints require `Authorization: Bearer <access_token>`.

## Authentication & Accounts
- `POST /api/auth/login/` — Obtain JWT access & refresh tokens + user profile
- `POST /api/auth/refresh/` — Refresh access token
- `POST /api/auth/logout/` — Blacklist refresh token
- `GET / PATCH /api/auth/me/` — View or update authenticated profile
- `POST /api/auth/change-password/` — Change password
- `GET /api/auth/invitations/verify/?token=...` — Validate invitation token (public)
- `POST /api/auth/invitations/accept/` — Set password and activate account (public)
- `GET / POST /api/accounts/users/` — Admin user list & creation
- `GET / PATCH /api/accounts/users/{id}/` — Admin user detail/update
- `POST /api/accounts/users/{id}/toggle-active/` — Admin activate/deactivate user
- `GET / POST /api/accounts/invitations/` — Admin invitations list & create
- `POST /api/accounts/invitations/{id}/resend/` — Admin regenerate token & extend expiry
- `POST /api/accounts/invitations/{id}/revoke/` — Admin revoke pending invitation
- `GET /api/accounts/stats/` — Admin user & invitation metrics
- `GET /api/accounts/students/search/?q=...` — Search active students by enrollment/name
- `GET /api/accounts/mentors/` — List active mentors (Coordinator/Admin)

## Project Cycles & Registrations
- `GET / POST /api/project-cycles/` — List / Create project cycles
- `PATCH /api/project-cycles/{id}/` — Update cycle configuration
- `POST /api/project-cycles/{id}/toggle-active/` — Toggle cycle active state
- `GET / POST /api/registrations/` — List role-scoped registrations / Create team registration
- `PATCH /api/registrations/{id}/` — Edit proposal & pre-approval members
- `POST /api/registrations/{id}/submit/` — Submit draft or resubmit revised registration
- `POST /api/registrations/{id}/edit-members/` — Add/remove members (reason required for Coordinator)
- `POST /api/registrations/{id}/approve/` — Coordinator atomic approval (creates Project + Team)
- `POST /api/registrations/{id}/request-revision/` — Coordinator requests revisions
- `POST /api/registrations/{id}/reject/` — Coordinator rejects registration
- `POST /api/registrations/{id}/withdraw/` — Withdraw registration
- `POST /api/registrations/{id}/request-withdrawal/` — Team Leader requests withdrawal for approved project
- `GET /api/registrations/withdrawal-requests/` — List withdrawal requests
- `POST /api/registrations/withdrawal-requests/{id}/review/` — Coordinator approves/rejects withdrawal request

## Projects, Teams & Mentors
- `GET /api/projects/` — Role-scoped official projects
- `POST /api/projects/{id}/mark-completed/` — Coordinator marks project completed
- `GET /api/teams/` — Role-scoped official teams
- `POST /api/teams/{id}/modify-members/` — Coordinator post-approval member edits (reason required)
- `GET /api/teams/{id}/membership-logs/` — Official membership audit history
- `GET / POST /api/mentor-assignments/` — List / Assign active mentor to team
- `POST /api/mentor-assignments/{id}/unassign/` — Coordinator unassigns active mentor

## Milestones, Submissions & Evaluations
- `GET / POST /api/milestones/` — List / Create milestones & deadlines
- `GET /api/milestones/upcoming/` — Upcoming 30-day deadlines
- `GET / POST /api/submissions/` — List / Upload versioned multipart submissions
- `POST /api/submissions/{id}/review/` — Assigned Mentor reviews & gives feedback
- `GET /api/submissions/files/{file_id}/download/` — Protected submission file download
- `GET / POST /api/evaluations/criteria/` — Coordinator manages criteria
- `POST /api/evaluations/criteria/seed-defaults/` — Seed standard 60 Team / 40 Individual criteria
- `GET / POST /api/evaluations/` — Role-scoped evaluations / Mentor submits Team or Individual marks
- `GET /api/evaluations/{id}/history/` — Evaluation version history

## Notifications & Reports
- `GET /api/notifications/` — Recipient notifications
- `GET /api/notifications/unread-count/` — Unread badge count
- `POST /api/notifications/{id}/mark-read/` — Mark single notification read
- `POST /api/notifications/mark-all-read/` — Mark all notifications read
- `GET /api/reports/coordinator-dashboard/` — Coordinator dashboard metrics
- `GET /api/reports/mentor-dashboard/` — Mentor dashboard metrics
- `GET /api/reports/student-dashboard/` — Student dashboard metrics
- `GET /api/reports/team-wise/?cycle=&export=csv`
- `GET /api/reports/student-wise/?cycle=&export=csv`
- `GET /api/reports/mentor-wise/?cycle=&export=csv`
- `GET /api/reports/cycle-wise/?export=csv`
- `GET /api/reports/evaluations/?cycle=&evaluation_type=&export=csv`
