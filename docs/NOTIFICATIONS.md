# Member notifications

Open the bell from the member dashboard to see new achievements, reminders for trainer access expiring in one to seven days, and new trainer feedback. Members can mark individual items or all items as read. Access reminders are tied to the expiry date, so a renewed connection can produce a new reminder.

The inbox checks the same seven days of activity as the Goals page. Each achievement produces one notification per account. The notification and its read status remain in the inbox after the activity leaves that seven-day window.

## Local demo

1. Set up the local database with `python scripts/setup_db.py --seed` from `backend/`.
2. Start FastAPI and Angular using the [README](../README.md#how-to-run).
3. Sign in as a seeded member using the credentials printed on first seed. To see feedback notifications, sign in as a connected trainer in a separate session, leave feedback, and reopen the member inbox.

## API

The inbox uses the member identity from the bearer token.

- `GET /api/v1/notifications/inbox` lists achievements, access reminders, and trainer feedback.
- `POST /api/v1/notifications/inbox/{notification_id}/read` marks one item as read.
- `POST /api/v1/notifications/inbox/read-all` marks all inbox items as read.
