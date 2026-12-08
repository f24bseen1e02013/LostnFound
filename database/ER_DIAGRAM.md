# Entity Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ REPORTS : "files"
    USERS ||--o{ CLAIMS : "makes"
    USERS ||--o{ CLAIMS : "reviews"
    USERS ||--o{ FEEDBACK : "writes"
    USERS ||--o{ NOTIFICATIONS : "receives"
    USERS ||--o{ AUDIT_LOGS : "performs"
    REPORTS ||--o{ REPORT_IMAGES : "has"
    REPORTS ||--o{ REPORT_STATUS_HISTORY : "logs"
    USERS ||--o{ REPORT_STATUS_HISTORY : "changes"
    REPORTS ||--o{ CLAIMS : "receives"
    CLAIMS ||--o{ FEEDBACK : "about"

    USERS { int id PK
            string full_name
            string email UK
            string registration_number UK
            string password_hash
            enum role
            bool is_active
            datetime created_at }
    REPORTS { int id PK
              int owner_id FK
              enum type
              string title
              text description
              string category
              string location
              datetime date_event
              enum status
              datetime created_at }
    REPORT_STATUS_HISTORY { int id PK
                            int report_id FK
                            enum old_status
                            enum new_status
                            int actor_id FK
                            string note
                            datetime created_at }
    REPORT_IMAGES { int id PK
                    int report_id FK
                    string file_path }
    CLAIMS { int id PK
             int report_id FK
             int claimant_id FK
             text proof_text
             text identifying_details
             enum status
             int reviewed_by FK
             string decision_note
             datetime decided_at
             datetime created_at }
    FEEDBACK { int id PK
               int user_id FK
               int claim_id FK
               int rating
               text comment
               bool reopened
               datetime created_at }
    NOTIFICATIONS { int id PK
                    int user_id FK
                    int report_id FK
                    string message
                    bool is_read
                    datetime created_at }
    AUDIT_LOGS { int id PK
                 int actor_id FK
                 string action
                 text detail
                 datetime created_at }
```

## Key rules
- Roles: `student`, `staff`, `admin`.
- Report status: `open` → `claimed` → `returned`; owners can set `closed`; admins can set `hidden`, `duplicate` or `removed` (with a note). Only `open` reports show in default search.
- Every status change is stored in `report_status_history` with who made it (FR-20).
- Claim status: `pending` → `approved` or `rejected`, set by an admin (`reviewed_by`).
- A student can have only one pending claim per report.
- Deleting a user removes their reports, claims and notifications; audit logs are kept (`actor_id` becomes NULL).
