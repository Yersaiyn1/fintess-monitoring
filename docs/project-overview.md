# Fitness Monitoring project overview

## Problem and aim

People tracking fitness can have activity and health readings scattered between devices, files, and manual logs. They also need a way to share their progress with a fitness trainer for a limited time. The aim is to bring these readings and workouts into a single web application with member-initiated trainer connections.

## Objectives

1. Let a member register, sign in, and view their own weekly dashboard.
2. Save manual device readings and import supported Android Health Connect archives.
3. Record timed workouts and retrieve completed sessions by date and activity type.
4. Let members request a trainer connection. Once accepted, the trainer can review progress, give feedback, and assign plans. Either side can end the connection before it expires.
5. Let an administrator review and approve or reject trainer applications.

## Competitor analysis

| Competitor | What it does well | Limitation for this project | Fitness Monitoring approach |
| --- | --- | --- | --- |
| Apple Health | Aggregates data from Apple devices and compatible sources, supports manual entry and health sharing. | The documented experience centers on Apple devices. | Provides a browser interface, Android Health Connect archive import, and time-limited trainer connections, feedback, and plans. |
| Fitbit Charge 4 and Fitbit app | Automatically tracks activity, heart-rate and sleep metrics with a compatible tracker. | The documented automatic tracking flow depends on the tracker and Fitbit app. | Supports manually entered readings and a workflow for reviewing trainer applications. |

Sources: [Apple Health overview](https://support.apple.com/guide/iphone/intro-to-health-data-iphbb8259c61/ios), [Apple Health sharing](https://support.apple.com/guide/iphone/share-your-data-in-health-iph5ede58c3d/ios), [Fitbit Charge 4 manual](https://www.fitbit.com/content/assets/help/manuals/manual_charge_4_en_US.pdf).

## SWOT

| Strengths | Weaknesses |
| --- | --- |
| Manual and imported readings, workout analytics, goals linked to the member account, and separate member, trainer and administrator roles. | Trainer search is limited to connected members. Achievements reflect only the last seven days of recorded activity. |
| **Opportunities** | **Threats** |
| Expand translation coverage, broaden supported import formats, and improve access review and audit reporting. | Wearable export formats can change. Mishandled health readings or trainer verification files could expose sensitive information. |

## Architecture

```mermaid
flowchart LR
    Browser["Angular browser UI"] -->|"HTTP /api/v1 and bearer token"| API["FastAPI"]
    API -->|"SQLAlchemy / asyncpg"| DB[("PostgreSQL")]
    API -->|"Trainer verification files"| Private["Private file storage"]
```

[Use-case diagram](use-case-diagram.md) · [ER diagram](er-diagram.md)
