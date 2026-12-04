"""
Adds dummy users, plus a week of study sessions for them, to the local database.
Safe to run more than once: existing users are skipped, and a user who already
has sessions doesn't get more (their subjects and notes are updated to match
this file, but times are left alone).

If the main account (MAIN_USER, "user") exists, each newly added user is followed by it
(so they show up in the app), and the ones marked follows_me follow it back.
Follows are only added for users this run creates, so an unfollow sticks.

    ./venv/bin/python seed.py            # add anything missing
    ./venv/bin/python seed.py --reset    # redo the dummy users' sessions so times start fresh

--reset only deletes sessions of the dummy users listed below (never yours, and
never follows), then adds them again starting from now.

Live sessions keep running until they're ended (POST /api/sessions/<id>/end/),
or until you delete instance/lockedin.db and seed again.
"""
import logging
import sys
import time

logging.disable(logging.INFO)  # app.py turns on SQL logging when it loads; keep this script's output readable

from app import app, start_of_today
from db import db, User, StudySession

MIN = 60
HOUR = 60 * MIN
DAY = 24 * HOUR

# For each user: past sessions as (days_ago, start_hour, minutes, subject, note),
# and what they're doing today.
DUMMY_USERS = {
    "Anna": {
        "past": [
            (1, 19, 95, "CS 3110", "pset 5 pls"),
            (2, 14, 60, "CS 3110", None),
            (2, 20, 45, "MATH 2930", "diff eq hw"),
            (3, 16, 120, "CS 3110", "prelim thurs 😭"),
            (4, 21, 50, "MATH 2930", None),
            (5, 13, 75, "CS 3110", None),
        ],
        "today_done": None,
        "live": (47, "working on designs", "figma mockups for crit tmrw"),  # (minutes ago, subject, note)
    },
    "Timothy": {
        "past": [
            (1, 15, 80, "ECE 2300", "lab report due tn"),
            (1, 21, 40, "MATH 2940", None),
            (3, 18, 110, "ECE 2300", None),
            (6, 11, 65, "MATH 2940", "eigenvalues review"),
        ],
        "today_done": None,
        "live": (18, "linear alg lock in", "hw 9, almost done"),
    },
    "Dummy": {
        "past": [
            (1, 17, 55, "ECON 1110", None),
            (2, 10, 90, "CHEM 2090", "prelim 2 tmrw"),
            (4, 19, 70, "ECON 1110", "ps3"),
            (5, 20, 35, "CHEM 2090", None),
        ],
        "today_done": (55, "econ pset w/ the squad", "olin 2nd floor"),  # (minutes, subject, note[, ended minutes ago])
        "live": None,
    },
    # Was "fanhao" in the database; renamed to marcus.
    "Joanh": {
        "past": [
            (1, 15, 80, "ECE 2300", "lab 6 writeup"),
            (3, 18, 110, "ECE 2300", None),
            (5, 20, 50, "MATH 2940", None),
        ],
        "today_done": None,
        "live": (33, "cs 2800 grind", "due at midnight dont talk to me"),
    },
    # Long live session, studies every day: the one to chase.
    "James": {
        "past": [
            (1, 10, 150, "CS 2110", "a4 debugging"),
            (2, 13, 120, "CS 2110", None),
            (3, 9, 90, "PSYCH 1101", "ch 7 reading"),
            (4, 14, 160, "CS 2110", "prelim review, send help"),
            (5, 16, 80, "PSYCH 1101", None),
            (6, 11, 110, "CS 2110", None),
        ],
        "today_done": None,
        "live": (135, "studying for interview", "a little nervous"),
        "follows_me": True,
    },
    # Just locked in.
    "Laura": {
        "past": [
            (1, 20, 45, "BIO 1350", None),
            (3, 19, 60, "CHEM 2070", "prelab"),
        ],
        "today_done": None,
        "live": (6, "painting sesh", "trying watercolor for the first time"),
    },
    # Done for today, finished a while ago.
    "Leo": {
        "past": [
            (1, 18, 70, "PHYS 2213", None),
            (2, 17, 85, "PHYS 2213", "e&m pset"),
            (5, 12, 40, "ENGL 1105", "essay draft"),
        ],
        "today_done": (40, "guitar sesh", "practicing for open mic at the libe cafe friday, still messing up the bridge every time", 60),
        "live": None,
    },
    # Short session today, 7-day streak.
    "Chloe": {
        "past": [(d, 9, 25 + 5 * d, "SPAN 2090", "vocab quiz fri" if d % 2 else None) for d in range(1, 7)],
        "today_done": (20, "reading before bed", "finishing my book", 15),
        "live": None,
        "follows_me": True,
    },
    # Big week, nothing today (streak broken).
    "Sam": {
        "past": [
            (1, 21, 180, "ORIE 3500", "group project ugh"),
            (2, 20, 140, "ORIE 3500", None),
            (4, 15, 95, "Dance", "learning a new routine"),
        ],
        "today_done": None,
        "live": None,
    },
    # --- More people live right now, not all of it homework ---
    "Jensen": {
        "past": [
            (1, 22, 200, "Hackathon", "hackathon day 1"),
            (2, 20, 90, "CS 3410", "a2 segfaults"),
        ],
        "today_done": None,
        "live": (150, "speaking to congress", "practicing saying great question senator"),
        "follows_me": True,
    },
    "Sherry": {
        "past": [
            (2, 15, 120, "Pottery", "wheel throwing"),
            (4, 16, 60, "ARTH 2000", None),
        ],
        "today_done": None,
        "live": (42, "painting w/ lofi on", "finishing a sunset piece"),
    },
    "Theo": {
        "past": [
            (1, 23, 75, "LeetCode", "neetcode 150"),
            (3, 22, 60, "LeetCode", "prepping for interviews"),
        ],
        "today_done": None,
        "live": (95, "watching one piece", "one more episode then leetcode"),
    },
    "Ziqi": {
        "past": [
            (1, 14, 130, "Thesis", "lit review"),
            (2, 13, 100, "Thesis", None),
            (5, 10, 80, "Thesis", "ch 2 edits"),
        ],
        "today_done": None,
        "live": (12, "gym session", "hitting legs"),
    },
    "Fan": {
        "past": [(3, 18, 60, "Gym", "leg day")],
        "today_done": None,
        "live": (28, "kpop rehearsal", "practicing for loco dance video"),
    },
    # Hasn't studied all week.
    "Omar": {
        "past": [],
        "today_done": None,
        "live": None,
    },
}


