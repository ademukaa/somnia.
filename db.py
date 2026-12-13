"""Somnia - database layer (SQLite). Every query is scoped by user_id."""
import hashlib
import hmac
import os
import re
import sqlite3
from datetime import datetime, date, time, timedelta

import pandas as pd

DB_PATH = os.environ.get("SOMNIA_DB", "somnia.db")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c


def init_db():
    with conn() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                salt BLOB NOT NULL,
                pw_hash BLOB NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sleep_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                sleep_date TEXT NOT NULL,          -- date of waking up
                bedtime TEXT NOT NULL,             -- HH:MM
                wake_time TEXT NOT NULL,           -- HH:MM
                duration_hours REAL NOT NULL,
                quality INTEGER NOT NULL CHECK (quality BETWEEN 1 AND 5),
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS reaction_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                mean_ms REAL NOT NULL,
                attempts INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS memory_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                accuracy_pct REAL NOT NULL,
                rounds INTEGER NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )


def now():
    return datetime.now().isoformat(timespec="seconds")


# ---------- authentication ----------
def _hash(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)


def register(email: str, password: str):
    """Returns (ok, message)."""
    email = email.strip().lower()
    if not EMAIL_RE.match(email):
        return False, "Please enter a valid email address."
    if len(password) < 8:
        return False, "Password must be at least 8 characters."
    salt = os.urandom(16)
    try:
        with conn() as c:
            c.execute(
                "INSERT INTO users (email, salt, pw_hash, created_at) VALUES (?,?,?,?)",
                (email, salt, _hash(password, salt), now()),
            )
    except sqlite3.IntegrityError:
        return False, "An account with that email already exists."
    return True, "Account created. You can now sign in."


def authenticate(email: str, password: str):
    """Returns user id or None."""
    with conn() as c:
        row = c.execute(
            "SELECT id, salt, pw_hash FROM users WHERE email = ?",
            (email.strip().lower(),),
        ).fetchone()
    if row and hmac.compare_digest(_hash(password, row["salt"]), row["pw_hash"]):
        return row["id"]
    return None


# ---------- algorithm 1: sleep duration ----------
def sleep_duration(bed: time, wake: time) -> float:
    """Hours slept, handling sleep that crosses midnight."""
    b = bed.hour * 60 + bed.minute
    w = wake.hour * 60 + wake.minute
    minutes = w - b if w >= b else w + 24 * 60 - b
    return round(minutes / 60, 2)


# ---------- sleep records ----------
def add_sleep(user_id, sleep_date: date, bed: time, wake: time, quality: int):
    if not 1 <= quality <= 5:
        raise ValueError("Quality must be between 1 and 5.")
    if sleep_date > date.today():
        raise ValueError("Sleep date cannot be in the future.")
    dur = sleep_duration(bed, wake)
    if dur <= 0 or dur > 16:
        raise ValueError("Sleep duration must be between 0 and 16 hours.")
    with conn() as c:
        c.execute(
            "INSERT INTO sleep_records (user_id, sleep_date, bedtime, wake_time,"
            " duration_hours, quality, created_at) VALUES (?,?,?,?,?,?,?)",
            (user_id, sleep_date.isoformat(), bed.strftime("%H:%M"),
             wake.strftime("%H:%M"), dur, quality, now()),
        )
    return dur


def sleep_df(user_id):
    with conn() as c:
        return pd.read_sql_query(
            "SELECT sleep_date, bedtime, wake_time, duration_hours, quality, created_at"
            " FROM sleep_records WHERE user_id = ? ORDER BY sleep_date",
            c, params=(user_id,),
        )


# ---------- test results ----------
def add_reaction(user_id, times_ms):
    if len(times_ms) < 10:
        raise ValueError("At least 10 valid attempts are required.")
    mean = sum(times_ms) / len(times_ms)
    with conn() as c:
        c.execute(
            "INSERT INTO reaction_results (user_id, mean_ms, attempts, created_at)"
            " VALUES (?,?,?,?)", (user_id, mean, len(times_ms), now()))
    return mean


def add_memory(user_id, accuracy_pct, rounds):
    with conn() as c:
        c.execute(
            "INSERT INTO memory_results (user_id, accuracy_pct, rounds, created_at)"
            " VALUES (?,?,?,?)", (user_id, accuracy_pct, rounds, now()))


def reaction_df(user_id):
    with conn() as c:
        return pd.read_sql_query(
            "SELECT mean_ms, attempts, created_at FROM reaction_results"
            " WHERE user_id = ? ORDER BY created_at", c, params=(user_id,))


def memory_df(user_id):
    with conn() as c:
        return pd.read_sql_query(
            "SELECT accuracy_pct, rounds, created_at FROM memory_results"
            " WHERE user_id = ? ORDER BY created_at", c, params=(user_id,))


