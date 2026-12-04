# Locked In Backend

Locked In is a study app that times both your study sessions and for seeing what your friends are working on and for how long. This repository contains the API for users, follows, study sessions, the table, feed, leaderboard, and personal stats.

The backend uses Python, Flask, SQLAlchemy, and SQLite. The demo runs in Docker on a Google Cloud VM.

## Run locally

From the project directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

The server listens at `http://localhost:8000`. The SQLite database is created in `instance/lockedin.db`.

## Demo data

`seed.py` adds demo users and study sessions to the local database:

```bash
python seed.py
```

The script links newly created demo users to the account named `user`, if that account already exists. See `seed.py` for the data and reset behavior. The deployed VM has its own separate database.

## API

The deployed demo is at `http://34.21.16.200`. See [API.md](API.md) for endpoints, request bodies, and response examples.

This is a demo backend. It does not yet provide authentication or HTTPS, and its development server is not intended for production use.
