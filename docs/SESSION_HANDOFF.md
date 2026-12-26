# SESSION HANDOFF

Last Updated: 2026-12-26

## Current Objective
Task 03: Unified Job Ingestion Pipeline.  
Status: Implementation, mocked tests, controlled live dry-run and documentation completed. Changes are uncommitted. Awaiting Product Manager review/approval; do not commit or push.

## Git Status (actual, verified on 2026-12-26)
Branch: `main`  
Latest commit: `7c670263973d459fda275ef31c656eba34655420` (`7c67026`, "task 2.1 worked", authored `2026-12-26T15:11:19+05:30`)  
Remote verification: `git ls-remote origin refs/heads/main` returned `7c670263973d459fda275ef31c656eba34655420 refs/heads/main`, so the latest commit is pushed and matches `origin/main`.  
Tracking: `git rev-list --left-right --count origin/main...HEAD` returned `0 0`.  
Working tree at start of Task 03: clean.  
Task 03 working tree: uncommitted changes only (listed below). No commit and no push were performed in Task 03.

## Prior Completed Work (committed history)
- Task 01: matcher argument fixes, alias normalization, role exclusions, threshold 70, 20 matcher tests, DB backup/recalculation.
- Task 02 (commit `20bd097`): shared HTTP helper with bounded retry/backoff, source migration to helper, centralized rotating logging, 43 mocked tests.
- Task 02.1 (commit `7c67026`): Retry-After above `max_backoff` defers/aborts with `HTTPError`; 50 mocked tests; controlled read-only smoke test; stale Git docs corrected.

## Completed in Task 03 (uncommitted)
1. Added `engine/pipeline.py`: unified ingestion orchestrator. Calls both `youth4work.fetch_jobs()` and `remotive.fetch_jobs()` independently (one exception is recorded in `source_errors`, the other source continues), normalizes, validates location, applies `engine/job_matcher.py` only, checks duplicates, saves via `database.save_job_with_status`, reports counts, supports `dry_run=True`.
2. Added `engine/job_normalization.py`: maps both sources into 14 common DB-compatible fields (`external_id, title, company, location, description, skills, job_url, source, experience_required, employment_type, salary, salary_min, salary_max, is_remote`); source-prefixed IDs (`youth4work_<id>`, `remotive_<id>`); maps Remotive `company_name`, `candidate_required_location`, `tags`, `job_type`, `salary`, `url`; preserves exact location text.
3. Added `engine/location_eligibility.py`: on-site/hybrid eligible only for Nagpur/Pune/Hyderabad; remote eligible only when location explicitly mentions India; missing/blank rejected; ambiguous remote locations (Worldwide, Anywhere, APAC, etc.) rejected and flagged `review_required`; phrase boundary matching so "Indianapolis"/"Puneet" do not match.
4. Added `engine/deduplication.py`: canonical normalized URL (lowercase scheme/host, strip `www.`, default ports, fragments, tracking params, trailing slash, sort query) or exact normalized company+title+location triple only when all three are non-empty; never title-only; same existing external ID = update; duplicate in same run = skip.
5. Updated `sources/remotive.py`: preserves endpoint, params, headers, timeout, retry/backoff, malformed response handling and per-term isolation; returns raw unique candidates; removed separate Remotive scoring and old location filtering so pipeline's single matcher/location rule govern ingestion.
6. Updated `database/db.py`: added `save_job_with_status(job)` returning `inserted`/`updated`/`skipped` and read-only `fetch_existing_jobs()` using SQLite URI `mode=ro` (returns [] without creating missing DB); kept `save_job()` boolean API unchanged; preserves existing status/created_at; no schema migration required.
7. Updated `app.py`: uses unified pipeline for both sources; `--dry-run` skips DB initialization and writes, prints summary; unknown args exit 2; prints accepted job details and ingestion summary.
8. Added 31 mocked tests: location 8, normalization 4, dedup 6, database 3, pipeline 7, app 3. Updated Remotive source tests (count stays 9 total source tests).
9. Executed live read-only dry-run `app.py --dry-run` once (exit 0, no DB writes): fetched Youth4work 14 + Remotive 11 = 25 normalized; location rejected 11 (7 ambiguous review); low-match rejected 14; duplicate 0; accepted 0; saved 0; updated 0; source errors none.
10. Updated `docs/PROJECT_STATUS.md`, `docs/TASKS.md`, `docs/TESTING.md`, `docs/CHANGELOG.md`, `docs/SESSION_HANDOFF.md` with Task 03 details and actual command outputs.

## Current Working Files (uncommitted Task 03 changes)

Modified:
- `app.py`
- `database/db.py`
- `sources/remotive.py`
- `tests/test_sources.py`
- `docs/PROJECT_STATUS.md`
- `docs/TASKS.md`
- `docs/TESTING.md`
- `docs/CHANGELOG.md`
- `docs/SESSION_HANDOFF.md`

New (untracked):
- `engine/deduplication.py`
- `engine/job_normalization.py`
- `engine/location_eligibility.py`
- `engine/pipeline.py`
- `tests/test_app.py`
- `tests/test_database.py`
- `tests/test_deduplication.py`
- `tests/test_job_normalization.py`
- `tests/test_location_eligibility.py`
- `tests/test_pipeline.py`

