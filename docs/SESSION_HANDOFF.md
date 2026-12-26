# SESSION HANDOFF

Last Updated: 2026-12-26 (Task 04)

## Current Objective
Task 04: Company Career Pages + ATS Integrations (Greenhouse, Lever, Ashby) - implemented, tested and live-smoke verified locally. **Status: UNCOMMITTED; awaiting Product Manager review before any commit/push or further work.**

Next development task after PM approval: Task 05 - Indeed, Naukri and Hirect integration feasibility and supported connectors (not started).

## Git Status (actual, verified 2026-12-26)

- Branch: `main`
- Latest commit (HEAD): `0518cb3f2dae80f98f496ad111fd54f0f9577b78` ("task completed after 2.1", authored 2026-12-26T19:23:12+05:30)
- Tracking: `git rev-list --left-right --count origin/main...HEAD` returned `0 0` (HEAD matches `origin/main`)
- Task 04 changes are **not committed and not pushed**. No commit or push was performed.
- Working tree at end of Task 04 (`git status --short --untracked-files=all`):
  - Modified: `database/db.py`, `engine/job_normalization.py`, `engine/pipeline.py`, `sources/greenhouse.py`, `sources/lever.py`, `tests/test_database.py`, `tests/test_job_normalization.py`, `tests/test_pipeline.py`, `docs/PROJECT_STATUS.md`, `docs/TASKS.md`, `docs/ARCHITECTURE.md`, `docs/TESTING.md`, `docs/CHANGELOG.md`, `docs/SESSION_HANDOFF.md`
  - New/untracked: `sources/ashby.py`, `tests/test_ats_sources.py`, `tests/test_ats_pipeline.py`
- Note: `sources/greenhouse.py` and `sources/lever.py` existed as empty tracked files before Task 04 and were implemented rather than created. Git printed LF->CRLF normalization warnings for modified text files; no line-ending changes were made deliberately.

## Completed in Task 04 (uncommitted, awaiting Product Manager review)

1. **Company registry in `database/db.py`**:
   - Migration-safe `companies` table: `id, name, careers_url, provider, board_id, active, last_checked_at, last_success_at, last_error, verification_url, verification_evidence, verified_at, created_at, updated_at`, `UNIQUE(provider, board_id)` and unique index `idx_companies_provider_board_id`.
   - Existing `jobs` table/rows/statuses and `fetch_existing_jobs`, `save_job_with_status`, `save_job` preserved. No deletion/reset logic.
   - `initialize_database()` creates tables/columns if missing, adds missing columns to a partial `companies` table via `PRAGMA table_info`, and inserts verified seeds with `INSERT OR IGNORE` so re-initialization preserves existing/disabled state.
   - Functions: `add_company`, `update_company`, `disable_company` (sets active=0, keeps row), `list_companies(active_only=False, read_only=False)`, `update_company_fetch_status(company_id, *, success, error=None, checked_at=None)`.
   - Failures set `last_checked_at` + `last_error` and keep prior `last_success_at`; success sets `last_checked_at` and `last_success_at` and clears `last_error`.
   - `list_companies(active_only=True, read_only=True)` returns in-memory verified seeds when the DB/table is absent, allowing dry-run before migration without creating/writing SQLite. If table exists, its rows are authoritative.
   - Real `database/jobs.db` still has the old schema (no `companies` table) because the migration has not been run on it.

2. **Verified seeded companies (evidence stored in DB seeds; 2026-12-26)**:
   | Company | Provider | Board ID | Official careers URL | Verification evidence |
   |---|---|---|---|---|
   | Groww | greenhouse | `groww` | `https://groww.in/careers` | Official careers page linked to `https://job-boards.eu.greenhouse.io/groww`; public API returned HTTP 200 with 8 jobs. |
   | Meesho | lever | `meesho` | `https://www.meesho.io/jobs` | Official jobs page script referenced `https://api.lever.co/v0/postings/meesho`; public endpoint returned HTTP 200 with 63 postings. |
   | Supabase | ashby | `supabase` | `https://supabase.com/careers` | Official careers page linked to `https://jobs.ashbyhq.com/supabase/<job-uuid>`; public API with `includeCompensation=true` returned HTTP 200 with 77 jobs. |
   - Only verified boards were seeded. No board IDs invented, no automatic company discovery or arbitrary scraping.

