import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from config import DATABASE_PATH


PROVIDERS = ("greenhouse", "lever", "ashby")

# Only boards verified against an official careers page are seeded.
# Evidence and verification URLs are stored with the registry records.
VERIFIED_COMPANY_SEEDS = (
    {
        "name": "Groww",
        "careers_url": "https://groww.in/careers",
        "provider": "greenhouse",
        "board_id": "groww",
        "verification_url": "https://job-boards.eu.greenhouse.io/groww",
        "verification_evidence": (
            "Official https://groww.in/careers page linked to "
            "https://job-boards.eu.greenhouse.io/groww; public API "
            "https://boards-api.greenhouse.io/v1/boards/groww/jobs?content=true "
            "returned HTTP 200 with 8 jobs on 2026-12-26."
        ),
        "verified_at": "2026-12-26",
    },
    {
        "name": "Meesho",
        "careers_url": "https://www.meesho.io/jobs",
        "provider": "lever",
        "board_id": "meesho",
        "verification_url": "https://api.lever.co/v0/postings/meesho?mode=json",
        "verification_evidence": (
            "Official https://www.meesho.io/jobs page script referenced "
            "https://api.lever.co/v0/postings/meesho; public endpoint "
            "returned HTTP 200 with 63 postings on 2026-12-26."
        ),
        "verified_at": "2026-12-26",
    },
    {
        "name": "Supabase",
        "careers_url": "https://supabase.com/careers",
        "provider": "ashby",
        "board_id": "supabase",
        "verification_url": "https://jobs.ashbyhq.com/supabase",
        "verification_evidence": (
            "Official https://supabase.com/careers page linked to "
            "https://jobs.ashbyhq.com/supabase/<job-uuid>; public API "
            "https://api.ashbyhq.com/posting-api/job-board/supabase"
            "?includeCompensation=true returned HTTP 200 with 77 jobs "
            "on 2026-12-26."
        ),
        "verified_at": "2026-12-26",
    },
)


