import os
import sqlite3
import uuid
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "jobs.db")


def _now():
    return datetime.now(timezone.utc).isoformat()


def connect():
    # Runtime data holds the user's documents, so keep it owner-only.
    os.makedirs(DATA_DIR, mode=0o700, exist_ok=True)
    for d in ("uploads", "jobs", "tts_cache"):
        os.makedirs(os.path.join(DATA_DIR, d), mode=0o700, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = connect()
    with conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued',
                chunks_done INTEGER NOT NULL DEFAULT 0,
                chunks_total INTEGER NOT NULL DEFAULT 0,
                chapters_total INTEGER NOT NULL DEFAULT 0,
                output_path TEXT,
                error TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS chunks (
                job_id TEXT NOT NULL REFERENCES jobs(id),
                idx INTEGER NOT NULL,
                text_hash TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                audio_path TEXT,
                PRIMARY KEY (job_id, idx)
            )
            """
        )
        cols = [row[1] for row in conn.execute("PRAGMA table_info(jobs)")]
        if "chapters_total" not in cols:
            conn.execute(
                "ALTER TABLE jobs ADD COLUMN chapters_total INTEGER NOT NULL DEFAULT 0"
            )
    conn.close()
    # Restrict DB file to owner-only on POSIX. On Windows, os.chmod only
    # toggles the read-only flag and cannot set ACLs, so 0o600 is a no-op
    # there; the data directory relies on the user's profile permissions
    # instead. The try/except keeps this portable across platforms.
    try:
        os.chmod(DB_PATH, 0o600)
    except OSError:
        pass


def create_job(filename):
    job_id = uuid.uuid4().hex[:12]
    now = _now()
    conn = connect()
    with conn:
        conn.execute(
            "INSERT INTO jobs (id, filename, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (job_id, filename, now, now),
        )
    conn.close()
    return job_id


def list_jobs():
    conn = connect()
    rows = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()
    conn.close()
    return rows


def get_job(job_id):
    conn = connect()
    row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    conn.close()
    return row


def set_status(job_id, status, error=None):
    conn = connect()
    with conn:
        conn.execute(
            "UPDATE jobs SET status = ?, error = ?, updated_at = ? WHERE id = ?",
            (status, error, _now(), job_id),
        )
    conn.close()


def set_progress(job_id, done, total):
    conn = connect()
    with conn:
        conn.execute(
            "UPDATE jobs SET chunks_done = ?, chunks_total = ?, updated_at = ? WHERE id = ?",
            (done, total, _now(), job_id),
        )
    conn.close()


def set_chapters(job_id, n):
    conn = connect()
    with conn:
        conn.execute(
            "UPDATE jobs SET chapters_total = ?, updated_at = ? WHERE id = ?",
            (n, _now(), job_id),
        )
    conn.close()


def set_output(job_id, path):
    conn = connect()
    with conn:
        conn.execute(
            "UPDATE jobs SET output_path = ?, updated_at = ? WHERE id = ?",
            (path, _now(), job_id),
        )
    conn.close()


def add_chunk(job_id, idx, text_hash, audio_path):
    conn = connect()
    with conn:
        conn.execute(
            "INSERT OR REPLACE INTO chunks (job_id, idx, text_hash, status, audio_path) "
            "VALUES (?, ?, ?, 'done', ?)",
            (job_id, idx, text_hash, audio_path),
        )
    conn.close()


def claim_next_queued():
    conn = connect()
    try:
        with conn:
            row = conn.execute(
                "SELECT id FROM jobs WHERE status = 'queued' ORDER BY created_at LIMIT 1"
            ).fetchone()
            if row is not None:
                conn.execute(
                    "UPDATE jobs SET status = 'extracting', updated_at = ? WHERE id = ?",
                    (_now(), row["id"]),
                )
    finally:
        conn.close()
    return row["id"] if row is not None else None


def requeue_unfinished():
    conn = connect()
    with conn:
        conn.execute(
            "UPDATE jobs SET status = 'queued', updated_at = ? "
            "WHERE status NOT IN ('done', 'error')",
            (_now(),),
        )
    conn.close()
