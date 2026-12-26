# DEVELOPMENT TASKS

## P0 — Critical

- [x] Fix matcher function argument integration in app.py.
- [x] Fix matcher function argument integration in cleanup_jobs.py.
- [x] Use MINIMUM_MATCH_SCORE consistently.
- [x] Add automated matcher tests.
- [x] Verify irrelevant jobs are rejected.

Task 01 verification (2026-12-26): 20 matcher unit tests passed; database backup and score recalculation completed.

## P1 - Job Search Reliability

- [x] Add API retry and exponential backoff.
- [x] Improve API error logging.
- [x] Prevent duplicate jobs across sources.
- [x] Normalize locations consistently.
- [x] Review Remotive "Worldwide" listings for actual India eligibility.
- [ ] Improve experience filtering.

Task 02 verification (2026-12-26): 23 new mocked tests passed; full suite 43 tests passed; no live API calls and no database changes were made.

Task 02.1 verification (2026-12-26): Retry-After policy corrected (values above `max_backoff` now defer the retry and raise `HTTPError` instead of retrying early); full mocked suite 50 tests passed (net +7 vs Task 02); one controlled live smoke test executed (exit code 0) with no database changes.

Task 03 verification (2026-12-26): Unified ingestion pipeline integrates Youth4work + Remotive, normalizes to common fields, enforces Nagpur/Pune/Hyderabad on-site and explicit-India remote location rules, rejects/flags ambiguous remote (including Worldwide) and missing locations, uses only `engine/job_matcher.py` with threshold 70, prevents duplicates via normalized URL or conservative company+title+location, adds insert/update status tracking and safe dry-run. Full mocked suite 81 tests passed (31 new); compile exit 0. One controlled live `app.py --dry-run` executed (exit 0, read-only, no DB writes): fetched Youth4work 14 + Remotive 11 = 25 normalized; location rejected 11 (7 ambiguous review); low-match rejected 14; duplicate 0; accepted 0; saved 0; updated 0; source errors none; `database/jobs.db` unchanged (same SHA-256, 6 rows). No schema migration. Task 03 committed and pushed in `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183` ("task completed"), matching `origin/main`.

## Task 04 - Company Career Pages + ATS Integrations (committed and pushed in 753ec71)

Repository state after Task 04 commit: branch `main`; latest commit `753ec71b620816573793d0eb21363d86d9153855` ("task 4 completed", 2026-12-26T19:45:12+05:30), matching `origin/main` (`0 0`). Task 04 was committed and pushed; working tree was clean at the beginning of Task 04.1. (Current HEAD is now `d0be007` after Task 04.1; Task 04.2 is the current task.)

- [x] Migration-safe SQLite company registry (`companies` table, unique `(provider, board_id)`, add/update/disable/list/update-fetch-status functions, existing jobs/statuses preserved, no deletes/resets).
- [x] Seed only verified boards with stored evidence: Groww (`greenhouse`/`groww`), Meesho (`lever`/`meesho`), Supabase (`ashby`/`supabase`). No invented board IDs or automatic company discovery.
- [x] Greenhouse public Job Board API connector (`sources/greenhouse.py`) using shared `request_json`; public published jobs only; malformed entries handled safely.
- [x] Lever public postings API connector (`sources/lever.py`) using shared `request_json`; `mode=json`, `limit`/`skip` pagination with spacing; public postings only; optional fields handled safely.
- [x] Ashby public Job Posting API connector (`sources/ashby.py`) using shared `request_json`; public listed jobs only; secondary locations, compensation, timestamps and URLs extracted.
- [x] Extend common normalization for Greenhouse/Lever/Ashby with source-prefixed IDs (`greenhouse_<job_id>`, `lever_<board>_<job_id>`, `ashby_<board>_<job_id>`), preserving the common field shape and Youth4work/Remotive behavior.
- [x] Extend `engine/pipeline.py`: active registry companies, per-source/per-company failure isolation, one fetch per board per run, request spacing, company/provider/board error logging, registry status writes only in save mode, dry-run strictly read-only with planned insert/update reporting.
- [x] Keep existing location eligibility, single `engine/job_matcher.py` threshold 70, duplicate detection and official URLs; preserve Youth4work/Remotive pipeline behavior.
- [x] Automated mocked tests using temporary SQLite; existing Youth4work/Remotive tests still pass; Task 04 suite 112 tests pass; compile exit 0.
- [x] Controlled live read-only ATS smoke (one verified board per provider, no real DB writes).
- [x] Update Task 04 docs (`PROJECT_STATUS.md`, `TASKS.md`, `ARCHITECTURE.md`, `TESTING.md`, `CHANGELOG.md`, `SESSION_HANDOFF.md`).
- [x] Product Manager review and commit/push completed in `753ec71`.
- [ ] Normal live save run against the real database (not executed; requires PM approval).

