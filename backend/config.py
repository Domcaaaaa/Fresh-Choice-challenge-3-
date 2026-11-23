import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # SQLite for the prototype. For production, only this line changes, e.g.:
    # SQLALCHEMY_DATABASE_URI = "postgresql://user:password@host/freshchoice"
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(BASE_DIR, "freshchoice.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JSON_SORT_KEYS = False
