# Locked In — API Specification

**Base URL:** `http://YOUR_SERVER_IP:PORT` (local: `http://localhost:8000`)

## Conventions

- All request and response bodies are JSON.
- **Times** are Unix timestamps in seconds (e.g. `1796250000`). The server sets every time itself; the app never sends one.
- **Durations** (`minutes`, `minutes_today`, etc.) are whole minutes, calculated on each request.
- **"Today"** starts at midnight Eastern time. **"This week"** starts Monday at midnight Eastern.
- **Usernames** are trimmed and lowercased, so `"Dylan "` and `"dylan"` are the same user.
- **Errors** always look like this:

```json
{ "error": "User not found" }
```

## Routes at a glance

| # | Method | Route | Purpose |
|---|---|---|---|
| 1 | POST | `/api/users/` | Create a user |
| 2 | GET | `/api/users/<user_id>/` | Get a user |
| 3 | POST | `/api/users/<user_id>/follow/` | Follow someone |
| 4 | DELETE | `/api/users/<user_id>/follow/` | Unfollow someone |
| 5 | POST | `/api/sessions/` | Start a session (lock in) |
| 6 | POST | `/api/sessions/<session_id>/end/` | End a session |
| 7 | GET | `/api/users/<user_id>/feed/` | Today's feed from people you follow |
| 8 | GET | `/api/users/<user_id>/leaderboard/?period=today\|week` | Leaderboard |
| 9 | GET | `/api/users/<user_id>/stats/` | Your stats |
| 10 | GET | `/api/users/<user_id>/table/` | Live status of people you follow |

---

## 1. Create a user

`POST /api/users/`

**Request**
```json
{ "username": "dylan" }
```

**Response `201`**
```json
{ "id": 1, "username": "dylan" }
```

| Code | Error |
|---|---|
| 400 | `Missing username` |
| 400 | `Username is already taken` |

---

## 2. Get a user

`GET /api/users/<user_id>/`

**Response `200`**
```json
{
  "id": 1,
  "username": "dylan",
  "following_count": 4,
  "followers_count": 3
}
```

| Code | Error |
|---|---|
| 404 | `User not found` |

---

## 3. Follow someone

`POST /api/users/<user_id>/follow/`

`user_id` is the person doing the following. The body names who they want to follow.

**Request**
```json
{ "username": "alex" }
```

**Response `201`**
```json
{ "follower_id": 1, "followed_id": 2, "username": "alex" }
```

| Code | Error |
|---|---|
| 404 | `User not found` |
| 400 | `Missing username` |
| 404 | `No user with that username` |
| 400 | `You can't follow yourself` |
| 400 | `You already follow this user` |

---

## 4. Unfollow someone

`DELETE /api/users/<user_id>/follow/`

**Request**
```json
{ "username": "alex" }
```

**Response `200`**
```json
{ "follower_id": 1, "followed_id": 2, "username": "alex" }
```

| Code | Error |
|---|---|
| 404 | `User not found` |
| 400 | `Missing username` |
| 404 | `No user with that username` |
| 404 | `You don't follow this user` |

---

## 5. Start a session (lock in)

`POST /api/sessions/`

**Request**
```json
{ "user_id": 1, "subject": "CS 2110", "note": "A3 debugging" }
```

- `subject` and `note` are optional. Empty strings become `null`, and long values are cut to 30 and 60 characters.
- If the user already has an active session, the server ends it first, then starts the new one.

**Response `201`**
```json
{
  "id": 12,
  "user_id": 1,
  "subject": "CS 2110",
  "note": "A3 debugging",
  "status": "active",
  "started_at": 1796250000,
  "ended_at": null,
  "minutes": 0
}
```

| Field | Notes |
|---|---|
| `status` | `"active"` while studying, `"ended"` after route 6 |
| `started_at` | Unix timestamp, set by the server |
| `ended_at` | `null` until the session ends |
| `minutes` | Length so far if active, total length if ended |

| Code | Error |
|---|---|
| 400 | `Missing user_id` |
| 404 | `User not found` |

---

## 6. End a session

`POST /api/sessions/<session_id>/end/`

No request body.

**Response `200`**
```json
{
  "id": 12,
  "user_id": 1,
  "subject": "CS 2110",
  "note": "A3 debugging",
  "status": "ended",
  "started_at": 1796250000,
  "ended_at": 1796255400,
  "minutes": 90
}
```