# The account you sign in with in the app. Its past sessions below give the You page a real week.
MAIN_USER = "user"

# Only added if the main account has nothing before today; --reset never touches these.
MAIN_PAST = [
    (1, 20, 85, "CS 3110", "ocaml pset"),
    (1, 14, 40, "Gym", None),
    (2, 19, 110, "Hackathon project", "lockedin app"),
    (3, 16, 55, "ECON 1110", "ps4"),
    (3, 22, 30, "Reading", None),
    (4, 13, 70, "CS 3110", "prelim review"),
    (5, 18, 45, "MATH 2940", None),
    (6, 11, 25, "Guitar", "just messing around"),
]


def add_session(user, subject, note, started_at, ended_at=None):
    s = StudySession(user_id=user.id, subject=subject, note=note)
    s.started_at = started_at  # the constructor stamps "now"; override for seed data
    if ended_at is not None:
        s.status = "ended"
        s.ended_at = ended_at
    db.session.add(s)


def seed_sessions(user, plan):
    now = int(time.time())
    today = start_of_today()
    # Anything meant to count as "today" has to start after midnight Eastern,
    # so clamp to the time that has actually passed today.
    since_midnight = now - today

    for days_ago, hour, minutes, subject, note in plan["past"]:
        start = today - days_ago * DAY + hour * HOUR
        add_session(user, subject, note, start, start + minutes * MIN)

    if plan["today_done"] and since_midnight > 10 * MIN:
        minutes, subject, note, *rest = plan["today_done"]
        ended_ago = rest[0] if rest else 3
        end = max(today + 2 * MIN, now - ended_ago * MIN)
        start = max(today + MIN, end - minutes * MIN)
        add_session(user, subject, note, start, end)

    if plan["live"]:
        minutes_ago, subject, note = plan["live"]
        start = max(today + MIN, now - minutes_ago * MIN)
        add_session(user, subject, note, min(start, now - MIN))  # still active

    db.session.commit()


