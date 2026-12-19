"""Local account, session, and per-user database helpers for DATA CREST."""
import hashlib
import json
import os
import secrets
import sqlite3
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "cashbook.db")
SESSION_FILE = os.path.join(BASE_DIR, "session.json")


def connect():
    return sqlite3.connect(DB_PATH)


def init_database():
    with connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
            email TEXT NOT NULL UNIQUE COLLATE NOCASE,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )""")
        conn.execute("""CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT, description TEXT, amount REAL, type TEXT
        )""")
        columns = {row[1] for row in conn.execute("PRAGMA table_info(transactions)")}
        if "user_id" not in columns:
            conn.execute("ALTER TABLE transactions ADD COLUMN user_id INTEGER")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_transactions_user_id ON transactions(user_id)")
        conn.execute("""CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT, first_name TEXT, last_name TEXT,
            username TEXT, country TEXT, phone TEXT, user_id INTEGER
        )""")
        client_columns = {row[1] for row in conn.execute("PRAGMA table_info(clients)")}
        if "user_id" not in client_columns:
            conn.execute("ALTER TABLE clients ADD COLUMN user_id INTEGER")


def _hash_password(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000)
    return f"{salt}${digest.hex()}"


def _password_matches(password, stored):
    try:
        salt, _ = stored.split("$", 1)
        return secrets.compare_digest(_hash_password(password, salt), stored)
    except ValueError:
        return False


def register_user(username, email, password):
    username, email = username.strip(), email.strip().lower()
    if len(username) < 3:
        return False, "Username must be at least 3 characters long."
    if not email.endswith("@gmail.com") or " " in email:
        return False, "Please enter a valid Gmail address (for example, name@gmail.com)."
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."
    try:
        with connect() as conn:
            conn.execute("INSERT INTO users (username, email, password_hash, created_at) VALUES (?, ?, ?, ?)", (username, email, _hash_password(password), datetime.now().isoformat(timespec="seconds")))
        return True, "Your account has been created. Please log in."
    except sqlite3.IntegrityError:
        return False, "This username or Gmail address is already registered."


def authenticate(identifier, password):
    with connect() as conn:
        row = conn.execute("SELECT id, username, email, password_hash FROM users WHERE username = ? OR email = ?", (identifier.strip(), identifier.strip().lower())).fetchone()
    if not row or not _password_matches(password, row[3]):
        return None
    user = {"id": row[0], "username": row[1], "email": row[2]}
    with open(SESSION_FILE, "w", encoding="utf-8") as file:
        json.dump(user, file)
    return user


def current_user():
    try:
        with open(SESSION_FILE, encoding="utf-8") as file:
            user = json.load(file)
        return user if isinstance(user.get("id"), int) else None
    except (FileNotFoundError, json.JSONDecodeError, AttributeError):
        return None


def logout_user():
    if os.path.exists(SESSION_FILE):
        os.remove(SESSION_FILE)
