import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "ilanlar.db"
STATUSES = ("sonra_bak", "basvurdum", "ilgilenmiyorum")

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    external_id TEXT NOT NULL,
    title TEXT NOT NULL,
    company TEXT,
    job_type TEXT,
    location TEXT,
    url TEXT,
    deadline TEXT,
    description TEXT,
    first_seen_at TEXT NOT NULL,
    shown_at TEXT,
    status TEXT,
    status_at TEXT,
    UNIQUE (source, external_id)
);

CREATE TABLE IF NOT EXISTS scan_runs (
    id INTEGER PRIMARY KEY,
    source TEXT NOT NULL,
    ran_at TEXT NOT NULL,
    ok INTEGER NOT NULL,
    found INTEGER NOT NULL,
    new INTEGER NOT NULL,
    error TEXT
);
"""


def now():
    return datetime.now().isoformat(timespec="seconds")


def connect(path=DB_PATH):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(jobs)")}
    for column in ("status", "status_at"):
        if column not in columns:
            conn.execute(f"ALTER TABLE jobs ADD COLUMN {column} TEXT")
    return conn


def save_jobs(conn, source, jobs):
    new = 0
    with conn:
        for job in jobs:
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO jobs
                    (source, external_id, title, company, job_type, location,
                     url, deadline, description, first_seen_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    source,
                    job["external_id"],
                    job["title"],
                    job.get("company"),
                    job.get("job_type"),
                    job.get("location"),
                    job.get("url"),
                    job.get("deadline"),
                    job.get("description"),
                    now(),
                ),
            )
            new += cur.rowcount
    return new


def log_run(conn, source, ok, found=0, new=0, error=None):
    with conn:
        conn.execute(
            "INSERT INTO scan_runs (source, ran_at, ok, found, new, error) VALUES (?, ?, ?, ?, ?, ?)",
            (source, now(), int(ok), found, new, error),
        )


def unseen_jobs(conn):
    rows = conn.execute(
        "SELECT * FROM jobs WHERE shown_at IS NULL ORDER BY first_seen_at DESC"
    ).fetchall()
    return [dict(r) for r in rows]


def mark_seen(conn, ids):
    with conn:
        conn.executemany(
            "UPDATE jobs SET shown_at = ? WHERE id = ? AND shown_at IS NULL",
            [(now(), i) for i in ids],
        )


def last_runs(conn):
    rows = conn.execute(
        """
        SELECT source, ran_at, ok, found, new, error FROM scan_runs
        WHERE id IN (SELECT MAX(id) FROM scan_runs GROUP BY source)
        """
    ).fetchall()
    return [dict(r) for r in rows]


def set_status(conn, ids, status):
    if status not in STATUSES:
        raise ValueError(f"Geçersiz durum: {status}. Geçerli durumlar: {', '.join(STATUSES)}")
    with conn:
        cur = conn.executemany(
            "UPDATE jobs SET status = ?, status_at = ? WHERE id = ?",
            [(status, now(), i) for i in ids],
        )
    return cur.rowcount


def jobs_by_status(conn, status):
    rows = conn.execute(
        "SELECT * FROM jobs WHERE status = ? ORDER BY deadline IS NULL, deadline, status_at DESC",
        (status,),
    ).fetchall()
    return [dict(r) for r in rows]


def search_jobs(conn, text, limit=20):
    pattern = f"%{text}%"
    rows = conn.execute(
        """
        SELECT * FROM jobs WHERE title LIKE ? OR company LIKE ?
        ORDER BY first_seen_at DESC LIMIT ?
        """,
        (pattern, pattern, limit),
    ).fetchall()
    return [dict(r) for r in rows]
