
import sqlite3
from pathlib import Path
from config import DATABASE_PATH


def get_connection():
    Path(DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    return conn


def initialize_database():
    conn = get_connection()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                external_id TEXT UNIQUE,
                title TEXT,
                company TEXT,
                location TEXT,
                description TEXT,
                skills TEXT,
                job_url TEXT,
                source TEXT,

                experience_required TEXT,
                employment_type TEXT,

                salary TEXT,
                salary_min REAL,
                salary_max REAL,

                is_remote INTEGER DEFAULT 0,

                match_score INTEGER DEFAULT 0,
                match_category TEXT,

                status TEXT DEFAULT 'discovered',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Existing database migration
        existing_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(jobs)").fetchall()
        }

        new_columns = {
            "skills": "TEXT",
            "experience_required": "TEXT",
            "employment_type": "TEXT",
            "salary": "TEXT",
            "salary_min": "REAL",
            "salary_max": "REAL",
            "is_remote": "INTEGER DEFAULT 0",
            "match_category": "TEXT"
        }

        for column, data_type in new_columns.items():
            if column not in existing_columns:
                conn.execute(
                    f"ALTER TABLE jobs ADD COLUMN {column} {data_type}"
                )

        conn.commit()
        print("[Database] Initialized successfully.")

    finally:
        conn.close()


def fetch_existing_jobs():
    """Return lightweight existing job rows using a read-only connection.

    Used for duplicate detection before writing. Never creates the database
    file or table.
    """
    database_path = Path(DATABASE_PATH)
    if not database_path.exists():
        return []

    uri = database_path.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row

    try:
        table_exists = conn.execute(
            "SELECT 1 FROM sqlite_master "
            "WHERE type = 'table' AND name = 'jobs'"
        ).fetchone()
        if not table_exists:
            return []

        rows = conn.execute(
            """
            SELECT id, external_id, title, company, location,
                   job_url, source, status
            FROM jobs
            """
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def _job_external_id(job):
    external_id = str(
        job.get("external_id")
        or job.get("id")
        or job.get("url")
    )

    if not external_id or external_id == "None":
        return ""
    return external_id


def save_job_with_status(job):
    """Insert or update a job and return ``inserted``/``updated``/``skipped``.

    Existing callers can keep using ``save_job`` which returns a boolean.
    """
    conn = get_connection()

    try:
        external_id = _job_external_id(job)

        if not external_id:
            return "skipped"

        existing_row = conn.execute(
            "SELECT id FROM jobs WHERE external_id = ?",
            (external_id,),
        ).fetchone()

        conn.execute("""
            INSERT INTO jobs (
                external_id,
                title,
                company,
                location,
                description,
                skills,
                job_url,
                source,
                experience_required,
                employment_type,
                salary,
                salary_min,
                salary_max,
                is_remote,
                match_score,
                match_category
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(external_id) DO UPDATE SET
                title = excluded.title,
                company = excluded.company,
                location = excluded.location,
                description = excluded.description,
                skills = excluded.skills,
                job_url = excluded.job_url,
                experience_required = excluded.experience_required,
                employment_type = excluded.employment_type,
                salary = excluded.salary,
                salary_min = excluded.salary_min,
                salary_max = excluded.salary_max,
                is_remote = excluded.is_remote,
                match_score = excluded.match_score,
                match_category = excluded.match_category
        """, (
            external_id,
            job.get("title"),
            job.get("company"),
            job.get("location"),
            job.get("description"),
            job.get("skills"),
            job.get("url") or job.get("job_url"),
            job.get("source"),
            job.get("experience_required") or job.get("experienceYears"),
            job.get("employment_type") or job.get("type"),
            job.get("salary"),
            job.get("salary_min"),
            job.get("salary_max"),
            int(bool(job.get("is_remote", False))),
            job.get("match_score", 0),
            job.get("match_category")
        ))

        conn.commit()
        return "updated" if existing_row else "inserted"

    finally:
        conn.close()


def save_job(job):
    return save_job_with_status(job) != "skipped"
