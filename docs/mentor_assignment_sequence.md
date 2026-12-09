# Mentor Assignment Sequence Diagram

```mermaid
sequenceDiagram
    actor Coordinator
    participant UI as React Frontend
    participant API as MentorAssignmentViewSet
    participant Service as assign_mentor()
    participant DB as SQLite (transaction.atomic)
    participant Notif as NotificationService

    Coordinator->>UI: Select Team & Mentor, click "Confirm Assignment"
    UI->>API: POST /api/mentor-assignments/ {team, mentor, notes}
    API->>Service: assign_mentor(team, mentor, coordinator, notes)
    Service->>DB: BEGIN TRANSACTION
    Service->>DB: Verify team.is_active and mentor.role == MENTOR
    Service->>DB: Check existing active MentorAssignment for team
    alt Active mentor exists and differs
        Service->>DB: UPDATE old assignment (is_active=False, unassigned_at=now)
        Service->>Notif: Notify previous mentor of reassignment
    end
    Service->>DB: INSERT new MentorAssignment (is_active=True)
    Note over DB: SQLite partial UniqueConstraint(team, condition=is_active=True)
    Service->>Notif: Notify new mentor & all active team members
    Notif->>DB: BULK INSERT Notification
    Service->>DB: COMMIT
    API-->>UI: 201 Created (MentorAssignmentSerializer)
    UI-->>Coordinator: Update table with assigned Mentor
```
