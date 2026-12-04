# Locked In – API Spec

Base URL: `http://<server-ip>/api` (we'll share the real IP once it's deployed)

**Rules for every route**

- Times are **Unix timestamps**: whole seconds since Jan 1 1970 (UTC), e.g. `1796181000`. In Kotlin: `Instant.ofEpochSecond(startedAt)`, or for the timer: `System.currentTimeMillis() / 1000 - startedAt` = seconds studied
- Durations are whole **minutes** (integers)
- If a value doesn't apply it's `null` – keys are never missing (make those fields nullable in your Kotlin data classes, e.g. `val startedAt: Long?`)
- Errors always look like `{ "error": "message" }` with status `400` (bad input) or `404` (not found)
- Seat `status` is always one of: `"studying"`, `"idle"`, `"not_today"`

The app should save the user's `id` from sign-up and use it in every URL below.

---

## 1. Create user (Sign up)
`POST /api/users/`

Request
```json
{ "username": "dylan" }
```
Response `201`
```json
{ "id": 1, "username": "dylan" }
```
Errors: `400` if username is empty or already taken.

---

## 2. Follow someone (You page → Follow box)
`POST /api/users/<id>/follow/`  (`<id>` = **your** id)

Request
```json
{ "username": "priya" }
```
Response `201`
```json
{ "follower_id": 1, "followed_id": 9, "username": "priya" }
```
Errors: `404` no user with that username · `400` already following / your own username.

---

## 3. Unfollow
`DELETE /api/users/<id>/follow/`  (`<id>` = **your** id)

Request
```json
{ "username": "priya" }
```
Response `200`
```json
{ "follower_id": 1, "followed_id": 9, "username": "priya" }
```
Errors: `404` if you weren't following them.

---

## 4. Start session (Lock in → Start session)
`POST /api/sessions/`

Request
```json
{ "user_id": 1, "subject": "ECON 2801", "note": "pset 6, Olin" }
```
`subject` (max 30 chars) and `note` (max 60 chars) are optional – send `null` or leave out.

Response `201`
```json
{
  "id": 42,
  "user_id": 1,
  "subject": "ECON 2801",
  "note": "pset 6, Olin",
  "status": "active",
  "started_at": 1796181000,
  "ended_at": null,
  "minutes": 0
}
```
Errors: `404` user not found. Starting a new session automatically ends any existing active session for that user.
**Save the session `id`** – you need it to end the session.

---

## 5. End session (Lock in → End session)
`POST /api/sessions/<id>/end/`  (`<id>` = **session** id)

Request: no body

Response `200`
```json
{
  "id": 42,
  "user_id": 1,
  "subject": "ECON 2801",
  "note": "pset 6, Olin",
  "status": "ended",
  "started_at": 1796181000,
  "ended_at": 1796184900,
  "minutes": 65
}
```
Errors: `404` session not found · `400` already ended.

---

## 6. Get table (Table home + live table on Lock in)
`GET /api/users/<id>/table/`

Response `200`
```json
{
  "me": {
    "id": 1, "username": "dylan", "status": "idle",
    "subject": null, "note": null, "started_at": null, "minutes_today": 138
  },
  "seats": [
    {
      "id": 2, "username": "alex", "status": "studying",
      "subject": "CS 2110", "note": "A3 debugging, send help",
      "started_at": 1796176920, "minutes_today": 160
    },
    {
      "id": 5, "username": "ben", "status": "idle",
      "subject": null, "note": null, "started_at": null, "minutes_today": 130
    },
    {
      "id": 7, "username": "maya", "status": "not_today",
      "subject": null, "note": null, "started_at": null, "minutes_today": 0
    }
  ],
  "studying_count": 3,
  "following_count": 7,
  "extra_studying": 0
}
```

- `seats` has **at most 5** people, already sorted (studying → idle → not_today). Just draw them in order.
- Ticking timer = current time in seconds minus `started_at` for anyone with `status: "studying"`.
- Empty `seats` = new user who follows nobody → show "Follow someone" message.
- Center of table: `"<studying_count> of <following_count> locked in"`. If `extra_studying > 0`, show `"+N more"`.
- Re-fetch about every 30 seconds to see who started/stopped.

---

## 7. Get leaderboard
`GET /api/users/<id>/leaderboard/?period=today`  (or `period=week`)

Response `200`
```json
{
  "period": "today",
  "rankings": [
    { "rank": 1, "id": 2, "username": "alex",  "minutes": 160 },
    { "rank": 2, "id": 1, "username": "dylan", "minutes": 138 },
    { "rank": 3, "id": 5, "username": "ben",   "minutes": 130 }
  ]
}
```

- Includes you + everyone you follow, already sorted.
- Highlight your row by matching `id` to your saved id.

---

## 8. Get your stats (You page)
`GET /api/users/<id>/stats/`

Response `200`
```json
{
  "today_minutes": 138,
  "week_minutes": 863,
  "streak_days": 5,
  "last_7_days": [
    { "day": "Wed", "minutes": 95 },
    { "day": "Thu", "minutes": 140 },
    { "day": "Fri", "minutes": 60 },
    { "day": "Sat", "minutes": 0 },
    { "day": "Sun", "minutes": 180 },
    { "day": "Mon", "minutes": 210 },
    { "day": "Tue", "minutes": 138 }
  ],
  "recent_sessions": [
    {
      "id": 41, "user_id": 1, "subject": "ECON 2801", "note": "pset 6, Olin",
      "status": "ended", "started_at": 1796155800,
      "ended_at": 1796160900, "minutes": 85
    }
  ]
}
```

- `last_7_days` is always 7 items, oldest → today. `day` is the short weekday label for the bar chart.
- `recent_sessions` is the last 3 ended sessions, newest first, same shape as route 5.

---

## Which screen uses what

| Screen | Routes |
|---|---|
| Sign up | 1 |
| Table (home) | 6 |
| Lock in | 4, 5, 6 |
| Leaderboard | 7 |
| You | 8, 2, 3 |
