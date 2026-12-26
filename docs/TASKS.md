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

## Task 04 - Company Career Pages + ATS Integrations (implemented and verified locally; UNCOMMITTED; awaiting Product Manager review)

- [x] Migration-safe SQLite company registry (`companies` table, unique `(provider, board_id)`, add/update/disable/list/update-fetch-status functions, existing jobs/statuses preserved, no deletes/resets).
- [x] Seed only verified boards with stored evidence: Groww (`greenhouse`/`groww`), Meesho (`lever`/`meesho`), Supabase (`ashby`/`supabase`). No invented board IDs or automatic company discovery.
- [x] Greenhouse public Job Board API connector (`sources/greenhouse.py`) using shared `request_json`; public published jobs only; malformed entries handled safely.
- [x] Lever public postings API connector (`sources/lever.py`) using shared `request_json`; `mode=json`, `limit`/`skip` pagination with spacing; public postings only; optional fields handled safely.
- [x] Ashby public Job Posting API connector (`sources/ashby.py`) using shared `request_json`; public listed jobs only; secondary locations, compensation, timestamps and URLs extracted.
- [x] Extend common normalization for Greenhouse/Lever/Ashby with source-prefixed IDs (`greenhouse_<job_id>`, `lever_<board>_<job_id>`, `ashby_<board>_<job_id>`), preserving the 14-field shape and Youth4work/Remotive behavior.
- [x] Extend `engine/pipeline.py`: active registry companies, per-source/per-company failure isolation, one fetch per board per run, request spacing, company/provider/board error logging, registry status writes only in save mode, dry-run strictly read-only with planned insert/update reporting.
- [x] Keep existing location eligibility, single `engine/job_matcher.py` threshold 70, duplicate detection and official URLs; preserve Youth4work/Remotive pipeline behavior.
- [x] Automated mocked tests using temporary SQLite; existing Youth4work/Remotive tests still pass; full suite 112 tests pass; compile exit 0.
- [x] Controlled live read-only ATS smoke (one verified board per provider, no real DB writes).
- [x] Update `docs/PROJECT_STATUS.md`, `docs/TASKS.md`, `docs/ARCHITECTURE.md`, `docs/TESTING.md`, `docs/CHANGELOG.md`, `docs/SESSION_HANDOFF.md`.
- [ ] Product Manager review; commit/push only if explicitly approved.
- [ ] Normal live save run against the real database (not executed; requires PM approval).

Task 04 verification (2026-12-26):
- Mocked suite: `Ran 112 tests in 4.805s` - `OK` (exit 0). New tests: `tests/test_ats_sources.py` 14, `tests/test_ats_pipeline.py` 11, `tests/test_database.py` +4, `tests/test_job_normalization.py` +2; `tests/test_pipeline.py` existing tests updated to isolate registry. Compile check (28 files) exit 0.
- Live read-only smoke (actual ATS network calls, Youth4work/Remotive stubbed, write functions guarded): Groww/Greenhouse 8, Meesho/Lever 63, Supabase/Ashby 77 = 148 fetched and normalized; 146 location-rejected (77 ambiguous remote flagged for review); 2 low-match rejected; duplicate 0; accepted 0; would insert/update 0/0; source errors none. Real `database/jobs.db` unchanged: size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`, 6 rows same.
- Known limitation: live smoke accepted 0 jobs, so live persistence/status-update paths were not exercised; verified only with mocked/temp-SQLite tests. Real DB remains on pre-Task-04 schema (no `companies` table) until a normal save-mode run migrates it. The 0-accepted live relevance/coverage issue continues from Task 03 and needs PM-guided investigation; threshold/location rules were not changed.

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
- [ ] Generate job-search reports.

## Known Issue
Live dry-runs under the current location eligibility and matcher threshold have accepted 0 jobs: Task 03 fetched 25 accepted 0; Task 04 ATS smoke fetched 148, accepted 0 (146 location-rejected with 77 flagged for review, 2 low-match rejected). Actual job relevance, strictness of location eligibility for ATS boards, and source coverage need further investigation with the Product Manager. This is separate from the documented mocked/temp-DB verification.

## Completion Rule
A task is complete only after code changes and verification. Task 04 is locally implemented/verified but remains pending Product Manager review and is not committed/pushed.
