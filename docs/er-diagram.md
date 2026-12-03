# Fitness Monitoring ER diagram

The diagram shows the main application entities in [the schema](../database/schema.sql). The two foreign keys in Doctor Access form its composite primary key.

```mermaid
erDiagram
    Users ||--o{ Devices : owns
    Devices ||--o{ Health_Readings : records
    Users ||--o{ Workouts : completes
    Users ||--o{ Doctor_Access : grants
    Doctors ||--o{ Doctor_Access : receives
    Users o|--o{ Doctor_Applications : reviews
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
    Doctors {
        int doctor_id PK
        string license_number
    }
    Doctor_Access {
        int user_id PK, FK
        int doctor_id PK, FK
        date access_start
        date access_end
    }
    Doctor_Applications {
        int application_id PK
        int reviewed_by_user_id FK
        string status
    }
```
