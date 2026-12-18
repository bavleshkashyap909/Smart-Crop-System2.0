# database.py
# SQLite database: users, login, and recommendation history.
import hashlib
import json
import re
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path

DB_FILE = Path(__file__).parent / "smart_crop.db"


def connect():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = connect()
    conn.execute("""CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL COLLATE NOCASE,
        email TEXT UNIQUE NOT NULL COLLATE NOCASE,
        password_hash TEXT NOT NULL,
        salt TEXT NOT NULL,
        created_at TEXT NOT NULL)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        created_at TEXT NOT NULL,
        state TEXT, district TEXT, city TEXT, soil_type TEXT,
        n REAL, p REAL, k REAL, ph REAL,
        temperature REAL, humidity REAL, rainfall REAL,
        top_crops TEXT,
        FOREIGN KEY (user_id) REFERENCES users(id))""")
    conn.commit()
    conn.close()


# ---------- passwords ----------
# We never store the password itself, only a salted hash of it.
def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200000).hex()


def register(username, email, password, confirm):
    """Returns (True/False, message)."""
    username, email = username.strip(), email.strip()
    if not re.match(r"^[A-Za-z0-9_]{3,20}$", username):
        return False, "Username must be 3-20 letters, numbers or underscore."
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return False, "Please enter a valid email."
    if len(password) < 6:
        return False, "Password must be at least 6 characters."
    if password != confirm:
        return False, "Passwords do not match."

    salt = secrets.token_hex(16)
    conn = connect()
    try:
        conn.execute("INSERT INTO users (username, email, password_hash, salt, created_at) VALUES (?,?,?,?,?)",
                     (username, email, hash_password(password, salt), salt, datetime.now().isoformat()))
        conn.commit()
    except sqlite3.IntegrityError:
        # username or email already exists (both columns are UNIQUE)
        return False, "That username or email is already registered."
    finally:
        conn.close()      # always close, even when there was an error
    return True, "Account created. You can log in now."


def login(username, password):
    """Returns the user as a dict, or None if the details are wrong."""
    conn = connect()
    row = conn.execute("SELECT * FROM users WHERE username = ?", (username.strip(),)).fetchone()
    conn.close()
    if row is None:
        return None
    if not secrets.compare_digest(hash_password(password, row["salt"]), row["password_hash"]):
        return None
    return {"id": row["id"], "username": row["username"]}


# ---------- history ----------
def save_history(user_id, location, soil, u, top_crops):
    conn = connect()
    conn.execute("""INSERT INTO history (user_id, created_at, state, district, city, soil_type,
                    n, p, k, ph, temperature, humidity, rainfall, top_crops)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                 (user_id, datetime.now().strftime("%Y-%m-%d %H:%M"),
                  location["state"], location["district"], location["city"], soil,
                  u["N"], u["P"], u["K"], u["ph"], u["temperature"], u["humidity"], u["rainfall"],
                  json.dumps(top_crops)))
    conn.commit()
    conn.close()


def get_history(user_id):
    # "WHERE user_id = ?" makes sure a user only sees their own records
    conn = connect()
    rows = conn.execute("SELECT * FROM history WHERE user_id = ? ORDER BY id DESC", (user_id,)).fetchall()
    conn.close()
    result = []
    for r in rows:
        r = dict(r)
        r["top_crops"] = json.loads(r["top_crops"])
        result.append(r)
    return result