Task 04 verification (2026-12-26):
- Mocked suite: `Ran 112 tests in 4.805s` - `OK` (exit 0). New tests: `tests/test_ats_sources.py` 14, `tests/test_ats_pipeline.py` 11, `tests/test_database.py` +4, `tests/test_job_normalization.py` +2. Compile check (28 files) exit 0.
- Live read-only smoke: Groww/Greenhouse 8, Meesho/Lever 63, Supabase/Ashby 77 = 148 fetched and normalized; 146 location-rejected (77 ambiguous remote flagged for review); 2 low-match rejected; duplicate 0; accepted 0; would insert/update 0/0; source errors none. Real `database/jobs.db` unchanged (size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`, 6 rows).
- Known limitation: live smoke accepted 0 jobs; real DB remains pre-migration until a normal save-mode run.

## Task 04.1 - Apply URL Persistence + Documentation Correction (committed and pushed in d0be007)

Actual repository state at the beginning of Task 04.1: `main`, latest commit `753ec71b620816573793d0eb21363d86d9153855` (Task 04 committed/pushed), working tree clean. Task 04.1 changes were later committed and pushed in `d0be007`.

- [x] Add `apply_url` to `COMMON_JOB_FIELDS` and preserve source-provided apply URL from Greenhouse, Lever and Ashby; no fabricated fallback; empty for sources without a separate apply URL unless payload provides one.
- [x] Add migration-safe `apply_url TEXT DEFAULT ''` column to SQLite `jobs` via `PRAGMA table_info`/`ALTER TABLE`; existing rows/fields/statuses preserved with empty backfill.
- [x] Update `save_job_with_status()` insert and update SQL to include `apply_url`; repeated ingestion updates `apply_url` without resetting `status`.
- [x] Add tests: apply_url normalization all 3 ATS providers, insert persistence, repeated-ingestion update preserving status, legacy DB migration without apply_url, no fabrication; existing Youth4work/Remotive tests pass; dry-run still performs no writes.
- [x] Full mocked suite 114 tests pass (`Ran 114 tests in 2.803s`, `OK`, exit 0); compile check (28 files) exit 0.
- [x] Controlled live read-only diagnostic dry-run completed; rejection reasons, samples and low-match jobs recorded in `docs/SESSION_HANDOFF.md`; real DB unchanged.
- [x] Update `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md` with actual repository state; synchronize `docs/ARCHITECTURE.md` and `docs/TESTING.md` for apply_url/15 fields/114 tests.
- [x] Product Manager review and commit/push completed in `d0be00759a317791351dc03955b2e33800caa4df` ("feat: Implement apply_url persistence and related tests for ATS integrations", 2026-12-26T19:59:16+05:30).
- [ ] Normal live save run against real database (not executed; requires PM approval).

Task 04.1 verification (2026-12-26):
- Mocked suite: 114 tests pass (`Ran 114 tests in 2.803s`, `OK`, exit 0). Changes at Task 04.1: `tests/test_job_normalization.py` +1 (now 7), `tests/test_database.py` +1 (now 8), `tests/test_ats_pipeline.py` assertions extended (still 11). Compile check exit 0.
- Controlled read-only diagnostic dry-run (actual ATS APIs, one verified board per provider, Youth4work/Remotive stubbed, write functions guarded): 148 fetched/normalized (8/63/77); location rejected 146 (`ambiguous_remote_location` 77 review required; `outside_target_locations` 69); eligible location 2; low-match rejected 2 (Meesho/Lever, score 0 each); duplicate 0; accepted 0; would insert/update 0/0; source errors none. Real DB unchanged (same size/mtime/SHA-256; tables `jobs`, `sqlite_sequence`; 6 rows; no `apply_url` column/`companies` table yet).

## Task 04.2 - Preserve Existing Apply URLs + Final Documentation Sync (CURRENT TASK; implemented and verified locally; UNCOMMITTED; NOT complete pending Product Manager review)

Actual repository state at the beginning of Task 04.2: branch `main`, latest commit `d0be00759a317791351dc03955b2e33800caa4df` ("feat: Implement apply_url persistence and related tests for ATS integrations", 2026-12-26T19:59:16+05:30), matching `origin/main` (`0 0`); Task 04.1 committed and pushed there; working tree clean.

- [x] Update `database/db.py` UPSERT so incoming non-empty `apply_url` updates the stored value and empty/missing incoming `apply_url` preserves the existing stored value via `COALESCE(NULLIF(excluded.apply_url, ''), jobs.apply_url, '')`; new jobs without `apply_url` store `""`.
- [x] Do not change job status, other job fields, schema, matcher logic or location rules.
- [x] Add regression test covering: insert v1 -> update v2 -> re-save with empty `apply_url` still v2 -> re-save without `apply_url` key still v2 -> `status='applied'` preserved -> new job without `apply_url` stores `""`.
- [x] Full mocked suite 115 tests pass (new `test_database` test passes); compile check (28 files) exit 0.
- [x] Update `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/TESTING.md` with actual Git state (`d0be007`, Task 04.1 committed/pushed, Task 04.2 current).
- [ ] Product Manager review; commit/push only if explicitly approved (not performed; Task 04.2 not complete).
- [ ] Normal live save run against real database (not executed; requires PM approval).

Task 04.2 verification (2026-12-26):
- Mocked suite: 115 tests pass (`Ran 115 tests in 4.110s`, `OK`, exit 0). Changes: `tests/test_database.py` +1 (now 9; `test_repeated_saves_preserve_apply_url_when_incoming_is_empty_or_missing`); all other test files unchanged.
- Compile check (28 files): exit code 0.
- Real `database/jobs.db` unchanged (size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`; tables `jobs`, `sqlite_sequence`; 6 rows; still no `apply_url` column or `companies` table).
- No live run, no save-mode execution, no `cleanup_jobs.py`, no commit/push performed in Task 04.2.

