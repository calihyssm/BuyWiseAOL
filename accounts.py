"""Sign-up and login, so each user has separate data."""
import hashlib
import hmac
import os
import sqlite3
from contextlib import closing
from pathlib import Path

FOLDER = Path(__file__).with_name("userdata")


def _connect(folder):
    Path(folder).mkdir(exist_ok=True)
    conn = sqlite3.connect(Path(folder) / "accounts.db")
    conn.execute("CREATE TABLE IF NOT EXISTS users "
                 "(id INTEGER PRIMARY KEY, name TEXT UNIQUE, "
                 "salt BLOB, hash BLOB)")
    return conn


def _hash(password, salt):
    # only the scrambled password is stored, never the password itself
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)


def register(name, password, folder=FOLDER):
    """Create an account and return the user id."""
    name = name.strip().lower()
    if not name or len(password) < 6:
        raise ValueError("Enter a username and a password of 6+ characters.")
    salt = os.urandom(16)
    try:
        with closing(_connect(folder)) as conn, conn:
            return conn.execute(
                "INSERT INTO users (name, salt, hash) VALUES (?, ?, ?)",
                (name, salt, _hash(password, salt))).lastrowid
    except sqlite3.IntegrityError:
        raise ValueError("That username is taken.")


def login(name, password, folder=FOLDER):
    """Return the user id, or None if the details are wrong."""
    with closing(_connect(folder)) as conn:
        row = conn.execute("SELECT id, salt, hash FROM users WHERE name = ?",
                           (name.strip().lower(),)).fetchone()
    if row and hmac.compare_digest(_hash(password, row[1]), row[2]):
        return row[0]
    return None


def files(user_id, folder=FOLDER):
    """This user's own database and money file."""
    folder = Path(folder)
    return folder / f"{user_id}.db", folder / f"{user_id}.json"
