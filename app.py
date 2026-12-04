import json
import time
from datetime import datetime, timedelta, timezone

from db import db, User, StudySession
from flask import Flask, request, jsonify

app = Flask(__name__)
db_filename = "lockedin.db"

app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///%s" % db_filename
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ECHO"] = True

db.init_app(app)
with app.app_context():
    db.create_all()


# generalized response formats
def success_response(data, code=200):
    return jsonify(data), code


def failure_response(message, code=404):
    return jsonify(error=message), code


# -- TIME HELPERS --------------------------------------------------

# Cornell time (EST). "Today" and "this week" are based on Ithaca's clock, not UTC
EASTERN = timezone(timedelta(hours=-5))


def start_of_today():
    """
    Returns the Unix timestamp for 12:00am today (Eastern)
    """
    now = datetime.now(EASTERN)
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return int(midnight.timestamp())


def start_of_week():
    """
    Returns the Unix timestamp for 12:00am this Monday (Eastern)
    """
    today = datetime.fromtimestamp(start_of_today(), EASTERN)
    monday = today - timedelta(days=today.weekday())
    return int(monday.timestamp())


def minutes_since(user, since):
    """
    Adds up all of a user's study minutes from sessions that started at or after `since`
    """
    return sum(s.minutes() for s in user.sessions if s.started_at >= since)


def last_ended_at(user):
    """
    Returns when the user's most recent ended session finished (0 if never)
    """
    ended = [s.ended_at for s in user.sessions if s.ended_at is not None]
    return max(ended) if ended else 0


def seat(user):
    """
    Builds one seat for the table: who they are, their status, and what they're studying
    status is "studying", "idle" (studied today), or "not_today"
    """
    active = user.active_session()
    minutes_today = minutes_since(user, start_of_today())

    if active is not None:
        status = "studying"
    elif minutes_today > 0:
        status = "idle"
    else:
        status = "not_today"

    return {
        "id": user.id,
        "username": user.username,
        "status": status,
        "subject": active.subject if active else None,
        "note": active.note if active else None,
        "started_at": active.started_at if active else None,
        "minutes_today": minutes_today
    }


# -- USER ROUTES ---------------------------------------------------

@app.route("/api/users/", methods=["POST"])
def create_user():
    """
    Endpoint for creating a new user
    """
    body = json.loads(request.data)
    username = body.get("username")

    if not username:  # catches missing (None) AND empty ("")
        return failure_response("Missing username", 400)

    username = username.strip().lower()  # "Dylan " and "dylan" count as the same

    # username has to be unique
    if User.query.filter_by(username=username).first() is not None:
        return failure_response("Username is already taken", 400)

    new_user = User(username=username)  # create user object
    db.session.add(new_user)  # add it to the users table
    db.session.commit()

    return success_response(new_user.serialize(), 201)


@app.route("/api/users/<int:user_id>/")
def get_user(user_id):
    """
    Endpoint for getting a user by id
    """
    user = User.query.filter_by(id=user_id).first()  # returns a single user object
    if user is None:  # the user couldn't be found
        return failure_response("User not found")

    data = user.serialize()
    data["following_count"] = len(user.following)
    data["followers_count"] = len(user.followers)
    return success_response(data)


# -- FOLLOW ROUTES -------------------------------------------------

@app.route("/api/users/<int:user_id>/follow/", methods=["POST"])
def follow_user(user_id):
    """
    Endpoint for following someone by username
    """
    user = User.query.filter_by(id=user_id).first()
    if user is None:
        return failure_response("User not found")

    body = json.loads(request.data)
    username = body.get("username")
    if not username:
        return failure_response("Missing username", 400)

    other = User.query.filter_by(username=username.strip().lower()).first()
    if other is None:
        return failure_response("No user with that username")

    if other.id == user.id:
        return failure_response("You can't follow yourself", 400)

    if other in user.following:
        return failure_response("You already follow this user", 400)

    user.following.append(other)  # adds a row to follows_table
    db.session.commit()

    return success_response({
        "follower_id": user.id,
        "followed_id": other.id,
        "username": other.username
    }, 201)


@app.route("/api/users/<int:user_id>/follow/", methods=["DELETE"])
def unfollow_user(user_id):
    """
    Endpoint for unfollowing someone by username
    """
    user = User.query.filter_by(id=user_id).first()
    if user is None:
        return failure_response("User not found")

    body = json.loads(request.data)
    username = body.get("username")
    if not username:
        return failure_response("Missing username", 400)

    other = User.query.filter_by(username=username.strip().lower()).first()
    if other is None:
        return failure_response("No user with that username")

    if other not in user.following:
        return failure_response("You don't follow this user")

    user.following.remove(other)  # deletes the row from follows_table
    db.session.commit()

    return success_response({
        "follower_id": user.id,
        "followed_id": other.id,
        "username": other.username
    })


# -- SESSION ROUTES ------------------------------------------------

@app.route("/api/sessions/", methods=["POST"])
def start_session():
    """
    Endpoint for starting a study session (Lock in)
    """
    body = json.loads(request.data)
    user_id = body.get("user_id")

    if user_id is None:  # ids are integers, so use "is None"
        return failure_response("Missing user_id", 400)

    user = User.query.filter_by(id=user_id).first()
    if user is None:
        return failure_response("User not found")

    # subject and note are optional: empty strings become None, long ones get cut
    subject = (body.get("subject") or "").strip()[:30] or None
    note = (body.get("note") or "").strip()[:60] or None

    now = int(time.time())
    for active in StudySession.query.filter_by(user_id=user.id, status="active").all():
        active.status = "ended"
        active.ended_at = now

    new_session = StudySession(user_id=user.id, subject=subject, note=note)
    new_session.started_at = now
    db.session.add(new_session)
    db.session.commit()

    return success_response(new_session.serialize(), 201)


