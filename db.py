import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent / "ilanlar.db"
STATUSES = ("sonra_bak", "basvurdum", "ilgilenmiyorum")
VERDICTS = ("uygun", "emin_degil", "uygun_degil")
ADDED_COLUMNS = ("status", "status_at", "verdict", "reason", "removed_at")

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
    verdict TEXT,
    reason TEXT,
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
    for column in ADDED_COLUMNS:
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


def mark_removed(conn, source, present_ids):
    present = set(present_ids)
    rows = conn.execute("SELECT id, external_id, removed_at FROM jobs WHERE source = ?", (source,)).fetchall()
    gone = [(now(), r["id"]) for r in rows if r["external_id"] not in present and r["removed_at"] is None]
    back = [(r["id"],) for r in rows if r["external_id"] in present and r["removed_at"] is not None]
    with conn:
        conn.executemany("UPDATE jobs SET removed_at = ? WHERE id = ?", gone)
        conn.executemany("UPDATE jobs SET removed_at = NULL WHERE id = ?", back)
    return len(gone)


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


def save_evaluations(conn, evaluations):
    for item in evaluations:
        if item["verdict"] not in VERDICTS:
            raise ValueError(f"Geçersiz karar: {item['verdict']}. Geçerli kararlar: {', '.join(VERDICTS)}")
    stamp = now()
    with conn:
        for item in evaluations:
            conn.execute(
                "UPDATE jobs SET verdict = ?, reason = ?, shown_at = COALESCE(shown_at, ?) WHERE id = ?",
                (item["verdict"], item.get("reason"), stamp, item["id"]),
            )
            if item["verdict"] != "uygun_degil":
                conn.execute(
                    "UPDATE jobs SET status = 'sonra_bak', status_at = ? WHERE id = ? AND status IS NULL",
                    (stamp, item["id"]),
                )
    return len(evaluations)
