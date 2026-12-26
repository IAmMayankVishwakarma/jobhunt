# SYSTEM ARCHITECTURE

Last Updated: 2026-12-26 (Task 04.3)

## Application Flow

1. `app.py` starts the application, configures logging and accepts optional `--dry-run`.
2. In normal save mode only, the database is initialized/migrated (`initialize_database()`). Dry-run reads SQLite in read-only mode and never creates or migrates it.
3. Existing job identities are loaded read-only for duplicate detection.
4. Youth4work and Remotive fetch raw unique job candidates through their existing connectors.
5. Active company registry rows are loaded read-only (or from verified in-memory seeds when the table is absent in dry-run), then each verified ATS board is fetched once per run.
6. The pipeline normalizes every raw candidate to the common job shape.
7. Location eligibility rejects ineligible or ambiguous locations.
8. Only `engine/job_matcher.py` (`calculate_match_score(title, description, skills)`) scores jobs; `MINIMUM_MATCH_SCORE = 70` is unchanged.
9. `engine/deduplication.py` classifies each candidate as insert/update/duplicate.
10. In normal save mode, qualified jobs are saved/updated in SQLite and registry fetch metadata is updated; in dry-run mode only planned actions and counts are reported.
11. Dashboard reads stored jobs and displays them (planned; not yet implemented).

## Module Responsibilities

### app.py
Main entry point. Calls the unified ingestion pipeline, prints accepted/planned job details and the ingestion summary, supports `--dry-run`, and exits 2 for unknown options. Unchanged in Task 04 (already delegates to the pipeline dry-run mode).

### config.py
Central configuration for cities, roles, skills, thresholds and database paths. `MINIMUM_MATCH_SCORE = 70` unchanged.

### database/db.py
SQLite schema, migration-safe initialization, job storage and the company registry.

Jobs table (existing databases are migrated in place by adding only missing columns):
`id, external_id, title, company, location, description, skills, job_url, apply_url, source, experience_required, employment_type, salary, salary_min, salary_max, is_remote, match_score, match_category, status, created_at`.
- Task 04.1 adds `apply_url TEXT DEFAULT ''` to fresh tables and via `ALTER TABLE jobs ADD COLUMN apply_url TEXT DEFAULT ''` when an existing DB lacks it (checked with `PRAGMA table_info(jobs)`). Existing rows are preserved and get empty-string backfill.
- `save_job_with_status()` inserts `apply_url` and, on conflict, uses `apply_url = COALESCE(NULLIF(excluded.apply_url, ''), jobs.apply_url, '')` (Task 04.2): a non-empty incoming value updates the stored value, an empty or missing incoming value preserves the existing stored value, and new jobs without `apply_url` store `""`. `status` stays out of the update clause, so re-ingestion never resets application status.

