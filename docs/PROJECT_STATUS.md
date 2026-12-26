# PROJECT STATUS

Last Updated: 2026-12-26 (Task 04.3)

## Overall Status

Project Stage: Initial Development. Task 01 (Matching Engine Stabilization), Task 02 (API Reliability and Error Logging), Task 02.1 (Retry-After correction and controlled live smoke test), Task 03 (Unified Job Ingestion Pipeline), Task 04 (Company Career Pages + ATS Integrations), Task 04.1 (Apply URL Persistence + Documentation Correction) and Task 04.2 (Preserve Existing Apply URLs + Final Documentation Sync) are committed and pushed. Task 04.2 was reviewed and approved by the Product Manager.

Actual repository state at the start of Task 04.3:
- Branch: `main`
- Latest commit (HEAD): `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` ("fix: preserve existing apply_url on ingestion and sync docs for task 04.2", authored 2026-12-26T20:19:02+05:30)
- Task 04.2 was committed and pushed in `3a5d096`; Task 04.1 was committed and pushed in `d0be007`; Task 04 was committed and pushed in `753ec71`.
- Tracking matches `origin/main` (`git rev-list --left-right --count origin/main...HEAD` returned `0 0`).
- The working tree was clean at the beginning of Task 04.3.

**Task 04.3: Correct Documentation After Task 04.2 Commit is the current documentation-only task. It corrects stale status references across the six documentation files; the documentation edits are uncommitted and no commit or push was performed.**

Last automated suite result (Task 04.2; unchanged because Task 04.3 is documentation-only): **115 mocked tests pass** (`Ran 115 tests in 4.110s`, `OK`, exit code 0), 1 more than Task 04.1's 114. Compile check (`py_compile`, 28 relevant files) exit code 0. No tests were run in Task 04.3 because no application code changed.

Task 04.2 change (committed and pushed in `3a5d096`): `save_job_with_status()` now upserts `apply_url = COALESCE(NULLIF(excluded.apply_url, ''), jobs.apply_url, '')`. A non-empty incoming `apply_url` updates the stored value; an empty or missing incoming `apply_url` preserves the existing stored value; new jobs without `apply_url` still store `""`. `status` and all other job fields/matching logic are unchanged.

