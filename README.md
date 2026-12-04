# Locked In

**Tagline:** See who's studying. Lock in together.

## Public repositories

- Backend: [Locked In Backend Final](https://github.com/JoanhAlv/Locked-In-Backend-Final)
- Android Frontend:[Locked In Frontend](https://github.com/sotimothy889/touchdown-study)

## Screenshots

## About the app

Locked In helps you track your study sessions and see what your friends are working on. You can pick a username, follow people, and start a session with a subject and note if you want. The table and feed show what people you follow are doing, and the leaderboard compares study time for today or this week. You can also see your streak, the last seven days, and your recent sessions.

This repository contains the backend, built with Python, Flask, SQLAlchemy, and SQLite. The demo runs in Docker on a Google Cloud VM.

## Requirements

At least 4 routes: Our backend implements 10 API endpoints, including 5 GET, 4 POST, and 1 DELETE endpoint. These handle user creation, following and unfollowing users, starting and ending study sessions, and retrieving the study table, feed, leaderboard, and personal statistics.

At least 2 database tables with a relationship: Our database contains three tables: users, sessions, and follows. There is a one-to-many relationship between users and study sessions, as well as a many-to-many relationship between users through the follows table.

API specification: All implemented routes are documented in API.md, including HTTP methods, endpoint paths, request bodies, response examples, and error handling.
## Additional information for the grader

> The links, screenshots, and description above will be used for the Hack Challenge website to showcase final projects.

## Run locally

From the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

The server runs at `http://localhost:8000` and creates the SQLite database at `instance/lockedin.db`.

## Demo data

Run `python seed.py` to add demo users and study sessions to the local database. If an account named `user` already exists, the script links the new demo users to it. See `seed.py` for the data and reset behavior. The deployed VM has a separate database. (Demo data was created with Claude)

## API

The demo is at `http://34.21.16.200`. See [API.md](API.md) for endpoints, request bodies, and response examples.

This is a demo backend. It doesn't have authentication or HTTPS, and the development server isn't intended for production use.
