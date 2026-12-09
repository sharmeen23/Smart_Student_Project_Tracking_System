# Database Documentation

## Engine & Concurrency Configuration
- **Database Engine:** SQLite (`django.db.backends.sqlite3`)
- **Database File:** `backend/db.sqlite3`
- **Concurrency Handling:**
  - `OPTIONS: {'timeout': 20}` in `DATABASES['default']`
  - Connection initialization signal in `accounts/apps.py` enables:
    - `PRAGMA journal_mode=WAL;` (Write-Ahead Logging for concurrent reads + writes)
    - `PRAGMA foreign_keys=ON;`
    - `PRAGMA synchronous=NORMAL;`
  - Critical multi-table workflows (invitation acceptance, registration approval, official team member edits, mentor assignment, submissions, evaluations) execute inside `transaction.atomic()`.

## Data Integrity & Academic Record Preservation
1. **Custom User & Single-Use Invitations (`accounts`)**
   - `accounts_user`: Email-authenticated custom user (`ADMIN`, `COORDINATOR`, `MENTOR`, `STUDENT`) with unique nullable `enrollment_number`.
   - `accounts_invitation`: Stores SHA-256 `token_hash` (never raw token in DB), `expires_at`, `used_at`, and `is_revoked`.
2. **Project Cycles (`project_cycles`)**
   - Check constraints enforce `min_team_size >= 1`, `max_team_size >= min_team_size`, and `registration_end > registration_start`.
3. **Team Registrations (`registrations`)**
   - `ProjectRegistration` tracks `DRAFT`, `PENDING`, `REVISION_REQUESTED`, `RESUBMITTED`, `APPROVED`, `REJECTED`, and `WITHDRAWN`.
   - Duplicate membership prevention ensures a student cannot belong to multiple active registrations or official teams within the same `ProjectCycle`.
   - `RegistrationReview` and `WithdrawalRequest` preserve review decisions and formal withdrawal audit logs.
4. **Projects & Official Teams (`projects`, `teams`)**
   - Atomic approval creates exactly one `Project` (OneToOne with `ProjectRegistration`), one `Team` (OneToOne with `Project`), and `TeamMember` rows.
   - Post-approval edits never hard-delete academic records: removed members are deactivated (`is_active=False`, `left_at`, `change_reason`) and logged in `TeamMembershipLog`.
5. **Mentor Assignments (`mentor_assignments`)**
   - Partial unique constraint `UniqueConstraint(fields=['team'], condition=Q(is_active=True))` enforces at most one active mentor per team while preserving past assignment history.
6. **Milestones & Versioned Submissions (`milestones`, `submissions`)**
   - `Submission` enforces `UniqueConstraint(fields=['team', 'milestone', 'version'])` and stores files in `SubmissionFile` under `backend/media/`.
7. **Evaluations & History (`evaluations`)**
   - `EvaluationCriteria` is scoped by `(cycle, category, name)`.
   - `Evaluation` stores latest `TEAM` or `INDIVIDUAL` evaluation, `EvaluationScore` stores per-criterion marks, and `EvaluationHistory` stores immutable JSON snapshots of every revision.
8. **Notifications (`notifications`)**
   - `Notification` stores recipient-scoped in-app alerts triggered by workflow services.
