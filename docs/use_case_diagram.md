# Use-Case Diagram

```mermaid
flowchart LR
    Admin([Admin])
    Coordinator([Coordinator])
    Mentor([Mentor])
    Student([Student])

    subgraph Auth["Authentication & Onboarding"]
        UC1["Sign In (JWT)"]
        UC2["Accept Single-Use Invitation"]
        UC3["Invite & Manage Users"]
        UC4["View System User Stats"]
    end

    subgraph CyclesAndReg["Cycles & Team Registration"]
        UC5["Create / Configure Project Cycle"]
        UC6["Create Team Registration & Add Teammates"]
        UC7["Edit & Resubmit Revised Proposal"]
        UC8["Review, Request Revision, Reject, Approve"]
        UC9["Manage Official Team Members (with Reason)"]
        UC10["Withdraw / Review Withdrawal Request"]
    end

    subgraph Supervision["Supervision, Submissions & Grading"]
        UC11["Assign / Reassign Active Mentor"]
        UC12["Create Milestones & Deadlines"]
        UC13["Define Evaluation Criteria"]
        UC14["Upload Versioned Project Submissions"]
        UC15["Download & Review Submissions"]
        UC16["Submit Team & Individual Evaluations"]
        UC17["View Published Marks & Feedback"]
        UC18["View Reports & Export CSV"]
    end

    Admin --> UC1
    Admin --> UC3
    Admin --> UC4

    Coordinator --> UC1
    Coordinator --> UC2
    Coordinator --> UC5
    Coordinator --> UC8
    Coordinator --> UC9
    Coordinator --> UC10
    Coordinator --> UC11
    Coordinator --> UC12
    Coordinator --> UC13
    Coordinator --> UC18

    Mentor --> UC1
    Mentor --> UC2
    Mentor --> UC15
    Mentor --> UC16

    Student --> UC1
    Student --> UC2
    Student --> UC6
    Student --> UC7
    Student --> UC10
    Student --> UC14
    Student --> UC17
```
