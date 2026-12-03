# To Do Main

## General

- [x] **Activity** — Validate heart rate and blood pressure on the form and API.
- [x] **Activity** — Block repeat submissions while a reading is being saved. The API rejects duplicate timestamps for a device.
- [x] **Localization** - Add more language support (Kazakh/Russian/English).
- [x] **Goals** — Store targets on the member account. Members can copy previous browser targets into the editor and save them to the account.
- [x] **Trainer portal** — Overview, members, profile, and settings are available. Trainer access and notification tests now use trainer accounts.
- [x] **Profile** — Use a single Profile heading.
- [x] **Achievements** — Show the last seven days of progress toward 10,000 steps in a day, 500 kcal in a day, and 150 active minutes.


## Mobile

- [x] **Activity** — Provide touch-friendly increase and decrease buttons for pulse, steps, and calories.

Apply the new database migration from `backend/` with `python -m alembic upgrade head` before starting the updated API.