Company registry table `companies` (new in Task 04):
- `id INTEGER PRIMARY KEY AUTOINCREMENT`
- `name TEXT NOT NULL`
- `careers_url TEXT NOT NULL` (official careers page)
- `provider TEXT NOT NULL` (`greenhouse`, `lever`, `ashby`)
- `board_id TEXT NOT NULL` (ATS board identifier)
- `active INTEGER NOT NULL DEFAULT 1`
- `last_checked_at TEXT`
- `last_success_at TEXT`
- `last_error TEXT`
- `verification_url TEXT DEFAULT ''`
- `verification_evidence TEXT DEFAULT ''`
- `verified_at TEXT DEFAULT ''`
- `created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
- `updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP`
- `UNIQUE(provider, board_id)` plus unique index `idx_companies_provider_board_id`

Registry design and migration safety:
- `CREATE TABLE IF NOT EXISTS companies`; an existing partial `companies` table gets missing columns via `ALTER TABLE ... ADD COLUMN` checked through `PRAGMA table_info(companies)`.
- Verified seeds are inserted with `INSERT OR IGNORE` on `(provider, board_id)`, so re-running initialization never overwrites existing name/provider/active state/metadata and never deletes jobs or companies.
- Seed rows are only the three boards verified against an official careers page; evidence and verification URLs are stored on each row. No automatic company discovery or arbitrary scraping exists.
- Functions: `add_company`, `update_company`, `disable_company` (sets `active = 0`, does not delete), `list_companies(active_only=False, read_only=False)`, `update_company_fetch_status(company_id, *, success, error=None, checked_at=None)`.
- Failures record `last_checked_at` and `last_error` while preserving the previous `last_success_at`; success clears `last_error` and sets both timestamps.
- In read-only mode when the database file or `companies` table is missing, `list_companies(active_only=True, read_only=True)` returns the in-memory verified seeds so dry-run can fetch active boards without migrating the real database. If the table exists, its rows (including disabled/empty state) are authoritative.
- Preserved job APIs: `fetch_existing_jobs()` read-only identity query, `save_job_with_status()` returning `inserted`/`updated`/`skipped`, and compatible boolean `save_job()`.

### engine/job_normalization.py
Maps raw candidates from Youth4work, Remotive, Greenhouse, Lever and Ashby into the same 15 common fields in fixed order:
`external_id, title, company, location, description, skills, job_url, apply_url, source, experience_required, employment_type, salary, salary_min, salary_max, is_remote`.
- `apply_url` preserves the source-provided `apply_url`/`applyUrl` (Greenhouse, Lever, Ashby connectors extract it); there is no fallback to `job_url` and no URL fabrication. Sources without a separate apply URL normalize to `""` unless their payload provides one.

Source names/prefixes:
- `Youth4work` -> `youth4work_<id>`
- `Remotive` -> `remotive_<id>`
- `Greenhouse` -> `greenhouse_<job_id>`
- `Lever` -> `lever_<board_id>_<job_id>`
- `Ashby` -> `ashby_<board_id>_<job_id>`

Prefixes are not doubled when the raw ID already starts with the source prefix. Location text is preserved exactly as supplied by the source. ATS `is_remote` defaults to `False` unless the provider payload indicates remote. ATS salary text falls back to the provider compensation summary when no flat `salary` value is present; `salary_min`/`salary_max` are parsed to floats when numeric. Unsupported sources and malformed/missing-ID jobs raise `ValueError`.

### engine/location_eligibility.py
Unchanged rules: on-site/hybrid must match Nagpur, Pune or Hyderabad; remote requires explicit India wording; missing/blank locations are rejected; ambiguous remote locations (Worldwide, broad regions, etc.) are rejected and flagged for review (`review_required`). Word-boundary checks avoid false matches such as "Puneet" or "Indianapolis".

### engine/job_matcher.py
Unchanged in Task 04. Single matching engine for every source: title classification, skill normalization, aliases, role exclusions, scoring and match categories. Threshold remains `MINIMUM_MATCH_SCORE = 70`.

### engine/deduplication.py
Unchanged in Task 04. Existing external ID -> update; otherwise normalized application URL or conservative exact company+title+location triple -> duplicate; title-only is never a duplicate; same-run repeats are duplicates.

### engine/pipeline.py
Unified ingestion orchestrator for existing sources and ATS companies:
- Fetches Youth4work and Remotive independently, then active ATS registry companies.
- Per-source and per-company try/except isolation: one failure is logged and recorded in `source_errors` with context (`provider`, company name, board ID), while remaining sources/companies continue.
- Board de-duplication per run on `(provider, board_id.casefold())`; a duplicate registry board is skipped and counted (`skipped_duplicate_boards`).
- `REQUEST_DELAY = 1.0` second spacing between company boards in a run.
- Only providers actually attempted appear in `fetched_by_source`; existing sources always report their counts, and `company_fetches` records per-board fetched/error status. `format_ingestion_summary` reports per-source counts, company boards, rejection/duplicate counts and source errors.
- Normal save mode initializes/migrates the database, saves accepted jobs and updates company fetch metadata (`last_checked_at`, `last_success_at`, `last_error`).
- Dry-run mode (`--dry-run`) never calls `initialize_database()`, `save_job_with_status()` or `update_company_fetch_status()`; it reads existing jobs and registry through read-only SQLite access and reports `would_insert` / `would_update` plus `accepted_jobs` with `planned_action` values `insert`/`update`.

### sources/
- `http_client.py`: shared `request_json` helper with bounded retries, exponential backoff, `Retry-After` policy and response type validation; unchanged policy.
- `youth4work.py`, `remotive.py`: existing connectors, unchanged in Task 04.
- `greenhouse.py`: Greenhouse public Job Board API connector.
  - Endpoint: `https://boards-api.greenhouse.io/v1/boards/{board_id}/jobs?content=true`
  - Published public jobs only; malformed entries skipped with warnings.
  - Extracts job ID, title, company, location, description (HTML-unescaped), departments, employment type (from metadata when available), official job URL (`absolute_url`) and apply URL, updated/published timestamps, remote inference.
  - Raw external ID `<job_id>` -> normalized `greenhouse_<job_id>`.