def _utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_connection():
    Path(DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    return conn


def _get_read_only_connection():
    """Return a read-only connection only when the database file exists."""
    database_path = Path(DATABASE_PATH)
    if not database_path.exists():
        return None

    uri = database_path.resolve().as_uri() + "?mode=ro"
    conn = sqlite3.connect(uri, uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def _table_exists(conn, table_name):
    row = conn.execute(
        "SELECT 1 FROM sqlite_master "
        "WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def _default_company_rows():
    rows = []
    for seed in VERIFIED_COMPANY_SEEDS:
        row = dict(seed)
        row.update({
            "id": None,
            "active": 1,
            "last_checked_at": None,
            "last_success_at": None,
            "last_error": None,
            "created_at": None,
            "updated_at": None,
        })
        rows.append(row)
    return rows


def _validate_company_fields(name, careers_url, provider, board_id):
    name_text = str(name or "").strip()
    careers_text = str(careers_url or "").strip()
    provider_text = str(provider or "").strip().casefold()
    board_text = str(board_id or "").strip()

    if not name_text:
        raise ValueError("Company name is required")
    if not careers_text:
        raise ValueError("Official careers URL is required")
    if provider_text not in PROVIDERS:
        raise ValueError(
            f"Unsupported ATS provider {provider!r}; expected one of "
            f"{', '.join(PROVIDERS)}"
        )
    if not board_text:
        raise ValueError("ATS board identifier is required")

    return name_text, careers_text, provider_text, board_text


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
                apply_url TEXT DEFAULT '',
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
            "match_category": "TEXT",
            "apply_url": "TEXT DEFAULT ''",
        }

        for column, data_type in new_columns.items():
            if column not in existing_columns:
                conn.execute(
                    f"ALTER TABLE jobs ADD COLUMN {column} {data_type}"
                )

        conn.execute("""
            CREATE TABLE IF NOT EXISTS companies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                careers_url TEXT NOT NULL,
                provider TEXT NOT NULL,
                board_id TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                last_checked_at TEXT,
                last_success_at TEXT,
                last_error TEXT,
                verification_url TEXT DEFAULT '',
                verification_evidence TEXT DEFAULT '',
                verified_at TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(provider, board_id)
            )
        """)

        # Migration safety for an already-created partial companies table.
        existing_company_columns = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(companies)").fetchall()
        }
        company_columns = {
            "name": "TEXT",
            "careers_url": "TEXT",
            "provider": "TEXT",
            "board_id": "TEXT",
            "active": "INTEGER DEFAULT 1",
            "last_checked_at": "TEXT",
            "last_success_at": "TEXT",
            "last_error": "TEXT",
            "verification_url": "TEXT DEFAULT ''",
            "verification_evidence": "TEXT DEFAULT ''",
            "verified_at": "TEXT DEFAULT ''",
            "created_at": "TIMESTAMP",
            "updated_at": "TIMESTAMP",
        }
        for column, data_type in company_columns.items():
            if column not in existing_company_columns:
                conn.execute(
                    f"ALTER TABLE companies ADD COLUMN {column} {data_type}"
                )

        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS "
            "idx_companies_provider_board_id "
            "ON companies(provider, board_id)"
        )

        for seed in VERIFIED_COMPANY_SEEDS:
            conn.execute("""
                INSERT OR IGNORE INTO companies (
                    name,
                    careers_url,
                    provider,
                    board_id,
                    active,
                    verification_url,
                    verification_evidence,
                    verified_at
                ) VALUES (?, ?, ?, ?, 1, ?, ?, ?)
            """, (
                seed["name"],
                seed["careers_url"],
                seed["provider"],
                seed["board_id"],
                seed["verification_url"],
                seed["verification_evidence"],
                seed["verified_at"],
            ))

        conn.commit()
        print("[Database] Initialized successfully.")

    finally:
        conn.close()