Ignored runtime data (do not commit):
- `logs/` (including `logs/jobhunt.log`)
- `database/jobs.db`
- `database/backups/`
- `venv/`, `__pycache__/`, `uploads/`

## Last Commands Executed and Actual Results

Mocked full suite:
```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```
```text
Ran 81 tests in 0.682s
OK
```
Exit code: 0. Breakdown: 20 matcher + 20 HTTP client + 9 source reliability + 1 logging + 8 location + 4 normalization + 6 dedup + 3 database + 7 pipeline + 3 app.

Compile check:
```powershell
.\venv\Scripts\python.exe -m py_compile app.py cleanup_jobs.py config.py logging_config.py database\db.py engine\job_matcher.py engine\location_eligibility.py engine\job_normalization.py engine\deduplication.py engine\pipeline.py sources\http_client.py sources\youth4work.py sources\remotive.py tests\test_http_client.py tests\test_sources.py tests\test_logging_config.py tests\test_job_matcher.py tests\test_location_eligibility.py tests\test_job_normalization.py tests\test_deduplication.py tests\test_database.py tests\test_pipeline.py tests\test_app.py
```
Exit code: 0.

Controlled live dry-run (actual APIs, read-only, no DB writes):
```powershell
.\venv\Scripts\python.exe app.py --dry-run
```
Exit code: 0
```text
INGESTION SUMMARY
Mode: DRY RUN (no database writes)
Fetched jobs per source:
  - Youth4work: 14
  - Remotive: 11
Normalized jobs: 25
Location rejected: 11 (ambiguous remote for review: 7)
Low-match rejected: 14
Duplicate candidates: 0
Accepted candidates: 0
New jobs saved: 0
Existing jobs updated: 0
Would insert: 0
Would update: 0
Database writes: none (dry run)
Source errors: none
```
Live observations:
- Youth4work: 14 unique jobs collected (3 cities x 9 queries; search_errors=0, detail_errors=0, location_mismatches=0); all 14 scored 0 under the common matcher and were rejected as low-match.
- Remotive: 11 unique raw jobs across 5 terms; all 11 location-rejected: 6 `Worldwide` plus 1 broad multi-region list flagged ambiguous review (7 total); 4 non-India (`USA` / USA/Canada timezones).
- No job was accepted, so live save/update/duplicate paths were not exercised; covered only by mocked/temp-DB tests.

Database read-only verification before and after live dry-run:
- `database/jobs.db`: size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4` (identical before/after)
- 6 rows; scores/categories/statuses unchanged: `[(1, 0, 'Not Relevant', 'discovered'), ..., (6, 0, 'Not Relevant', 'discovered')]`
- No DB writes; `initialize_database` and `save_job_with_status` not called by dry-run (verified by tests and code); `cleanup_jobs.py` not run; normal `app.py` save run not executed.

Git verification commands:
```powershell
git status --short --untracked-files=all
git log -1 --format="%H%n%s%n%ad" --date=iso-strict
git ls-remote origin refs/heads/main
git rev-list --left-right --count origin/main...HEAD
```
Actual results: branch `main`; latest commit `7c670263973d459fda275ef31c656eba34655420` ("task 2.1 worked", `2026-12-26T15:11:19+05:30`); remote returns same hash; tracking count `0 0`; Task 03 working files uncommitted as listed above.

## Current Problem / Remaining Risks
- Live dry-run accepted 0 jobs due strict location rules + strict matcher (Youth4work 14 low-match; Remotive 11 location-rejected). No live accepted job observed; live insert/update/dedup not exercised end-to-end.
- Normal live save run against real SQLite has not been executed; requires PM approval. `cleanup_jobs.py` prohibited.
- Remotive live dry-run returned no India-eligible listing; real India-eligible supply/query coverage remains unknown. Remotive now returns all raw candidates for pipeline filtering, so source-level `calculate_score`/`location_eligible` were removed.
- Dedup conservative triple (normalized company+title+location) could group distinct listings sharing all three values; URL normalization is primary. No schema migration was needed/performed.
- Experience filtering still open. Dashboard not implemented/verified; Greenhouse/Lever planned; auto-apply not implemented.
- Existing 6 jobs remain all score 0 / Not Relevant / discovered.

## Next Exact Step
Wait for Product Manager review/approval of Task 03. Do not commit or push until instructed. Recommended next task after approval: Task 04 dashboard development/review (P2), with remaining P1 experience filtering as a separate follow-up. Do not start Task 04 without instructions.

## Do Not Repeat
- Do not commit or push Task 03 changes without explicit Product Manager approval.
- Do not run `cleanup_jobs.py`, delete/reset the database, or run normal `app.py` save mode against real SQLite without approval. `app.py --dry-run` is read-only and safe.
- Do not make live API calls inside automated tests; keep tests mocked. Use controlled dry-run only if live verification is requested.
- Do not modify matcher scoring, threshold, or source endpoints/retry policies unless explicitly assigned.
- Do not assume "Worldwide" or missing location is India-eligible; ambiguous remote locations must stay rejected/flagged for review.
- Do not build dashboard, add Greenhouse/Lever, or implement auto-apply unless assigned.
- Do not commit `database/jobs.db`, `database/backups/`, `logs/`, `venv/`, or `__pycache__/`.
