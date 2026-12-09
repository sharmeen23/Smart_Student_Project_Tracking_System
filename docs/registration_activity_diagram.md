# Registration Activity Diagram

```mermaid
flowchart TD
    Start([Start: Student Logs In]) --> ViewCycles["View Active Project Cycles"]
    ViewCycles --> CheckWindow{"Is Registration Window Open?"}
    CheckWindow -- No --> EndClosed([Cannot Create New Registration])
    CheckWindow -- Yes --> FillProposal["Team Leader Enters Proposal & Searches Teammates by Enrollment"]
    FillProposal --> SaveOrSubmit{"Save Draft or Submit?"}
    SaveOrSubmit -- Save Draft --> DraftStatus["Status = DRAFT"]
    DraftStatus --> FillProposal
    SaveOrSubmit -- Submit --> ValidateSize{"Team Size Within Cycle Min/Max & No Duplicate Students?"}
    ValidateSize -- No --> ShowError["Display Validation Error"]
    ShowError --> FillProposal
    ValidateSize -- Yes --> PendingStatus["Status = PENDING (Notify Coordinators)"]
    PendingStatus --> CoordReview{"Coordinator Decision"}
    CoordReview -- Request Revision --> RevReq["Status = REVISION_REQUESTED"]
    RevReq --> EditProposal["Team Leader Edits Proposal / Members"]
    EditProposal --> Resubmit["Status = RESUBMITTED"]
    Resubmit --> CoordReview
    CoordReview -- Reject --> Rejected(["Status = REJECTED"])
    CoordReview -- Withdraw --> Withdrawn(["Status = WITHDRAWN"])
    CoordReview -- Approve --> AtomicCreate["Create Project, Team & TeamMembers atomically"]
    AtomicCreate --> Approved(["Status = APPROVED"])
```