## Next Roadmap (Task 05-08; not started)

- [ ] **Task 05:** Indeed, Naukri and Hirect integration feasibility and supported connectors.
- [ ] **Task 06:** Dashboard.
- [ ] **Task 07:** Resume/profile and application tracking.
- [ ] **Task 08:** Assisted application automation with user approval before final submission.

### Task 06 Dashboard details (when assigned)
- [ ] Review current dashboard implementation.
- [ ] Add job search and filtering.
- [ ] Add match score display.
- [ ] Add source and application links.
- [ ] Add application status tracking.

### Future items beyond the Task 05-08 roadmap
- [ ] Add scheduled job searches.
- [ ] Add notifications.
- [ ] Add job-search reports.

## Known Issue
Live dry-runs under the current location eligibility and matcher threshold have accepted 0 jobs: Task 03 fetched 25 accepted 0; Task 04 smoke fetched 148 accepted 0; Task 04.1 diagnostic fetched 148 with `ambiguous_remote_location` 77 (review required), `outside_target_locations` 69, and 2 low-match rejected at score 0. Actual job relevance, strictness of location eligibility for ATS boards, and source coverage need further investigation with the Product Manager. This is separate from the documented mocked/temp-DB verification. Task 04.2 did not change location rules or threshold 70.

## Completion Rule
A task is complete only after code changes, verification and Product Manager review. Task 04.1 is committed and pushed in `d0be007`; Task 04 is committed and pushed in `753ec71`. Task 04.2 is implemented and verified locally (115 mocked tests, compile exit 0) but is NOT complete, committed or pushed; it awaits Product Manager review.
