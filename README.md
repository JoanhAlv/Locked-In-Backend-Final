# Locked In

**Study together, even when you're apart.** See who's locked in right now, and race your friends up the leaderboard!

Demo video: [link](https://www.youtube.com/watch?v=nKXENnIK0MY)

Design: Anna Loof
Android: Timothy So
Backend: Joanh Alvarez, Dylan Chen

## [Android Repository](https://github.com/sotimothy889/touchdown-study)
---

## Table of Contents

- [Description](#description)
- [Tech Stack](#tech-stack)
- [Database Schema](#database-schema)
- [API Endpoints](#api-endpoints)
- [How We Meet the Requirements](#how-we-meet-the-requirements)
- [Additional Notes](#additional-notes)

---

## Description

Most study apps track you alone. **Locked In** makes studying social. Follow your friends and see who's studying right now, what they're working on, and how long they've been at it.

- **Lock in:** start a study session with an optional subject and note (e.g. "CS 2110 · A3 debugging"), and end it when you're done.
- **Feed:** today's sessions from people you follow, with live sessions first and finished ones after.
- **Leaderboard:** you and everyone you follow, ranked by minutes studied today or this week.
- **Stats:** your totals for today and this week, your daily streak, minutes for each of the last 7 days, and your recent sessions.
- **Follows:** one-way follows by username, so there are no friend requests to wait on.

---

## Tech Stack

- **Flask:** API routes
- **SQLAlchemy + SQLite:** models, relationships and storage
- **Docker + Google Cloud:** containerized and deployed on a VM
- **Android (Kotlin / Jetpack Compose):** frontend

---

## Database Schema

| Table | Columns | Purpose |
|---|---|---|
| `users` | `id`, `username` (unique) | Everyone in the app |
| `sessions` | `id`, `user_id`, `subject`, `note`, `status`, `started_at`, `ended_at` | One row per lock-in |
| `follows` | `follower_id`, `followed_id` | One row per follow |

### Relationships

- **Users → Sessions (one-to-many):** a user has many study sessions, and each session belongs to one user. Deleting a user deletes their sessions.
- **Users ↔ Users via `follows` (self-referential many-to-many):** a user can follow many users and be followed by many. Both foreign keys point at `users`, so `User.following` and `User.followers` are two mirrored relationships on the same model.

### How time works

The server stamps `started_at` when a session starts and `ended_at` when it ends, as Unix timestamps. Durations are never stored. They're calculated from those two times on each request, or from "now" for a live session. The app runs its live timers from `started_at` and refreshes about every 30 seconds. "Today" and "this week" use Eastern time, so days reset at midnight in Ithaca.

---

## API Endpoints

Full request and response details are in the [API spec](API.md).

### Users
- `POST /api/users/`: create a user
- `GET /api/users/<id>/`: get a user, with follower and following counts

### Follows
- `POST /api/users/<id>/follow/`: follow someone by username
- `DELETE /api/users/<id>/follow/`: unfollow someone by username

### Sessions
- `POST /api/sessions/`: start a session (lock in)
- `POST /api/sessions/<id>/end/`: end a session

### Social and stats
- `GET /api/users/<id>/feed/`: today's sessions from people you follow, live ones first
- `GET /api/users/<id>/leaderboard/?period=today|week`: ranked minutes for you and everyone you follow
- `GET /api/users/<id>/stats/`: today and week totals, streak, last 7 days, recent sessions
- `GET /api/users/<id>/table/`: live status (studying, idle or not today) of the people you follow

---

## How We Meet the Requirements

| Requirement | How Locked In meets it |
|---|---|
| At least 4 routes | 10 routes |
| At least one GET | `/feed/`, `/leaderboard/`, `/stats/`, `/table/`, `GET /users/<id>/` |
| At least one POST | Create user, follow, start session, end session |
| At least one DELETE | `DELETE /api/users/<id>/follow/` (unfollow) |
| At least 2 tables with a relationship | `users`, `sessions`, `follows`: one-to-many (users → sessions) and self-referential many-to-many (`follows`) |
| API specification | [API.md](API.md), also submitted as a PDF |
| Deployment | Docker image on Docker Hub (`DOCKERHUB_IMAGE`), running on a Google Cloud VM |

---

## Additional Notes

- **Validation:** every route returns `{"error": "..."}` with a 400 or 404 on bad input. Examples: a taken or empty username, following yourself, following someone twice, and ending a session that already ended.
- **One live session per user:** if you lock in while a session is still active (for example, the app closed before you ended it), the server ends the old session first.
- **Calculated, not stored:** live status, daily and weekly totals, rankings and streaks are all computed from session data on each request.
- **Server owns the clock:** start and end times are set by the server, never by the phone, so study hours can't be faked.
- **Extra iOS demo:** alongside the Android app, we built an iOS version on the same backend and database to explore a more social, interactive direction for future versions.

### Run locally

```
pip install -r requirements.txt
python app.py
```

Server runs on `http://localhost:8000`.

### Future work

- Cornell Google sign-in (netid as username)
- Pinned seats / custom study tables for classes and friend groups
- Weekly Wrapped and badges
- Nudges for friends who haven't studied yet