| Code | Error |
|---|---|
| 404 | `Session not found` |
| 400 | `Session already ended` |

---

## 7. Feed

`GET /api/users/<user_id>/feed/`

Today's sessions from people you follow. Live sessions come first (longest-running first), followed by up to 20 ended sessions (most recently finished first). Each item has the same fields as a session from route 5, plus `username`.

**Response `200`**
```json
{
  "feed": [
    {
      "id": 51, "user_id": 3, "username": "cat",
      "subject": "ECON 2801", "note": "pset 6",
      "status": "active", "started_at": 1796250000, "ended_at": null, "minutes": 40
    },
    {
      "id": 48, "user_id": 2, "username": "alex",
      "subject": "CS 2110", "note": "A3 debugging",
      "status": "ended", "started_at": 1796240000, "ended_at": 1796246120, "minutes": 102
    }
  ]
}
```

Returns `{"feed": []}` if you follow nobody or nobody has studied today.

| Code | Error |
|---|---|
| 404 | `User not found` |

---

## 8. Leaderboard

`GET /api/users/<user_id>/leaderboard/?period=today`

You plus everyone you follow, ranked by minutes studied. `period` is `today` (default) or `week`.

**Response `200`**
```json
{
  "period": "today",
  "rankings": [
    { "rank": 1, "id": 2, "username": "alex", "minutes": 160 },
    { "rank": 2, "id": 1, "username": "dylan", "minutes": 138 },
    { "rank": 3, "id": 3, "username": "cat", "minutes": 40 }
  ]
}
```

| Code | Error |
|---|---|
| 404 | `User not found` |
| 400 | `period must be today or week` |

---

## 9. Stats

`GET /api/users/<user_id>/stats/`

**Response `200`**
```json
{
  "today_minutes": 138,
  "week_minutes": 612,
  "streak_days": 4,
  "last_7_days": [
    { "day": "Sat", "minutes": 0 },
    { "day": "Sun", "minutes": 45 },
    { "day": "Mon", "minutes": 210 },
    { "day": "Tue", "minutes": 95 },
    { "day": "Wed", "minutes": 64 },
    { "day": "Thu", "minutes": 60 },
    { "day": "Fri", "minutes": 138 }
  ],
  "recent_sessions": [
    {
      "id": 12, "user_id": 1, "subject": "CS 2110", "note": "A3 debugging",
      "status": "ended", "started_at": 1796250000, "ended_at": 1796255400, "minutes": 90
    }
  ]
}
```

| Field | Notes |
|---|---|
| `streak_days` | Days in a row with any study time, counting back from today. If you haven't studied yet today, yesterday's streak still counts. |
| `last_7_days` | Oldest to today, labeled by weekday |
| `recent_sessions` | Up to 3 ended sessions, newest first |

| Code | Error |
|---|---|
| 404 | `User not found` |

---

## 10. Table (live status)

`GET /api/users/<user_id>/table/`

Up to 5 people you follow, sorted: studying (longest session first) → idle (most recently finished first) → not today.

**Response `200`**
```json
{
  "me": {
    "id": 1, "username": "dylan", "status": "idle",
    "subject": null, "note": null, "started_at": null,
    "minutes_today": 138, "session_id": null
  },
  "seats": [
    {
      "id": 2, "username": "alex", "status": "studying",
      "subject": "CS 2110", "note": "A3 debugging",
      "started_at": 1796250000, "minutes_today": 160
    },
    {
      "id": 4, "username": "ben", "status": "idle",
      "subject": null, "note": null, "started_at": null, "minutes_today": 45
    }
  ],
  "studying_count": 1,
  "following_count": 2,
  "extra_studying": 0
}
```

| Field | Notes |
|---|---|
| `status` | `"studying"` (active session), `"idle"` (studied today, not now) or `"not_today"` |
| `subject`, `note`, `started_at` | Only filled in when `status` is `"studying"`, otherwise `null` |
| `minutes_today` | Total minutes since midnight, including a live session |
| `me` | Your own entry, plus `session_id` (your active session's id, or `null`) so the app can end a session it lost track of |
| `seats` | Up to 5 people you follow |
| `studying_count` | How many people you follow are studying now |
| `following_count` | How many people you follow |
| `extra_studying` | Studying people who didn't fit in the 5 seats |

| Code | Error |
|---|---|
| 404 | `User not found` |
