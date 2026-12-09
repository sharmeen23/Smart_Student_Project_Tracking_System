# Class Diagram

```mermaid
classDiagram
    class User {
        +int id
        +string email
        +string first_name
        +string last_name
        +string role
        +string enrollment_number
        +string department
        +bool is_active
        +bool is_verified
    }

    class Invitation {
        +int id
        +string email
        +string role
        +string enrollment_number
        +string token_hash
        +datetime expires_at
        +datetime used_at
        +bool is_revoked
        +is_valid() bool
    }

    class ProjectCycle {
        +int id
        +string name
        +string academic_year
        +string semester
        +datetime registration_start
        +datetime registration_end
        +int min_team_size
        +int max_team_size
        +bool is_active
    }

    class ProjectRegistration {
        +int id
        +string title
        +string domain
        +string status
        +datetime submitted_at
        +datetime approved_at
    }

    class Project {
        +int id
        +string title
        +string domain
        +string tech_stack
        +string status
    }

    class Team {
        +int id
        +string name
        +bool is_active
    }

    class TeamMember {
        +int id
        +bool is_leader
        +bool is_active
        +string change_reason
        +datetime joined_at
        +datetime left_at
    }

    class MentorAssignment {
        +int id
        +bool is_active
        +string notes
        +datetime assigned_at
        +datetime unassigned_at
    }

    class Milestone {
        +int id
        +string title
        +datetime due_date
        +int weightage
        +int order
    }

    class Submission {
        +int id
        +int version
        +string title
        +string status
        +string mentor_feedback
        +datetime submitted_at
    }

    class EvaluationCriteria {
        +int id
        +string category
        +string name
        +decimal max_marks
    }

    class Evaluation {
        +int id
        +string evaluation_type
        +decimal total_marks
        +decimal max_total_marks
        +bool is_published
        +int version
    }

    User "1" --> "*" Invitation : invites
    User "1" --> "*" ProjectCycle : creates
    ProjectCycle "1" --> "*" ProjectRegistration : contains
    ProjectRegistration "1" --> "0..1" Project : approves_into
    Project "1" --> "1" Team : forms
    Team "1" --> "*" TeamMember : includes
    User "1" --> "*" TeamMember : student
    Team "1" --> "*" MentorAssignment : supervised_by
    User "1" --> "*" MentorAssignment : mentor
    ProjectCycle "1" --> "*" Milestone : schedules
    Team "1" --> "*" Submission : uploads
    Milestone "1" --> "*" Submission : targets
    ProjectCycle "1" --> "*" EvaluationCriteria : defines
    Team "1" --> "*" Evaluation : receives
```
