# API Reference

Base URL: `http://34.21.16.200/api`  
Local URL: `http://localhost:8000/api`

Send JSON request bodies with `Content-Type: application/json`. IDs are integers, timestamps are Unix seconds, and durations are whole minutes. Daily and weekly calculations use a fixed UTC−5 offset and don't adjust for daylight saving time. Sessions count toward the day or week they started, including their full duration.

## Users

| Method | Path | Description |
| --- | --- | --- |
| POST | `/users/` | Create a user |
| GET | `/users/{user_id}/` | Get a user and follower counts |
| POST | `/users/{user_id}/follow/` | Follow a user |
| DELETE | `/users/{user_id}/follow/` | Unfollow a user |

Create a user with:

```json
{ "username": "dylan" }
```

A successful request returns `201` and the new user:

```json
{ "id": 1, "username": "dylan" }
```

Follow and unfollow requests use the same body, for example `{ "username": "alex" }`. The `user_id` in the path belongs to the person following or unfollowing. A successful follow returns `201`; unfollow returns `200`.

## Sessions

| Method | Path | Description |
| --- | --- | --- |
| POST | `/sessions/` | Start a session |
| POST | `/sessions/{session_id}/end/` | End a session |

To start a session:

```json
{ "user_id": 1, "subject": "Biology", "note": "Reviewing for the exam" }
```

The response is `201`:

```json
{
  "id": 42,
  "user_id": 1,
  "subject": "Biology",
  "note": "Reviewing for the exam",
  "status": "active",
  "started_at": 1796181000,
  "ended_at": null,
  "minutes": 0
}
```

`subject` and `note` are optional and truncated to 30 and 60 characters. Starting a new session ends any active session for that user. To end a session, send a POST request to its `/end/` route with no body; the response contains the session with `status: "ended"` and an `ended_at` timestamp.

## Table, feed, and stats

| Method | Path | Description |
| --- | --- | --- |
| GET | `/users/{user_id}/table/` | The user and up to five followed users |
| GET | `/users/{user_id}/feed/` | Today's sessions from followed users |
| GET | `/users/{user_id}/leaderboard/?period=today` | Today's rankings |
| GET | `/users/{user_id}/leaderboard/?period=week` | This week's rankings |
| GET | `/users/{user_id}/stats/` | Study totals, streak, and recent sessions |

Example table response:

```json
{
  "me": {
    "id": 1, "username": "dylan", "status": "idle",
    "subject": null, "note": null, "started_at": null,
    "minutes_today": 30, "session_id": null
  },
  "seats": [
    {
      "id": 2, "username": "alex", "status": "studying",
      "subject": "Biology", "note": null,
      "started_at": 1796181000, "minutes_today": 12
    }
  ],
  "studying_count": 1,
  "following_count": 1,
  "extra_studying": 0
}
```

Seats are ordered by status: `studying`, `idle`, then `not_today`. `me.session_id` is the user's active session ID, or `null`. The counts describe followed users, and `extra_studying` counts those studying beyond the five displayed seats.

The leaderboard returns `{ "period": "today", "rankings": [...] }`; each ranking contains `id`, `username`, `minutes`, and `rank`. `period` defaults to `today` and can also be `week`.

Stats include `today_minutes`, `week_minutes`, `streak_days`, `last_7_days`, and `recent_sessions`. The seven days run from oldest to newest, and recent sessions include up to three ended sessions. The streak counts days with a session, starting from today or yesterday if today's total is zero.

The feed returns `{ "feed": [...] }`. Each item has the session fields above plus `username`. Active sessions appear first, followed by up to 20 ended sessions.

## Errors

Errors generally return `400` for an invalid request or `404` for a missing user or session:

```json
{ "error": "User not found" }
```

This is a demo API and doesn't have authentication or authorization. It trusts the IDs in requests.