def add_company(
    name,
    careers_url,
    provider,
    board_id,
    *,
    active=True,
    verification_url="",
    verification_evidence="",
    verified_at="",
):
    """Add a company registry row and return its new numeric ID."""
    name, careers_url, provider, board_id = _validate_company_fields(
        name, careers_url, provider, board_id
    )
    now = _utc_now()
    conn = get_connection()
    try:
        cursor = conn.execute("""
            INSERT INTO companies (
                name,
                careers_url,
                provider,
                board_id,
                active,
                verification_url,
                verification_evidence,
                verified_at,
                created_at,
                updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name,
            careers_url,
            provider,
            board_id,
            int(bool(active)),
            str(verification_url or "").strip(),
            str(verification_evidence or "").strip(),
            str(verified_at or "").strip(),
            now,
            now,
        ))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def update_company(company_id, **fields):
    """Update allowed company registry fields. Returns True when found."""
    allowed_fields = {
        "name",
        "careers_url",
        "provider",
        "board_id",
        "active",
        "verification_url",
        "verification_evidence",
        "verified_at",
        "last_checked_at",
        "last_success_at",
        "last_error",
    }
    unknown_fields = set(fields) - allowed_fields
    if unknown_fields:
        raise ValueError(
            f"Unsupported company field(s): {', '.join(sorted(unknown_fields))}"
        )

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM companies WHERE id = ?", (company_id,)
        ).fetchone()
        if row is None:
            return False

        merged = dict(row)
        for field, value in fields.items():
            if field == "active":
                merged[field] = int(bool(value))
            else:
                merged[field] = value

        name, careers_url, provider, board_id = _validate_company_fields(
            merged.get("name"),
            merged.get("careers_url"),
            merged.get("provider"),
            merged.get("board_id"),
        )
        merged.update({
            "name": name,
            "careers_url": careers_url,
            "provider": provider,
            "board_id": board_id,
            "active": int(bool(merged.get("active", 1))),
            "updated_at": _utc_now(),
        })

        conn.execute("""
            UPDATE companies SET
                name = ?,
                careers_url = ?,
                provider = ?,
                board_id = ?,
                active = ?,
                verification_url = ?,
                verification_evidence = ?,
                verified_at = ?,
                last_checked_at = ?,
                last_success_at = ?,
                last_error = ?,
                updated_at = ?
            WHERE id = ?
        """, (
            merged["name"],
            merged["careers_url"],
            merged["provider"],
            merged["board_id"],
            merged["active"],
            merged.get("verification_url") or "",
            merged.get("verification_evidence") or "",
            merged.get("verified_at") or "",
            merged.get("last_checked_at"),
            merged.get("last_success_at"),
            merged.get("last_error"),
            merged["updated_at"],
            company_id,
        ))
        conn.commit()
        return True
    finally:
        conn.close()


def disable_company(company_id):
    """Mark a company inactive without deleting its registry record."""
    conn = get_connection()
    try:
        cursor = conn.execute("""
            UPDATE companies
            SET active = 0, updated_at = ?
            WHERE id = ?
        """, (_utc_now(), company_id))
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def list_companies(active_only=False, read_only=False):
    """List company registry rows, optionally with read-only access.

    In read-only mode a missing database/table returns the in-memory verified
    seeds when ``active_only`` is requested. This lets ``--dry-run`` run before
    the registry migration without creating or modifying SQLite.
    """
    if read_only:
        conn = _get_read_only_connection()
        if conn is None:
            return _default_company_rows() if active_only else []

        try:
            if not _table_exists(conn, "companies"):
                return _default_company_rows() if active_only else []
            sql = "SELECT * FROM companies"
            if active_only:
                sql += " WHERE active = 1"
            sql += " ORDER BY id"
            return [dict(row) for row in conn.execute(sql).fetchall()]
        finally:
            conn.close()

    conn = get_connection()
    try:
        sql = "SELECT * FROM companies"
        if active_only:
            sql += " WHERE active = 1"
        sql += " ORDER BY id"
        return [dict(row) for row in conn.execute(sql).fetchall()]
    finally:
        conn.close()


def update_company_fetch_status(
    company_id,
    *,
    success,
    error=None,
    checked_at=None,
):
    """Record the latest fetch attempt for a registry company.

    A failed fetch preserves the previous ``last_success_at`` value. This
    writer must only be called in normal save mode, never during dry-run.
    """
    if company_id is None:
        return False

    timestamp = checked_at or _utc_now()
    error_text = "" if error is None else str(error)
    conn = get_connection()
    try:
        if success:
            cursor = conn.execute("""
                UPDATE companies
                SET last_checked_at = ?,
                    last_success_at = ?,
                    last_error = NULL,
                    updated_at = ?
                WHERE id = ?
            """, (timestamp, timestamp, timestamp, company_id))
        else:
            cursor = conn.execute("""
                UPDATE companies
                SET last_checked_at = ?,
                    last_error = ?,
                    updated_at = ?
                WHERE id = ?
            """, (timestamp, error_text, timestamp, company_id))
        conn.commit()
        return cursor.rowcount > 0
    finally:
        conn.close()


def fetch_existing_jobs():
    """Return lightweight existing job rows using a read-only connection.

    Used for duplicate detection before writing. Never creates the database
    file or table.
    """
    conn = _get_read_only_connection()
    if conn is None:
        return []

    try:
        if not _table_exists(conn, "jobs"):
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
                apply_url,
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
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(external_id) DO UPDATE SET
                title = excluded.title,
                company = excluded.company,
                location = excluded.location,
                description = excluded.description,
                skills = excluded.skills,
                job_url = excluded.job_url,
                apply_url = COALESCE(
                    NULLIF(excluded.apply_url, ''),
                    jobs.apply_url,
                    ''
                ),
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
            job.get("apply_url") or "",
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