@app.route("/api/sessions/<int:session_id>/end/", methods=["POST"])
def end_session(session_id):
    """
    Endpoint for ending a study session
    """
    study_session = StudySession.query.filter_by(id=session_id).first()
    if study_session is None:
        return failure_response("Session not found")

    if study_session.status == "ended":
        return failure_response("Session already ended", 400)

    study_session.status = "ended"
    study_session.ended_at = int(time.time())  # the server sets the time, never the phone
    db.session.commit()

    return success_response(study_session.serialize())


# -- TABLE / LEADERBOARD / STATS ROUTES ----------------------------

STATUS_ORDER = {"studying": 0, "idle": 1, "not_today": 2}


@app.route("/api/users/<int:user_id>/table/")
def get_table(user_id):
    """
    Endpoint for the round table: up to 5 people you follow,
    sorted studying (longest first) -> idle (most recent first) -> not today
    """
    user = User.query.filter_by(id=user_id).first()
    if user is None:
        return failure_response("User not found")

    seats = []
    for other in user.following:
        s = seat(other)
        if s["status"] == "studying":
            tiebreak = s["started_at"]  # earlier start = studying longer = first
        elif s["status"] == "idle":
            tiebreak = -last_ended_at(other)  # most recently finished = first
        else:
            tiebreak = 0
        seats.append((STATUS_ORDER[s["status"]], tiebreak, s))

    seats.sort(key=lambda x: (x[0], x[1]))
    seats = [s for _, _, s in seats]

    studying_count = len([s for s in seats if s["status"] == "studying"])

    # Only your own entry gets the session id, so the app can end a session
    # it lost track of (e.g. after a restart). Other people's ids stay private.
    me = seat(user)
    active = user.active_session()
    me["session_id"] = active.id if active else None

    return success_response({
        "me": me,
        "seats": seats[:5],
        "studying_count": studying_count,
        "following_count": len(seats),
        "extra_studying": max(0, studying_count - 5)
    })


@app.route("/api/users/<int:user_id>/leaderboard/")
def get_leaderboard(user_id):
    """
    Endpoint for the leaderboard: you + everyone you follow, ranked by minutes
    ?period=today (default) or ?period=week
    """
    user = User.query.filter_by(id=user_id).first()
    if user is None:
        return failure_response("User not found")

    period = request.args.get("period", "today")
    if period == "today":
        since = start_of_today()
    elif period == "week":
        since = start_of_week()
    else:
        return failure_response("period must be today or week", 400)

    people = [user] + list(user.following)
    rankings = []
    for p in people:
        rankings.append({
            "id": p.id,
            "username": p.username,
            "minutes": minutes_since(p, since)
        })

    rankings.sort(key=lambda r: r["minutes"], reverse=True)  # most minutes first
    for i, r in enumerate(rankings):
        r["rank"] = i + 1

    return success_response({"period": period, "rankings": rankings})


@app.route("/api/users/<int:user_id>/stats/")
def get_stats(user_id):
    """
    Endpoint for the You page: today, this week, streak, last 7 days, recent sessions
    """
    user = User.query.filter_by(id=user_id).first()
    if user is None:
        return failure_response("User not found")

    today_start = start_of_today()
    day = 24 * 60 * 60

    # minutes for each of the last 7 days, oldest -> today
    last_7_days = []
    for i in range(6, -1, -1):
        day_start = today_start - i * day
        day_end = day_start + day
        minutes = sum(s.minutes() for s in user.sessions
                      if day_start <= s.started_at < day_end)
        label = datetime.fromtimestamp(day_start, EASTERN).strftime("%a")  # "Mon", "Tue"...
        last_7_days.append({"day": label, "minutes": minutes})

    # streak = days in a row with study time, counting back from today
    # (if you haven't studied yet today, the streak from yesterday still counts)
    streak = 0
    day_start = today_start
    if minutes_since(user, today_start) == 0:
        day_start -= day
    while True:
        studied = any(day_start <= s.started_at < day_start + day for s in user.sessions)
        if not studied:
            break
        streak += 1
        day_start -= day

    # last 3 ended sessions, newest first
    ended = [s for s in user.sessions if s.status == "ended"]
    ended.sort(key=lambda s: s.ended_at, reverse=True)

    return success_response({
        "today_minutes": minutes_since(user, today_start),
        "week_minutes": minutes_since(user, start_of_week()),
        "streak_days": streak,
        "last_7_days": last_7_days,
        "recent_sessions": [s.serialize() for s in ended[:3]]
    })

# -- FEED ROUTE ----------------------------------------------------

@app.route("/api/users/<int:user_id>/feed/")
def get_feed(user_id):
    """
    Endpoint for the Home feed: today's sessions from people you follow
    live sessions first (longest first), then ended ones (most recent first)
    """
    user = User.query.filter_by(id=user_id).first()
    if user is None:
        return failure_response("User not found")

    today_start = start_of_today()
    live = []
    ended = []

    for other in user.following:
        for s in other.sessions:
            if s.started_at < today_start:
                continue  # only today's sessions
            item = s.serialize()
            item["username"] = other.username  # so the app can show who it is
            if s.status == "active":
                live.append(item)
            else:
                ended.append(item)

    live.sort(key=lambda x: x["started_at"])                 # earliest start = studying longest
    ended.sort(key=lambda x: x["ended_at"], reverse=True)    # most recently finished first

    return success_response({"feed": live + ended[:20]})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