3. **Connectors (all use shared `sources/http_client.py` `request_json`, timeout 30s, JSON headers/User-Agent, safe malformed handling, provider/company/board logging)**:
   - `sources/greenhouse.py`: `https://boards-api.greenhouse.io/v1/boards/{board_id}/jobs?content=true`; published public jobs only; HTML-unescaped description; ID/title/company/location/departments/employment type/URLs (`absolute_url`, apply fallback)/updated/published timestamps/remote inference; raw ID `<job_id>`.
   - `sources/lever.py`: `https://api.lever.co/v0/postings/{board_id}` with `mode=json&limit=50&skip=N`; max 20 pages, 1.0s delay between pages, stops on empty/short/duplicate page; excludes internal/draft/closed/confidential; extracts categories/team/department, locations from `categories.location` + `allLocations`, commitment, workplace type, hosted/apply URLs, salary range text/min/max, `createdAt`; raw ID `<board_id>_<job_id>`.
   - `sources/ashby.py`: `https://api.ashbyhq.com/posting-api/job-board/{board_id}?includeCompensation=true` (public posting API, not authenticated `jobPosting.list`); filters `isListed:false` and non-public flags/states; combines primary + `secondaryLocations`; compensation summary/`summaryComponents` salary min/max; department/team/employment type/workplace/remote; job/apply URLs; published/updated timestamps; raw ID `<board_id>_<job_id>`.

4. **Normalization (`engine/job_normalization.py`)**:
   - Supports `Youth4work`, `Remotive`, `Greenhouse`, `Lever`, `Ashby` while preserving exact 14-field order: `external_id, title, company, location, description, skills, job_url, source, experience_required, employment_type, salary, salary_min, salary_max, is_remote`.
   - Stable source-prefixed IDs: `greenhouse_<job_id>`, `lever_<board_id>_<job_id>`, `ashby_<board_id>_<job_id>` (prefix not doubled).
   - Exact location text preserved; ATS `is_remote` defaults false unless provider indicates remote; ATS salary text falls back to compensation summary; existing Youth4work/Remotive behavior unchanged.

5. **Pipeline (`engine/pipeline.py`)**:
   - After Youth4work/Remotive, reads active registry companies (`list_companies(active_only=True, read_only=True)`), fetches each board once per run (case-insensitive `(provider, board_id)` dedupe; increments `skipped_duplicate_boards`; `REQUEST_DELAY = 1.0` between company boards).
   - Per-company/provider/source try/except isolation; errors recorded in `source_errors` with context key `Provider:Company (board)` and detail `Type: message`; `company_fetches` records company/provider/board/fetched/status/error. Other boards/sources continue.
   - Save mode updates company fetch status (`last_checked_at`, `last_success_at`, `last_error`) only when not dry-run; status-update failure is logged and does not stop ingestion.
   - Dry-run never calls `initialize_database`, `save_job_with_status`, or `update_company_fetch_status`; uses read-only DB access; reports `would_insert`/`would_update` and `accepted_jobs` with `planned_action` `insert`/`update`.
   - Every accepted job still goes through existing location eligibility, single `engine/job_matcher.calculate_match_score(title, description, skills)` with threshold `MINIMUM_MATCH_SCORE = 70`, existing `DuplicateTracker`, and `save_job_with_status` in save mode. Official URLs are preserved; nothing invented.
   - `format_ingestion_summary` reports per-source counts (existing keys preserved; ATS provider keys added only when attempted), Company boards lines, rejection/duplicate counts, planned actions and source errors.