def sync_text(user, plan):
    """Update subject/note on a user's existing seeded sessions to match the plan above.
    Matches past sessions by length, today's finished one and the live one by status.
    Only changes text, never times, so live timers keep running."""
    today = start_of_today()
    changed = 0
    for _days_ago, _hour, minutes, subject, note in plan["past"]:
        for s in user.sessions:
            if s.status == "ended" and s.started_at < today and s.ended_at - s.started_at == minutes * MIN:
                if (s.subject, s.note) != (subject, note):
                    s.subject, s.note = subject, note
                    changed += 1
                break
    if plan["today_done"]:
        minutes, subject, note, *_ = plan["today_done"]
        for s in user.sessions:
            if s.status == "ended" and s.started_at >= today and (s.subject, s.note) != (subject, note):
                s.subject, s.note = subject, note
                changed += 1
    if plan["live"]:
        _ago, subject, note = plan["live"]
        for s in user.sessions:
            if s.status == "active" and (s.subject, s.note) != (subject, note):
                s.subject, s.note = subject, note
                changed += 1
    db.session.commit()
    return changed


def seed(reset=False):
    with app.app_context():
        db.engine.echo = False  # app.py logs every SQL statement; too noisy here
        me = User.query.filter_by(username=MAIN_USER).first()
        if me is not None:
            today = start_of_today()
            if any(s.started_at < today for s in me.sessions):
                print(f"{MAIN_USER:8} already has past sessions, left alone")
            else:
                for days_ago, hour, minutes, subject, note in MAIN_PAST:
                    start = today - days_ago * DAY + hour * HOUR
                    add_session(me, subject, note, start, start + minutes * MIN)
                db.session.commit()
                print(f"{MAIN_USER:8} added {len(MAIN_PAST)} past sessions (last 6 days)")
        for name, plan in DUMMY_USERS.items():
            username = name.strip().lower()  # same rule as POST /api/users/
            user = User.query.filter_by(username=username).first()
            if user is None:
                user = User(username=username)
                db.session.add(user)
                if me is not None:
                    me.following.append(user)
                    if plan.get("follows_me"):
                        user.following.append(me)
                db.session.commit()
                back = f" (follows {MAIN_USER} back)" if me and plan.get("follows_me") else ""
                followed = f", followed by {MAIN_USER}" if me else ""
                print(f"added    {username} (id {user.id}){followed}{back}")
            else:
                print(f"exists   {username} (id {user.id})")

            if reset and user.sessions:
                n = StudySession.query.filter_by(user_id=user.id).delete()
                db.session.commit()
                db.session.refresh(user)
                print(f"  reset: removed {n} old sessions")
            if user.sessions:
                changed = sync_text(user, plan)
                note = f", updated text on {changed}" if changed else ""
                print(f"  has {len(user.sessions)} sessions already{note}")
                continue
            if not (plan["past"] or plan["today_done"] or plan["live"]):
                print("  no sessions (on purpose)")
                continue
            seed_sessions(user, plan)
            live = " (1 live)" if plan["live"] else ""
            print(f"  added {len(user.sessions)} sessions{live}")


if __name__ == "__main__":
    seed(reset="--reset" in sys.argv)