- `lever.py`: Lever public postings API connector.
  - Endpoint: `https://api.lever.co/v0/postings/{board_id}` with `mode=json&limit=50&skip=N`.
  - Paginates up to 20 pages with 1.0s spacing; stops on empty/short page, duplicate page, or page cap; shared retry helper.
  - Public postings only (excludes internal/draft/closed/confidential entries); malformed entries skipped.
  - Extracts title (`text`), company, locations (`categories.location` plus `allLocations`), description text, categories (department/team/commitment), workplace type, hosted URL and apply URL, salary range text/min/max, `createdAt` timestamp.
  - Raw external ID `<board_id>_<job_id>` -> normalized `lever_<board_id>_<job_id>`.
- `ashby.py`: Ashby public Job Posting API connector (not the authenticated `jobPosting.list` API).
  - Endpoint: `https://api.ashbyhq.com/posting-api/job-board/{board_id}?includeCompensation=true`
  - Public listings only (`isListed` false and non-public flags/states excluded); malformed entries skipped.
  - Extracts job ID, title, company, primary location combined with `secondaryLocations`, description plain text (HTML fallback), department/team, employment type, workplace type/remote inference, job/apply URLs, compensation summary and numeric salary min/max, published/updated timestamps.
  - Raw external ID `<board_id>_<job_id>` -> normalized `ashby_<board_id>_<job_id>`.

All three ATS connectors use shared `request_json`, timeout 30s, JSON `Accept` and `User-Agent: MayankAIJobHunter/1.0` headers, and log failures with provider, company and board ID. They return raw candidates only; normalization, location eligibility, scoring and saving happen solely in the pipeline.

### logging_config.py
Unchanged: console + rotating file logging at `logs/jobhunt.log`.

### dashboard/
Planned (Task 06); not implemented/verified.

## Data Flow

Job APIs (Youth4work, Remotive, Greenhouse, Lever, Ashby)
-> raw candidates from connectors
-> `engine/job_normalization.py` (15 common fields including `apply_url`, source-prefixed external IDs)
-> `engine/location_eligibility.py`
-> `engine/job_matcher.py` (threshold 70)
-> `engine/deduplication.py`
-> `database/db.py` (normal save only; read-only in dry-run)
-> `dashboard/` (planned)

## Verified Seed Registry (Task 04)

| Company | Provider | Board ID | Official careers URL | Verification evidence (2026-12-26) |
|---|---|---|---|---|
| Groww | greenhouse | `groww` | `https://groww.in/careers` | Official careers page linked to `https://job-boards.eu.greenhouse.io/groww`; public API returned HTTP 200 with 8 jobs. |
| Meesho | lever | `meesho` | `https://www.meesho.io/jobs` | Official jobs page script referenced `https://api.lever.co/v0/postings/meesho`; public endpoint returned HTTP 200 with 63 postings. |
| Supabase | ashby | `supabase` | `https://supabase.com/careers` | Official careers page linked to `https://jobs.ashbyhq.com/supabase/<job-uuid>`; public API with `includeCompensation=true` returned HTTP 200 with 77 jobs. |

Only these verified boards are seeded. Adding another company requires explicit verification of its official careers page and ATS board identifier; board IDs are never invented.

## Database

Database: SQLite
Path: `database/jobs.db`

Real database state after Task 04.2 (unchanged by documentation-only Task 04.3): still 6 existing jobs, pre-migration schema (no `companies` table and no `apply_url` column), SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`, size 40960 bytes, mtime_ns 1798274898368450200, unchanged by Task 04/04.1/04.2 work and read-only dry-run diagnostics. No normal live save run has been executed. The `companies` and `apply_url` migrations will run on the next normal save-mode startup after Product Manager approval.

Schema changes in Task 04 / Task 04.1 / Task 04.2:
- Task 04: new `companies` table and unique index `idx_companies_provider_board_id`.
- Task 04.1: new `jobs.apply_url TEXT DEFAULT ''` column (migration-safe, existing rows/statuses preserved).
- Task 04.2: no schema change; UPSERT preserves existing stored `apply_url` when incoming value is empty/missing, and `status` is not updated on conflict.
- No deletions/resets; no other existing job columns removed or changed.

## Out of Scope for Task 04

No Indeed/Naukri/Hirect integration, arbitrary scraping or company discovery, dashboard, automated applications, resume uploads, CAPTCHA bypass, login automation, application submission, paid APIs/scraping/cloud dependencies, threshold changes, or `cleanup_jobs.py`/normal live save execution.