6. **Tests**:
   - `tests/test_ats_sources.py` (14): Greenhouse success/empty/malformed/error, Lever pagination/empty/public filter/error, Ashby success/empty/malformed/public filter/error.
   - `tests/test_ats_pipeline.py` (11): all-provider integration, company failure isolation, ATS failure isolation from Youth4work/Remotive, registry failure isolation, duplicate board fetch prevention, common matcher/threshold 70, location eligibility on ATS, cross-source duplicate with Remotive, repeated-run update preserving status, dry-run no-write, dry-run before registry migration.
   - `tests/test_database.py` +4 (now 7): seed preservation/re-init, add/update/disable/list validation, fetch-status timestamps/errors, read-only fallback/no-mutation.
   - `tests/test_job_normalization.py` +2 (now 6): ATS normalization, prefixed ID non-doubling.
   - `tests/test_pipeline.py`: existing 7 tests preserved; 4 helper guards/mocks added for `database.list_companies` and `update_company_fetch_status`.
   - Full suite: **112 mocked tests pass** (`Ran 112 tests in 4.805s`, `OK`, exit 0); compile check (28 files) exit 0.

7. **Live smoke and DB integrity (2026-12-26)**:
   - Controlled read-only harness ran `pipeline.run_ingestion(dry_run=True)` with `youth4work.fetch_jobs`/`remotive.fetch_jobs` stubbed to `[]` and `initialize_database`/`save_job_with_status`/`update_company_fetch_status` patched to raise if called.
   - Actual network results: Groww/greenhouse 8, Meesho/lever 63, Supabase/ashby 77 -> 148 fetched and normalized (0 invalid); 146 location-rejected (77 ambiguous remote flagged for review); 2 low-match rejected; duplicate 0; accepted 0; would insert/update 0/0; source errors none; all 3 company fetches `ok`.
   - Real DB unchanged: size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`, same 6 rows (`youth4work_...`, score 0 / Not Relevant / discovered). No migration, no writes.
   - Because accepted = 0, live insert/update/dedup/registry-write paths were not exercised; they are verified by mocked/temp-SQLite tests only.

## Last Recorded Commands and Actual Results

Mocked suite:
```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```
```text
Ran 112 tests in 4.805s
OK
```
Exit 0. Breakdown: 20 matcher + 20 HTTP client + 9 sources + 1 logging + 8 location + 6 normalization + 6 deduplication + 7 database + 7 pipeline + 14 ATS sources + 11 ATS pipeline + 3 app = 112.

Compile check:
```powershell
.\venv\Scripts\python.exe -m py_compile app.py cleanup_jobs.py config.py logging_config.py database\db.py engine\job_matcher.py engine\location_eligibility.py engine\job_normalization.py engine\deduplication.py engine\pipeline.py sources\http_client.py sources\youth4work.py sources\remotive.py sources\greenhouse.py sources\lever.py sources\ashby.py tests\test_http_client.py tests\test_sources.py tests\test_ats_sources.py tests\test_logging_config.py tests\test_job_matcher.py tests\test_location_eligibility.py tests\test_job_normalization.py tests\test_deduplication.py tests\test_database.py tests\test_pipeline.py tests\test_ats_pipeline.py tests\test_app.py
```
Exit code 0.

Live smoke summary (actual ATS calls, dry run):
```text
Fetched by source: Youth4work 0 (stubbed), Remotive 0 (stubbed), Greenhouse 8, Lever 63, Ashby 77
Normalized jobs: 148
Location rejected: 146 (ambiguous remote for review: 77)
Low-match rejected: 2
Duplicate candidates: 0
Accepted candidates: 0
New jobs saved: 0
Existing jobs updated: 0
Would insert: 0
Would update: 0
Database writes: none (dry run)
Source errors: none
Company boards: Groww (greenhouse:groww) 8 ok; Meesho (lever:meesho) 63 ok; Supabase (ashby:supabase) 77 ok
```

Git verification: branch `main`; HEAD `0518cb3f2dae80f98f496ad111fd54f0f9577b78`; `git rev-list --left-right --count origin/main...HEAD` -> `0 0`; working tree has the Task 04 modified/new files listed above, uncommitted.

## Prior Completed Work (committed history)
- Task 01: matcher argument fixes, alias normalization, role exclusions, threshold 70, 20 matcher tests, DB backup/recalculation.
- Task 02 (commit `20bd097`): shared HTTP helper with bounded retry/backoff, source migration to helper, centralized rotating logging, 43 mocked tests.
- Task 02.1 (commit `7c67026`): Retry-After above `max_backoff` defers/aborts with `HTTPError`; 50 mocked tests; controlled read-only smoke test; stale Git docs corrected.
- Task 03 (commit `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183`, "task completed"; latest commit `0518cb3f...` is the subsequent docs sync): unified ingestion pipeline, normalization, location validation, single common matcher, deduplication, insert/update DB reporting, safe dry-run, 81 mocked tests passing, one controlled live dry-run (25 fetched, accepted 0), DB unchanged.

## Current Problem / Remaining Risks
- **Known live relevance/coverage issue:** Task 04 live ATS smoke fetched 148 jobs and accepted 0 (146 location-rejected with 77 flagged for review; 2 low-match below 70). Task 03 accepted 0 of 25. Current location rules (Nagpur/Pune/Hyderabad on-site or explicit India remote) and strict matcher/threshold 70 yield no accepted jobs from these sources so far. Needs Product Manager-guided investigation; threshold/location rules were intentionally not changed in Task 04.
- Live Task 04 smoke did not exercise save/update/registry-timestamp paths because accepted 0. Mocked/temp-SQLite tests cover them.
- Real DB remains on pre-Task-04 schema (no `companies` table); next normal save run will run migration. No normal `app.py` save run and no `cleanup_jobs.py` executed.
- ATS raw `skills` are generally empty; ATS-specific fields (department/team/workplace/timestamps) are not persisted in the 14 common fields. Lever pagination capped at 20 pages × 50. Only 3 verified boards seeded; no discovery automation.
- Experience filtering (P1) remains open. Dashboard, Indeed/Naukri/Hirect, resume/profile and assisted automation are not implemented.
- Task 04 changes uncommitted; line-ending warnings existed in Git output but no functional issue observed.
- Existing 6 DB jobs remain all score 0 / Not Relevant / discovered.

## Next Exact Step
Wait for Product Manager review of Task 04 and approval to commit/push. **Do not commit or push without explicit approval. Do not start Task 05 or normal save-mode execution until instructed.** If PM requests fixes, address them before any commit. Task 04 is otherwise ready for review using the files and results listed above.

## Do Not Repeat
- Do not commit or push Task 04 changes or docs without explicit Product Manager approval.
- Do not run normal live save mode against real SQLite, do not run `cleanup_jobs.py`, and do not delete/reset the database or registry records without approval. `--dry-run` is read-only and safe; a save-mode run will migrate `database/jobs.db` by creating `companies`/seeding rows.
- Do not make live API calls inside automated tests; keep tests mocked.
- Do not alter matcher scoring/threshold 70, location eligibility rules, shared HTTP retry policy or existing source endpoints unless explicitly assigned.
- Do not invent board IDs/verification evidence or auto-discover companies; only verified official careers page + ATS board pairs may be seeded/added.
- Do not treat "Worldwide", missing locations or ambiguous remote locations as India-eligible; they must remain rejected/flagged for review.
- Do not start dashboard, Indeed/Naukri/Hirect, resume/profile or assisted auto-apply without assigned task instructions.
- Do not commit `database/jobs.db`, `database/backups/`, `logs/`, `venv/`, or `__pycache__/`.
