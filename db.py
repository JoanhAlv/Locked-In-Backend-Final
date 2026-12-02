import time

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# join table for the many-to-many between users and users
# one row = follower_id follows followed_id
follows_table = db.Table(
    "follows",
    db.Column("follower_id", db.Integer, db.ForeignKey("users.id")),
    db.Column("followed_id", db.Integer, db.ForeignKey("users.id"))
)


# your classes here
class User(db.Model):
    """
    User Model
    """
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String, nullable=False, unique=True)

    """
    Tells SQLAlchemy to fill this attribute with StudySession objects.
    It finds them by looking in the sessions table for rows whose user_id
    matches this user's id. Since many rows can match, you get a list.
    """
    sessions = db.relationship("StudySession", cascade="delete", back_populates="user")

    """
    Both sides of follows_table point at users, so we have to tell SQLAlchemy
    which column is "me" (primaryjoin) and which is "them" (secondaryjoin).
    """
    following = db.relationship(
        "User",
        secondary=follows_table,
        primaryjoin=(follows_table.c.follower_id == id),
        secondaryjoin=(follows_table.c.followed_id == id),
        back_populates="followers"
    )
    # Represents the list of users this user follows. Looks into follows_table and selects
    # every followed_id paired with this user's id as the follower.

    followers = db.relationship(
        "User",
        secondary=follows_table,
        primaryjoin=(follows_table.c.followed_id == id),
        secondaryjoin=(follows_table.c.follower_id == id),
        back_populates="following"
    )
    # Represents the list of users who follow this user (the reverse direction).

    def __init__(self, **kwargs):
        """
        Initializes a user object/entry
        """
        self.username = kwargs.get("username")

    def active_session(self):
        """
        Returns this user's active StudySession, or None if they aren't studying
        """
        for s in self.sessions:
            if s.status == "active":
                return s
        return None

    def serialize(self):
        """
        Serialize a user object
        """
        return {
            "id": self.id,
            "username": self.username
        }


class StudySession(db.Model):
    """
    StudySession Model (one lock-in)
    """
    __tablename__ = "sessions"
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    subject = db.Column(db.String, nullable=True)
    note = db.Column(db.String, nullable=True)
    status = db.Column(db.String, nullable=False)  # "active" or "ended"
    started_at = db.Column(db.Integer, nullable=False)  # Unix timestamp (seconds)
    ended_at = db.Column(db.Integer, nullable=True)  # Unix timestamp, None while studying
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    # creates an attribute user that holds the single user object this session belongs to
    user = db.relationship("User", back_populates="sessions")

    def __init__(self, **kwargs):
        """
        Initializes a study session object/entry
        The server sets status and started_at itself, never the phone
        """
        self.subject = kwargs.get("subject")
        self.note = kwargs.get("note")
        self.user_id = kwargs.get("user_id")
        self.status = "active"
        self.started_at = int(time.time())
        self.ended_at = None

    def minutes(self):
        """
        Returns how many whole minutes this session lasted (so far, if still active)
        """
        end = self.ended_at if self.ended_at is not None else int(time.time())
        return (end - self.started_at) // 60

    def serialize(self):
        """
        Serialize a study session object
        """
        return {
            "id": self.id,
            "user_id": self.user_id,
            "subject": self.subject,
            "note": self.note,
            "status": self.status,
            "started_at": self.started_at,
            "ended_at": self.ended_at,
            "minutes": self.minutes()
        }
