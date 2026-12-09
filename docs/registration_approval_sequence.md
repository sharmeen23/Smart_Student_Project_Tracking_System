# Registration Approval Sequence Diagram

```mermaid
sequenceDiagram
    actor Coordinator
    participant UI as React Frontend
    participant API as RegistrationViewSet
    participant Service as approve_registration()
    participant DB as SQLite (transaction.atomic)
    participant Notif as NotificationService

    Coordinator->>UI: Click "Approve & Create Team"
    UI->>API: POST /api/registrations/{id}/approve/
    API->>Service: approve_registration(registration, coordinator, comments)
    Service->>DB: BEGIN TRANSACTION
    Service->>DB: Verify status in (PENDING, RESUBMITTED) & no existing Project
    Service->>DB: Validate team size (min_team_size <= n <= max_team_size)
    Service->>DB: Validate all members active & no duplicate active TeamMember in cycle
    Service->>DB: INSERT Project
    Service->>DB: INSERT Team (leader = registration.leader)
    Service->>DB: BULK INSERT TeamMember & TeamMembershipLog
    Service->>DB: UPDATE ProjectRegistration (status = APPROVED, approved_at = now)
    Service->>DB: INSERT RegistrationReview (action = APPROVED)
    Service->>Notif: notify_users(team_members, "Project Registration Approved")
    Notif->>DB: BULK INSERT Notification
    Service->>DB: COMMIT
    API-->>UI: 200 OK (updated registration, project_id, team_id)
    UI-->>Coordinator: Toast success & refresh list
```
