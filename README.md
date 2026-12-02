# Locked In – Backend

Study with the people you follow. Open the app and see who's already locked in at your table, with live timers, what they're working on, and a leaderboard of who's studied the most today and this week.

## Tech
Python · Flask · Flask-SQLAlchemy · SQLite · Docker · Google Cloud

## Database (3 tables)
| Table | What it stores | Relationship |
|---|---|---|
| `users` | id, username | one user → many sessions |
| `sessions` | subject, note, status, started_at, ended_at, user_id | many sessions → one user |
| `follows` | follower_id, followed_id | users ↔ users (self-referential many-to-many) |

## Routes
| Method | Route | Purpose |
|---|---|---|
| POST | `/api/users/` | create a user |
| GET | `/api/users/<id>/` | get a user (with follower/following counts) |
| POST | `/api/users/<id>/follow/` | follow someone by username |
| DELETE | `/api/users/<id>/follow/` | unfollow |
| POST | `/api/sessions/` | start a study session (lock in) |
| POST | `/api/sessions/<id>/end/` | end a session |
| GET | `/api/users/<id>/table/` | the live round table |
| GET | `/api/users/<id>/leaderboard/?period=today\|week` | leaderboard |
| GET | `/api/users/<id>/stats/` | today, week, streak, last 7 days, recent sessions |

Full request/response examples: [API.md](API.md)

## Backend highlights
- **Users following users:** a self-referential many-to-many through a join table
- **Calculated, not stored:** live status, table ranking (studying → idle → not today), daily/weekly totals and streaks are all computed from session data
- **Server owns the clock:** the phone never sends times, so study hours can't be faked; one active session per user
- **Deployed** with Docker on Google Cloud

## Run locally
```
pip install -r requirements.txt
python app.py
```
Server runs on `http://localhost:8000`.

## Future work
- Cornell Google sign-in (netid as username)
- Pinned seats / custom study tables for classes and friend groups
- Weekly Wrapped and badges
