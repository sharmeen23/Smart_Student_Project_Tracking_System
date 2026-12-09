# Component Architecture Diagram

```mermaid
flowchart TB
    subgraph Client["Frontend (React + Vite + Tailwind CSS)"]
        Router["React Router DOM + ProtectedRoute"]
        AuthCtx["AuthContext (JWT + Refresh)"]
        Dash["Role Dashboards (Admin / Coordinator / Mentor / Student)"]
        Forms["React Hook Form + Zod Validation"]
        Charts["Recharts Analytics"]
        Axios["Axios API Client + Interceptors"]
        Router --> Dash
        Dash --> Forms
        Dash --> Charts
        Dash --> Axios
        AuthCtx --> Axios
    end

    subgraph Server["Backend (Django 5 + DRF + Simple JWT)"]
        JWT["Simple JWT Auth & Role Permissions"]
        Acc["accounts (User, Invitation)"]
        Cyc["project_cycles"]
        Reg["registrations (Registration, Review, Withdrawal)"]
        ProjTeam["projects & teams"]
        MentorApp["mentor_assignments"]
        MileSub["milestones & submissions"]
        Eval["evaluations (Criteria, Score, History)"]
        NotifRep["notifications & reports (CSV)"]
        OpenAPI["drf-spectacular (Swagger / ReDoc)"]
    end

    subgraph Storage["Persistence"]
        SQLite[("SQLite (db.sqlite3, WAL mode)")]
        Media["Local Media Storage (backend/media/)"]
    end

    Axios -- "HTTPS/REST + Bearer JWT" --> JWT
    JWT --> Acc
    JWT --> Cyc
    JWT --> Reg
    JWT --> ProjTeam
    JWT --> MentorApp
    JWT --> MileSub
    JWT --> Eval
    JWT --> NotifRep
    Acc & Cyc & Reg & ProjTeam & MentorApp & MileSub & Eval & NotifRep --> SQLite
    MileSub --> Media
```
