# Fitness Monitoring ER diagram

The diagram shows the main application entities in [the schema](../database/schema.sql) and [Alembic migrations](../backend/alembic/versions). The two foreign keys in Trainer Access form its composite primary key.

```mermaid
erDiagram
    Users ||--o{ Devices : owns
    Devices ||--o{ Health_Readings : records
    Users ||--o{ Workouts : completes
    Users ||--o{ Trainer_Access : grants
    Trainers ||--o{ Trainer_Access : receives
    Users o|--o{ Trainer_Applications : reviews
    Users ||--o{ Trainer_Connection_Requests : submits
    Trainers ||--o{ Trainer_Connection_Requests : receives
    Users ||--o{ Trainer_Member_Comments : receives
    Trainers ||--o{ Trainer_Member_Comments : writes
    Users ||--o{ Trainer_Member_Plans : receives
    Trainers ||--o{ Trainer_Member_Plans : assigns
    Users {
        int user_id PK
        string email
        boolean is_admin
    }
    Devices {
        int device_id PK
        int user_id FK
        string model
    }
    Health_Readings {
        int reading_id PK
        int device_id FK
        datetime date_time
    }
    Workouts {
        int workout_id PK
        int user_id FK
    }
    Trainers {
        int trainer_id PK
        string qualification_reference
    }
    Trainer_Access {
        int user_id PK, FK
        int trainer_id PK, FK
        date access_start
        date access_end
    }
    Trainer_Connection_Requests {
        int request_id PK
        int user_id FK
        int trainer_id FK
        string status
    }
    Trainer_Member_Comments {
        int comment_id PK
        int user_id FK
        int trainer_id FK
    }
    Trainer_Member_Plans {
        int plan_id PK
        int user_id FK
        int trainer_id FK
        string status
    }
    Trainer_Applications {
        int application_id PK
        int reviewed_by_user_id FK
        string status
    }
```
