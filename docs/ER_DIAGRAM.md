# SpeakEase AI Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o{ PATIENTS : "therapist_id owns"
    USERS ||--o| PATIENTS : "user_id links"
    PATIENTS ||--o{ TARGETS : "has"
    TARGETS ||--o{ EXERCISES : "optional target_id"
    USERS ||--o{ EXERCISES : "created/approved/rejected"
    PATIENTS ||--o{ ASSIGNMENTS : "receives"
    EXERCISES ||--o{ ASSIGNMENTS : "assigned in"
    PATIENTS ||--o{ DAILY_PRACTICE_SETS : "schedules"
    DAILY_PRACTICE_SETS ||--o{ DAILY_PRACTICE_ITEMS : "contains"
    EXERCISES ||--o{ DAILY_PRACTICE_ITEMS : "practised in"
    ASSIGNMENTS ||--o{ DAILY_PRACTICE_ITEMS : "optional link"
    PATIENTS ||--o{ ATTEMPTS : "future"
    ATTEMPTS ||--o| ASSESSMENT_RESULTS : "future"
    PATIENTS ||--o{ PROGRESS : "future"
    PATIENTS ||--o{ RECOMMENDATIONS : "future"

    USERS {
        uuid id PK
        string name
        string email UK
        string password_hash
        string role
        jsonb preferences
    }
    PATIENTS {
        uuid id PK
        uuid therapist_id FK
        uuid user_id FK
        string name
        string email
        string status
        boolean is_archived
    }
    TARGETS {
        uuid id PK
        uuid patient_id FK
        string target_type
        string target_value
        string difficulty
        jsonb examples
    }
    EXERCISES {
        uuid id PK
        uuid target_id FK
        string target_sound
        string title
        string exercise_type
        string difficulty
        string level
        jsonb content
        string generation_source
        string status
        boolean is_library
    }
    ASSIGNMENTS {
        uuid id PK
        uuid patient_id FK
        uuid exercise_id FK
        datetime assigned_at
        datetime due_date
        int repetitions
        int completed_repetitions
        string status
    }
    DAILY_PRACTICE_SETS {
        uuid id PK
        uuid patient_id FK
        date practice_date
        string title
        string status
    }
    DAILY_PRACTICE_ITEMS {
        uuid id PK
        uuid practice_set_id FK
        uuid exercise_id FK
        uuid assignment_id FK
        int order_index
        int target_repetitions
        int completed_repetitions
        string status
    }
```