# ---------- algorithm 4: pairing for correlation ----------
def paired_df(user_id):
    """Sleep records matched to same-day test averages (one row per date)."""
    s, r, m = sleep_df(user_id), reaction_df(user_id), memory_df(user_id)
    if s.empty:
        return pd.DataFrame()
    s = s.groupby("sleep_date", as_index=False).agg(
        duration_hours=("duration_hours", "mean"), quality=("quality", "mean"))
    if not r.empty:
        r["d"] = r["created_at"].str[:10]
        s = s.merge(r.groupby("d", as_index=False)["mean_ms"].mean()
                    .rename(columns={"d": "sleep_date"}), on="sleep_date", how="left")
    else:
        s["mean_ms"] = float("nan")
    if not m.empty:
        m["d"] = m["created_at"].str[:10]
        s = s.merge(m.groupby("d", as_index=False)["accuracy_pct"].mean()
                    .rename(columns={"d": "sleep_date"}), on="sleep_date", how="left")
    else:
        s["accuracy_pct"] = float("nan")
    return s


# ---------- demo data / cleanup ----------
def add_demo_data(user_id, days=14):
    """Fill the past `days` days with plausible sleep + test data so the charts have content."""
    import random
    rng = random.Random()
    existing = set(sleep_df(user_id)["sleep_date"])
    added = 0
    with conn() as c:
        for i in range(days - 1, -1, -1):
            d = date.today() - timedelta(days=i)
            if d.isoformat() in existing:
                continue
            dur = round(rng.uniform(5.0, 9.0) * 4) / 4          # quarter hours
            wake_h = 7
            bed_min = (wake_h * 60 - int(dur * 60)) % (24 * 60)
            bed, wake = time(bed_min // 60, bed_min % 60), time(wake_h, 0)
            quality = max(1, min(5, round(1 + (dur - 4.5) * 0.9 + rng.uniform(-0.6, 0.6))))
            rt = max(220, 420 - 24 * (dur - 7) + rng.uniform(-25, 25))
            acc = max(30, min(100, 72 + 6 * (dur - 7) + rng.uniform(-8, 8)))
            stamp = f"{d.isoformat()}T09:{rng.randint(10, 59)}:00"
            c.execute("INSERT INTO sleep_records (user_id, sleep_date, bedtime, wake_time,"
                      " duration_hours, quality, created_at) VALUES (?,?,?,?,?,?,?)",
                      (user_id, d.isoformat(), bed.strftime("%H:%M"), wake.strftime("%H:%M"),
                       dur, quality, stamp))
            c.execute("INSERT INTO reaction_results (user_id, mean_ms, attempts, created_at)"
                      " VALUES (?,?,?,?)", (user_id, rt, 10, stamp))
            c.execute("INSERT INTO memory_results (user_id, accuracy_pct, rounds, created_at)"
                      " VALUES (?,?,?,?)", (user_id, acc, 3, stamp))
            added += 1
    return added


def clear_user_data(user_id):
    with conn() as c:
        for t in ("sleep_records", "reaction_results", "memory_results"):
            c.execute(f"DELETE FROM {t} WHERE user_id = ?", (user_id,))


# ---------- sample data & cleanup ----------
def add_sample_data(user_id, days=14):
    """Insert clearly synthetic records for the past `days` days (skips dates that already have sleep)."""
    import random
    rnd = random.Random()
    existing = set(sleep_df(user_id)["sleep_date"])
    with conn() as c:
        for i in range(days, 0, -1):
            d = date.today() - timedelta(days=i)
            if d.isoformat() in existing:
                continue
            dur = round(min(9.5, max(4.5, rnd.gauss(7.0, 1.2))) * 4) / 4   # quarter hours
            wake = datetime.combine(d, time(7, 0)) + timedelta(minutes=rnd.choice([-30, -15, 0, 0, 15, 30]))
            bed = wake - timedelta(hours=dur)
            quality = int(min(5, max(1, round(dur - 3.5 + rnd.gauss(0, 0.6)))))
            stamp = wake.isoformat(timespec="seconds")
            c.execute(
                "INSERT INTO sleep_records (user_id, sleep_date, bedtime, wake_time,"
                " duration_hours, quality, created_at) VALUES (?,?,?,?,?,?,?)",
                (user_id, d.isoformat(), bed.strftime("%H:%M"), wake.strftime("%H:%M"),
                 dur, quality, stamp))
            test_time = (wake + timedelta(hours=1, minutes=30)).isoformat(timespec="seconds")
            rt = 430 - 20 * dur + rnd.gauss(0, 18)          # more sleep -> faster (synthetic)
            acc = min(100.0, max(20.0, 38 + 6.5 * dur + rnd.gauss(0, 7)))
            c.execute("INSERT INTO reaction_results (user_id, mean_ms, attempts, created_at)"
                      " VALUES (?,?,?,?)", (user_id, round(rt, 1), 10, test_time))
            c.execute("INSERT INTO memory_results (user_id, accuracy_pct, rounds, created_at)"
                      " VALUES (?,?,?,?)", (user_id, round(acc, 1), 3, test_time))


def delete_all_data(user_id):
    """Remove this user's sleep and test records (the account stays)."""
    with conn() as c:
        for t in ("sleep_records", "reaction_results", "memory_results"):
            c.execute(f"DELETE FROM {t} WHERE user_id = ?", (user_id,))
