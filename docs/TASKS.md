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

Repository state after Task 04 commit: branch `main`; latest commit `753ec71b620816573793d0eb21363d86d9153855` ("task 4 completed", 2026-12-26T19:45:12+05:30), matching `origin/main` (`0 0`). Task 04 was committed and pushed; working tree was clean at the beginning of Task 04.1. (Task 04.1 was later committed and pushed in `d0be007`; Task 04.2 was later committed and pushed in `3a5d096`, which is the current HEAD. Task 05 is ready for planning and not implemented.)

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

## Task 04.2 - Preserve Existing Apply URLs + Final Documentation Sync (committed and pushed in 3a5d096)

Actual repository state at the beginning of Task 04.2: branch `main`, latest commit `d0be00759a317791351dc03955b2e33800caa4df` ("feat: Implement apply_url persistence and related tests for ATS integrations", 2026-12-26T19:59:16+05:30), matching `origin/main` (`0 0`); Task 04.1 committed and pushed there; working tree clean. Task 04.2 was later reviewed and approved by the Product Manager and committed and pushed in `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` ("fix: preserve existing apply_url on ingestion and sync docs for task 04.2", 2026-12-26T20:19:02+05:30), which is the current HEAD.

- [x] Update `database/db.py` UPSERT so incoming non-empty `apply_url` updates the stored value and empty/missing incoming `apply_url` preserves the existing stored value via `COALESCE(NULLIF(excluded.apply_url, ''), jobs.apply_url, '')`; new jobs without `apply_url` store `""`.
- [x] Do not change job status, other job fields, schema, matcher logic or location rules.
- [x] Add regression test covering: insert v1 -> update v2 -> re-save with empty `apply_url` still v2 -> re-save without `apply_url` key still v2 -> `status='applied'` preserved -> new job without `apply_url` stores `""`.
- [x] Full mocked suite 115 tests pass (new `test_database` test passes); compile check (28 files) exit 0.
- [x] Update `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/TESTING.md` at implementation time with then-current Git state (`d0be007`, Task 04.1 committed/pushed, Task 04.2 uncommitted); Task 04.3 later corrects these status references.
- [x] Product Manager review completed; code change approved and commit/push completed in `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a`.
- [ ] Normal live save run against real database (not executed; requires PM approval).

Task 04.2 verification (2026-12-26):
- Mocked suite: 115 tests pass (`Ran 115 tests in 4.110s`, `OK`, exit 0). Changes: `tests/test_database.py` +1 (now 9; `test_repeated_saves_preserve_apply_url_when_incoming_is_empty_or_missing`); all other test files unchanged.
- Compile check (28 files): exit code 0.
- Real `database/jobs.db` unchanged (size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`; tables `jobs`, `sqlite_sequence`; 6 rows; still no `apply_url` column or `companies` table).
- No live run, save-mode execution or `cleanup_jobs.py` performed during Task 04.2 implementation. Task 04.2 was later committed and pushed in `3a5d096`.

## Task 04.3 - Correct Documentation After Task 04.2 Commit (CURRENT TASK; documentation-only; uncommitted; pending Product Manager review)

Actual repository state at the beginning of Task 04.3: branch `main`, latest commit `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` ("fix: preserve existing apply_url on ingestion and sync docs for task 04.2", 2026-12-26T20:19:02+05:30), matching `origin/main` (`0 0`); Task 04.2 committed and pushed there and approved by the Product Manager; working tree clean.

- [x] Inspect and correct `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/TESTING.md`, `docs/ARCHITECTURE.md`.
- [x] Mark Task 04.2 as committed and pushed in `3a5d096` and remove claims that it is uncommitted or awaiting Product Manager review.
- [x] Update latest-commit references to `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` and mark Task 05 (Indeed/Naukri/Hirect feasibility and supported connectors) as ready for planning, not implemented.
- [x] Preserve historical records, technical details, test results and known limitations; no application code, test files or database files modified; no live network calls, ingestion, cleanup or tests run in Task 04.3.
- [ ] Product Manager review of Task 04.3 documentation corrections; no commit or push performed (awaiting approval).

Task 04.3 verification (2026-12-26): documentation consistency review across all six files; `git diff --check`; `git status --short --branch --untracked-files=all`; `git diff` review. Only the six documentation files modified; no commit or push performed. Latest executed test result remains Task 04.2's `Ran 115 tests in 4.110s` / `OK` (exit 0), compile exit 0; no tests were run or claimed for Task 04.3.

## Next Roadmap (Task 05 ready for planning; Task 06-08 not started)

- [ ] **Task 05:** Indeed, Naukri and Hirect integration feasibility and supported connectors - ready for planning; not implemented.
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
A task is complete only after code changes (where applicable), verification and Product Manager review. Task 04.2 is committed and pushed in `3a5d096`; Task 04.1 is committed and pushed in `d0be007`; Task 04 is committed and pushed in `753ec71`. Task 04.3 documentation corrections are applied locally and await Product Manager review; they are uncommitted and not pushed. Task 05 is ready for planning; not implemented.