No live network run or save run was performed in Task 04.2 (not requested). Real `database/jobs.db` remains unchanged (size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`, tables `jobs` + `sqlite_sequence`, 6 rows, still pre-migration without `apply_url` column or `companies` table).

Latest controlled read-only ATS diagnostic dry-run (Task 04.1, 2026-12-26, one verified board per provider, actual network calls, real DB read-only, Youth4work/Remotive stubbed, write functions guarded):
- Fetched/normalized: Groww/Greenhouse 8, Meesho/Lever 63, Supabase/Ashby 77 = 148; invalid 0.
- Location rejected: 146 (`ambiguous_remote_location`: 77, all flagged review required; `outside_target_locations`: 69).
- Eligible location: 2; low-match rejected: 2 (both Meesho/Lever, score 0, `Not Relevant`); duplicate 0; accepted 0; would insert/update 0/0; source errors none; all 3 company fetches `ok`.
- Because accepted = 0, live insert/update/apply_url persistence/registry-write paths were not exercised live; they are covered by mocked/temp-SQLite tests.

Known issue carried forward: live dry-runs (Task 03, Task 04, Task 04.1) have fetched jobs but accepted 0 under the current location eligibility and strict matcher/threshold 70. Actual job relevance and source coverage still need Product Manager-guided investigation. Location rules and threshold were not changed in Task 04, Task 04.1 or Task 04.2.

## Next Roadmap
- **Task 05:** Indeed, Naukri and Hirect integration feasibility and supported connectors - **ready for planning; not implemented**.
- **Task 06:** Dashboard - planned; not implemented.
- **Task 07:** Resume/profile and application tracking - planned; not implemented.
- **Task 08:** Assisted application automation with user approval before final submission - planned; not implemented.

Task 04.2 is committed and pushed in `3a5d096`. Task 05 is ready for planning but not implemented. No commit or push was performed for Task 04.3; the documentation corrections await Product Manager review.

## Implemented Components

| Component | Status | Notes |
|---|---|---|
| SQLite database | Implemented (extended Task 04.2) | Task 04 `companies` registry retained; Task 04.1 migration-safe `apply_url` column on `jobs` via `PRAGMA table_info` + `ALTER TABLE`; Task 04.2 UPSERT preserves non-empty update and existing value on empty/missing incoming `apply_url`; 9 database tests pass |
| HTTP reliability layer | Implemented | `sources/http_client.py`: bounded exponential backoff; Retry-After policy unchanged; retries 429/500/502/503/504 and connection/timeout errors; shared by all ATS connectors; 20 tests pass |
| Centralized logging | Implemented | `logging_config.py`: console + rotating file handler `logs/jobhunt.log`; 1 test passes |
| Youth4work API | Implemented | Existing connector unchanged; uses shared HTTP helper; 5 mocked reliability tests pass (inside 9 source tests) |
| Remotive API | Implemented | Existing connector unchanged; returns raw unique candidates; 4 mocked reliability tests pass |
| Company registry | Implemented (Task 04) | Seeded only with 3 verified companies (Groww/greenhouse, Meesho/lever, Supabase/ashby) with careers URL, verification URL, evidence and verified date; no discovery/arbitrary scraping; migration-safe and silent re-init preserves disabled/existing state |
| Greenhouse connector | Implemented (Task 04) | Public Job Board API `https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true`; public published jobs only; malformed entries skipped; extracts job/apply URLs |
| Lever connector | Implemented (Task 04) | Public postings API `https://api.lever.co/v0/postings/{board}` with `mode=json`, `limit`/`skip` pagination (50/page, max 20 pages, 1s spacing); public postings only; extracts hosted/apply URLs |
| Ashby connector | Implemented (Task 04) | Public Job Posting API `https://api.ashbyhq.com/posting-api/job-board/{board}?includeCompensation=true`; public listed jobs only; extracts job/apply URLs |
| Unified ingestion pipeline | Implemented (extended Task 04) | Existing sources + active ATS registry companies; per-source/per-company failure isolation; one board fetch per run; save-mode fetch-status updates; read-only dry-run with planned insert/update reporting; 11 ATS pipeline tests + existing 7 pipeline tests pass |
| Common job normalization | Implemented (extended Task 04.1) | `engine/job_normalization.py`: 15 common fields in fixed order now including `apply_url`; preserves ATS apply URL; no fabricated fallback; source-prefixed IDs `greenhouse_<id>`, `lever_<board>_<id>`, `ashby_<board>_<id>`; existing Youth4work/Remotive behavior preserved; 7 normalization tests pass |
| Location eligibility | Implemented | `engine/location_eligibility.py` unchanged: Nagpur/Pune/Hyderabad on-site; explicit India remote; missing/Worldwide/ambiguous rejected (ambiguous flagged review); 8 tests pass |
| Duplicate handling | Implemented | `engine/deduplication.py` unchanged; normalized URL or conservative company+title+location triple; same external ID updates; cross-source duplicate and repeated-run update tests pass |
| Job matcher | Implemented | `engine/job_matcher.py` unchanged: threshold `70` unchanged; all ATS jobs scored only through `calculate_match_score(title, description, skills)`; 20 tests pass |
| Job storage | Implemented (extended Task 04.2) | `save_job_with_status()` inserts `apply_url`; on conflict, non-empty incoming `apply_url` updates it and empty/missing incoming `apply_url` preserves the stored value (`COALESCE(NULLIF(excluded.apply_url, ''), jobs.apply_url, '')`); repeated ingestion never resets `status`; 9 database tests pass |
| Company careers pages | Implemented for 3 verified boards | Registry + ATS connectors; no careers-page scraping; not a generic discovery engine |
| Indeed / Naukri / Hirect connectors | Planned | Task 05 ready for planning; integration feasibility and supported connectors not implemented |
| Dashboard | Planned | Task 06; not implemented/verified |
| Resume/profile and application tracking | Planned | Task 07 |
| Assisted application automation | Planned | Task 08; user approval required before final submission |

## Current Task 04.3 - Correct Documentation After Task 04.2 Commit (documentation-only; uncommitted)

- Latest commit at start: `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` ("fix: preserve existing apply_url on ingestion and sync docs for task 04.2", 2026-12-26T20:19:02+05:30); Task 04.2 approved by Product Manager, committed and pushed.
- Updated only documentation: `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/TESTING.md`, `docs/ARCHITECTURE.md`.
- Corrections: Task 04.2 marked committed and pushed in `3a5d096`; latest commit references updated to `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a`; removed claims that Task 04.2 is uncommitted or awaiting Product Manager review; Task 05 marked ready for planning and not implemented; preserved historical records, technical details, test results and known limitations.
- No application code, test files, database files, matching/location rules, live calls, ingestion or cleanup were run or changed in Task 04.3. No tests were re-run or newly claimed for Task 04.3.
- No commit or push performed; these documentation edits remain uncommitted pending Product Manager review.

## Completed in Task 04.2 (committed and pushed in 3a5d096)

1. Updated `database/db.py` UPSERT in `save_job_with_status()`: `apply_url = COALESCE(NULLIF(excluded.apply_url, ''), jobs.apply_url, '')`.
   - Incoming non-empty `apply_url` updates the stored value.
   - Incoming empty `""` or missing/`None` `apply_url` preserves the existing stored value.
   - New jobs without `apply_url` still store `""` through the insert parameter `job.get("apply_url") or ""`.
   - `status` remains excluded from the `ON CONFLICT ... DO UPDATE SET` clause; no other job fields or matching logic changed.
2. Added regression test `tests/test_database.py::DatabaseInterfaceTests.test_repeated_saves_preserve_apply_url_when_incoming_is_empty_or_missing` (database tests 8 -> 9; total suite 114 -> 115):
   - Insert with `apply_url` v1.
   - Re-save same job with `apply_url` v2; DB stores v2.
   - Re-save same job with empty `apply_url` `""`; DB still stores v2.
   - Re-save same job without `apply_url` key; DB still stores v2.
   - Existing `status='applied'` remains `applied` throughout.
   - New job without `apply_url` stores `""`.
3. Full mocked suite: **115 tests pass** (`Ran 115 tests in 4.110s`, `OK`, exit code 0). Compile check (28 files): exit code 0.
4. Updated `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/TESTING.md` at implementation time with the then-current Git state (`d0be007`, Task 04.2 uncommitted). Task 04.2 was subsequently reviewed and approved by the Product Manager and committed and pushed in `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` ("fix: preserve existing apply_url on ingestion and sync docs for task 04.2", 2026-12-26T20:19:02+05:30).
5. Task 04.3 documentation-only sync corrects the Task 04.2 status references across the six documentation files; no application code, tests or database files changed.

## Completed in Task 04.1 (committed and pushed in d0be007)

1. Added `apply_url` to `COMMON_JOB_FIELDS` in `engine/job_normalization.py` (now 15 fields, fixed order with `apply_url` after `job_url`).
2. Normalization preserves `apply_url`/`applyUrl` from Greenhouse, Lever and Ashby payloads; for Youth4work/Remotive or any source without a separate apply URL the value is empty unless the payload provides one. No fallback to `job_url` is added, so application URLs are not fabricated.
3. Added `apply_url TEXT DEFAULT ''` to the `jobs` table definition and migration-safe backfill in `database/db.py`: `initialize_database()` checks `PRAGMA table_info(jobs)` and executes `ALTER TABLE jobs ADD COLUMN apply_url TEXT DEFAULT ''` only when missing. Existing job rows/fields/statuses are preserved and get an empty `apply_url`.
4. Updated `save_job_with_status()` insert and `ON CONFLICT(external_id) DO UPDATE` clauses to include `apply_url`; `status` is not included in the update clause, so repeated ingestion changes `apply_url` without resetting application status. (Task 04.2 further refines the update expression to preserve existing `apply_url` when incoming is empty/missing.)
5. Added/updated tests:
   - `tests/test_job_normalization.py` (+1, now 7): apply_url assertions for all three ATS providers, empty for Youth4work/Remotive without payload apply URL, and no fabrication when payload omits apply_url.
   - `tests/test_database.py` (+1, then 8): apply_url insert persistence, repeated save/update changes apply_url while preserving `status='applied'`; legacy DB without `apply_url` migrates with empty backfill and preserves existing row/status.
   - `tests/test_ats_pipeline.py`: all-provider integration asserts inserted `apply_url` for Greenhouse/Lever/Ashby; repeated ingestion test asserts updated apply_url and preserved status; existing tests unchanged in count (11).
6. Full mocked suite at Task 04.1: 114 tests pass (`Ran 114 tests in 2.803s`, `OK`, exit 0); compile check exit 0.
7. Controlled live read-only diagnostic dry-run: 148 fetched/normalized; 0 accepted; rejection reasons `ambiguous_remote_location` 77 and `outside_target_locations` 69; 2 low-match rejected with score 0; samples and low-match details recorded in `docs/SESSION_HANDOFF.md`; real DB byte/mtime/hash unchanged.
8. Committed and pushed in `d0be00759a317791351dc03955b2e33800caa4df`; latest commit on `main` at that time, matching `origin/main`.

## Completed in Task 04 (committed and pushed in 753ec71)

1. Extended `database/db.py`: `companies` registry table, unique `(provider, board_id)` constraint/index, verified seed insertion with `INSERT OR IGNORE`, and functions `add_company`, `update_company`, `disable_company`, `list_companies(active_only, read_only)` and `update_company_fetch_status`. Existing jobs and statuses preserved.
2. Seeded only verified boards with stored evidence: Groww (`greenhouse`/`groww`, official `https://groww.in/careers`), Meesho (`lever`/`meesho`, official `https://www.meesho.io/jobs`), Supabase (`ashby`/`supabase`, official `https://supabase.com/careers`). No board IDs invented and no automatic company discovery.
3. Implemented `sources/greenhouse.py`, `sources/lever.py` (previously empty tracked files) and created `sources/ashby.py` using shared `sources/http_client.py`; public listings only, safe malformed handling, provider/company/board logging.
4. Extended `engine/job_normalization.py` for Greenhouse/Lever/Ashby with source-prefixed IDs (prefixes not doubled).
5. Extended `engine/pipeline.py` for active registry companies, per-company/provider/source failure isolation, one fetch per board per run, request spacing, company-board reporting, save-mode status updates and strictly read-only dry-run.
6. Added `tests/test_ats_sources.py` (14), `tests/test_ats_pipeline.py` (11), extended `tests/test_database.py` (+4) and `tests/test_job_normalization.py` (+2), isolated `tests/test_pipeline.py` helpers. Task 04 suite: 112 tests pass; compile exit 0.
7. Task 04 controlled live read-only ATS smoke (2026-12-26): 8/63/77 fetched = 148 normalized; 146 location-rejected (77 ambiguous review), 2 low-match rejected, 0 accepted; real DB unchanged (same SHA-256, 6 rows).
8. Task 04 committed and pushed in `753ec71b620816573793d0eb21363d86d9153855` ("task 4 completed"); latest commit on `main` at that time, matching `origin/main`.

## Completed in Task 03 (committed in 06800c34)

1. Added unified ingestion pipeline `engine/pipeline.py` and wired both Youth4work and Remotive into `app.py`; source fetch exceptions are recorded in `source_errors` and the other source still runs.
2. Added `engine/job_normalization.py` producing the common DB-compatible fields with source-prefixed external IDs (`youth4work_<id>`, `remotive_<id>`) and exact location text preservation.
3. Added `engine/location_eligibility.py`: Nagpur/Pune/Hyderabad on-site eligibility, explicit-India-only remote eligibility, rejection of missing locations, and rejection/flagging of ambiguous remote locations (including Worldwide) for review.
4. Updated `sources/remotive.py` to return raw unique job candidates without separate scoring or location filtering.
5. Added `engine/deduplication.py`: normalized URL duplicate matching and conservative company+title+location triple matching; never matches on title alone.
6. Improved `database/db.py`: added `save_job_with_status()` and read-only `fetch_existing_jobs()`, kept `save_job()` compatible.
7. Added `app.py --dry-run` and 31 new mocked tests (81 total at that time).
8. Executed one live dry-run on 2026-12-26: 25 normalized; location rejected 11 (7 ambiguous review); low-match rejected 14; duplicate 0; accepted 0; source errors none; database unchanged.
9. Task 03 committed and pushed in `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183`; later documentation sync committed as `0518cb3f2dae80f98f496ad111fd54f0f9577b78`.

## Completed in Task 02.1 (committed in 7c67026)
1. Retry-After policy corrected in `sources/http_client.py`: within/equal `max_backoff` respected; above `max_backoff` logs deferral and raises `requests.HTTPError`, no early retry; bounded exponential backoff for ordinary failures preserved.
2. Tests updated for below/equal/above limit (429/503/HTTP-date), bounded backoff, parser, and source continuation; suite 43 -> 50 passing.
3. Added `scripts/live_source_smoke_test.py` (read-only) and ran it: Youth4work Nagpur/Laravel/page 1 HTTP success, 0 jobs; Remotive PHP HTTP success, 12 jobs.

## Completed in Task 02 (committed in 20bd097)
1. Added `sources/http_client.py` retry/backoff/response validation and `logging_config.py` rotating console/file logging.
2. Updated Youth4work and Remotive sources to use the shared helper while preserving endpoints, payloads, rate limits, and source error isolation.
3. Added mocked HTTP/source/logging tests (43 total at that time).

## Completed in Task 01
1. Fixed matcher argument integration in `app.py` and `cleanup_jobs.py`; removed duplicate `CITIES`; enforced `MINIMUM_MATCH_SCORE = 70` consistently.
2. Reworked matcher scoring and exclusions; added alias normalization and 20 regression tests.
3. Created DB backup and recalculated scores; all 6 records preserved. `cleanup_jobs.py` has not been run since Task 01.

## Known Issues / Remaining Work

1. **Live relevance/coverage issue (ongoing):** Task 04.1 controlled ATS diagnostic dry-run fetched 148 jobs but accepted 0: 146 location-rejected (`ambiguous_remote_location` 77, all flagged review required; `outside_target_locations` 69) and 2 passed location but scored 0 (below threshold 70, `Not Relevant`). Task 03 accepted 0 of 25 fetched. Actual job relevance, location rule strictness and source coverage need Product Manager-guided investigation; Task 04.2 did not change threshold or location rules.
2. Live Task 04.1 dry-run did not exercise real insert/update/apply_url persistence/registry-status writes because accepted = 0. Those paths, including the Task 04.2 preserve-existing-apply_url UPSERT behaviour, are verified only by mocked/temp-SQLite tests. No live save run has been executed.
3. Real `database/jobs.db` still has the pre-migration schema (no `apply_url` column, no `companies` table). The next normal save-mode startup will run `initialize_database()`, which adds `apply_url` (existing rows backfilled empty) and creates/seeds `companies`. Dry-run remains read-only and works before migration via in-memory verified seeds.
4. Normal live `app.py` save run has not been executed against the real database; requires Product Manager approval. `cleanup_jobs.py` was not run.
5. Only 3 verified ATS boards exist in the registry. There is no company discovery/auto-discovery; each additional company must be manually verified (official careers page + real ATS board ID) before adding via registry functions.
6. ATS raw payloads often lack structured skills (connectors set `skills` empty unless tags/fields exist); matching for ATS relies on title + description + skills. ATS-specific fields such as department/team/workplace type/timestamps are extracted into raw candidates but only the 15 common fields (including `apply_url`) are persisted in `jobs`.
7. Lever pagination is capped at 20 pages × 50 = 1000 postings per board and stops on empty/short/duplicate pages. Greenhouse and Ashby connectors make one board request per run (no pagination).
8. Task 04.2 is committed and pushed in `3a5d096`; Task 04.1 is committed/pushed in `d0be007`; Task 04 is committed/pushed in `753ec71`. Task 04.3 documentation corrections are uncommitted pending Product Manager review; no commit or push was performed for Task 04.3.
9. Existing stored jobs remain 6 rows, all score 0 / Not Relevant / status discovered, unchanged.
10. Roadmap not yet implemented: Task 05 Indeed/Naukri/Hirect feasibility and connectors is ready for planning but not implemented; Task 06 dashboard; Task 07 resume/profile and application tracking; Task 08 assisted application automation with user approval. P1 experience filtering remains open.

## Current Priority

Priority 0: Product Manager review of Task 04.3 documentation corrections (no code/test/DB changes; no commit/push performed).

Priority 1: Task 05 - Indeed, Naukri and Hirect integration feasibility and supported connectors is ready for planning; not implemented.

Priority 2: Task 06 - Dashboard; Task 07 - Resume/profile and application tracking; Task 08 - Assisted application automation with user approval before final submission.

Priority 3: Remaining P1 experience filtering and live-source relevance/query/location policy follow-up as directed by the Product Manager.

## Important
Do not mark an issue as fixed until the updated code has been tested. Keep mocked tests separate from live verification results. Do not run normal save mode, `cleanup_jobs.py`, or any database reset/deletion without approval.
