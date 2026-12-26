# PROJECT STATUS

Last Updated: 2026-12-26 (Task 04)

## Overall Status

Project Stage: Initial Development. Task 01 (Matching Engine Stabilization), Task 02 (API Reliability and Error Logging), Task 02.1 (Retry-After correction and controlled live smoke test) and Task 03 (Unified Job Ingestion Pipeline) are committed and pushed at latest commit `0518cb3f2dae80f98f496ad111fd54f0f9577b78` ("task completed after 2.1", 2026-12-26T19:23:12+05:30) on `main`, matching `origin/main` (`git rev-list --left-right --count origin/main...HEAD` returned `0 0`).

**Task 04: Company Career Pages + ATS Integrations (Greenhouse, Lever, Ashby) is implemented and verified locally but NOT committed or pushed.** It is awaiting Product Manager review. Current working tree has the Task 04 code/test changes and the six updated documentation files as uncommitted modifications/new files (see `docs/SESSION_HANDOFF.md` for the exact list).

Current automated suite result (Task 04): **112 mocked tests pass** (`Ran 112 tests in 4.805s`, `OK`, exit code 0), 31 more than Task 03's 81. Compile check (`py_compile`, 28 relevant files) exit code 0.

Controlled Task 04 live read-only ATS smoke test (2026-12-26, one verified board per provider, actual network calls, real DB read-only): Groww/Greenhouse 8 jobs, Meesho/Lever 63 jobs, Supabase/Ashby 77 jobs; 148 normalized, 146 location-rejected (77 ambiguous remote for review), 2 low-match rejected, 0 accepted; no source errors. Real `database/jobs.db` unchanged (same size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`, same 6 rows). Because accepted = 0, live insert/update/registry-write paths were not exercised; they are covered by mocked/temp-SQLite tests.

Known issue carried forward: live dry-runs (Task 03 and Task 04) have fetched jobs but accepted 0 under the current location eligibility and strict matcher/threshold 70; actual job relevance and source coverage still need Product Manager-guided investigation. Rules were not changed in Task 04.

## Next Roadmap
- **Task 05:** Indeed, Naukri and Hirect integration feasibility and supported connectors.
- **Task 06:** Dashboard.
- **Task 07:** Resume/profile and application tracking.
- **Task 08:** Assisted application automation with user approval before final submission.

Task 04 awaits Product Manager review before any commit/push or start of Task 05.

## Implemented Components

| Component | Status | Notes |
|---|---|---|
| SQLite database | Implemented (extended Task 04) | New migration-safe `companies` registry table/unique index; seeds inserted with `INSERT OR IGNORE`; add/update/disable/list/update-fetch-status functions; read-only listing fallback to verified seeds for dry-run; existing `jobs` schema/rows/statuses preserved; `save_job_with_status()`/`save_job()` unchanged; 7 database tests pass |
| HTTP reliability layer | Implemented | `sources/http_client.py`: bounded exponential backoff; Retry-After policy unchanged; retries 429/500/502/503/504 and connection/timeout errors; shared by all ATS connectors; 20 tests pass |
| Centralized logging | Implemented | `logging_config.py`: console + rotating file handler `logs/jobhunt.log`; 1 test passes |
| Youth4work API | Implemented | Existing connector unchanged in Task 04; uses shared HTTP helper; 5 mocked reliability tests pass (inside 9 source tests) |
| Remotive API | Implemented | Existing connector unchanged in Task 04; returns raw unique candidates; 4 mocked reliability tests pass |
| Company registry | Implemented (Task 04) | Seeded only with 3 verified companies (Groww/greenhouse, Meesho/lever, Supabase/ashby) with careers URL, verification URL, evidence and verified date; no discovery/arbitrary scraping; migration-safe and silent re-init preserves disabled/existing state |
| Greenhouse connector | Implemented (Task 04) | `sources/greenhouse.py`: public Job Board API `https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true`; public published jobs only; malformed entries skipped; fields/URLs/timestamps/remote extraction |
| Lever connector | Implemented (Task 04) | `sources/lever.py`: public postings API `https://api.lever.co/v0/postings/{board}` with `mode=json`, `limit`/`skip` pagination (50/page, max 20 pages, 1s spacing); public postings only; salary/categories/location/URLs extraction |
| Ashby connector | Implemented (Task 04) | `sources/ashby.py`: public Job Posting API `https://api.ashbyhq.com/posting-api/job-board/{board}?includeCompensation=true`; public listed jobs only; secondary locations, compensation, department/team, timestamps, URLs extraction |
| Unified ingestion pipeline | Implemented (extended Task 04) | `engine/pipeline.py`: existing sources + active ATS registry companies; per-source/per-company failure isolation; one board fetch per run; save-mode fetch-status updates; read-only dry-run with planned insert/update reporting; 11 ATS pipeline tests + existing 7 pipeline tests pass |
| Common job normalization | Implemented (extended Task 04) | `engine/job_normalization.py`: same 14-field order for all 5 sources; source-prefixed IDs `greenhouse_<id>`, `lever_<board>_<id>`, `ashby_<board>_<id>`; existing Youth4work/Remotive behavior preserved; 6 normalization tests pass |
| Location eligibility | Implemented | `engine/location_eligibility.py` unchanged: Nagpur/Pune/Hyderabad on-site; explicit India remote; missing/Worldwide/ambiguous rejected (ambiguous flagged review); 8 tests pass |
| Duplicate handling | Implemented | `engine/deduplication.py` unchanged; normalized URL or conservative company+title+location triple; same external ID updates; cross-source duplicate and repeated-run update tests pass |
| Job matcher | Implemented | `engine/job_matcher.py` unchanged: threshold `70` unchanged; all ATS jobs scored only through `calculate_match_score(title, description, skills)`; 20 tests pass |
| Job storage | Implemented | `database/db.py`: unchanged job insert/update behavior; repeated ATS run updates instead of inserting and preserves `status`; 7 database tests pass |
| Company careers pages | Implemented for 3 verified boards | Registry + ATS connectors; no careers-page scraping; not a generic discovery engine |
| Indeed / Naukri / Hirect connectors | Planned | Task 05 integration feasibility and supported connectors |
| Dashboard | Planned | Task 06; not implemented/verified |
| Resume/profile and application tracking | Planned | Task 07 |
| Assisted application automation | Planned | Task 08; user approval required before final submission |

## Completed in Task 04 (uncommitted, awaiting Product Manager review)

1. Extended `database/db.py`: added migration-safe `companies` table, unique `(provider, board_id)` constraint/index, verified seed insertion with `INSERT OR IGNORE`, and registry functions `add_company`, `update_company`, `disable_company`, `list_companies(active_only, read_only)` and `update_company_fetch_status`. Existing jobs, `save_job_with_status`/`save_job` and `fetch_existing_jobs` behavior preserved.
2. Seeded only verified boards with stored evidence: Groww (`greenhouse`/`groww`, official `https://groww.in/careers`), Meesho (`lever`/`meesho`, official `https://www.meesho.io/jobs`), Supabase (`ashby`/`supabase`, official `https://supabase.com/careers`). No board IDs invented and no companies discovered automatically.
3. Implemented `sources/greenhouse.py` using the official public Job Board API, public-job filtering, malformed-entry handling, description unescaping and field/URL/timestamp extraction.
4. Implemented `sources/lever.py` using the verified public postings endpoint with `mode=json`, `limit`/`skip` pagination, page spacing, public-posting filtering, duplicate/malformed safety and salary/categories/workplace extraction.
5. Created `sources/ashby.py` using the public Job Posting API with `includeCompensation=true`, listed/public filtering, secondary locations, compensation, department/team, timestamps and URLs.
6. Extended `engine/job_normalization.py` for `Greenhouse`, `Lever` and `Ashby` with source-prefixed external IDs (`greenhouse_<job_id>`, `lever_<board_id>_<job_id>`, `ashby_<board_id>_<job_id>`) and salary/remote mapping while keeping the 14-field common shape and existing Youth4work/Remotive behavior.
7. Extended `engine/pipeline.py`: loads active registry companies, isolates per-company and per-source failures, logs with company/provider/board context, de-duplicates boards per run, spaces company board requests, updates company fetch status only in save mode, adds company-board reporting, and keeps dry-run strictly read-only. Existing summary keys/behavior preserved when no ATS companies exist.
8. Added mocked tests: `tests/test_ats_sources.py` (14), `tests/test_ats_pipeline.py` (11), extended `tests/test_database.py` (+4, now 7) and `tests/test_job_normalization.py` (+2, now 6), and isolated existing `tests/test_pipeline.py` from seeded ATS boards/mutations. Full suite 112 tests pass; compile exit 0.
9. Ran one controlled live read-only smoke test on 2026-12-26 using actual ATS requests for one verified board per provider with Youth4work/Remotive stubbed and write functions guarded. Actual results: 8/63/77 fetched = 148 normalized; 146 location-rejected (77 ambiguous review), 2 low-match rejected, 0 accepted, 0 would insert/update; no source errors; real DB byte-for-byte unchanged and still has no `companies` table.
10. Updated `docs/PROJECT_STATUS.md`, `docs/TASKS.md`, `docs/ARCHITECTURE.md`, `docs/TESTING.md`, `docs/CHANGELOG.md`, `docs/SESSION_HANDOFF.md`. No commit and no push were performed.

## Completed in Task 03 (committed in 06800c34)

1. Added unified ingestion pipeline `engine/pipeline.py` and wired both Youth4work and Remotive into `app.py`; source fetch exceptions are recorded in `source_errors` and the other source still runs.
2. Added `engine/job_normalization.py` producing the common DB-compatible fields with source-prefixed external IDs (`youth4work_<id>`, `remotive_<id>`) and exact location text preservation.
3. Added `engine/location_eligibility.py`: Nagpur/Pune/Hyderabad on-site eligibility, explicit-India-only remote eligibility, rejection of missing locations, and rejection/flagging of ambiguous remote locations (including Worldwide) for review.
4. Updated `sources/remotive.py` to return raw unique job candidates via the existing endpoint/params/headers/retry/error path without its old separate scoring or location filter.
5. Added `engine/deduplication.py`: normalized URL duplicate matching and conservative company+title+location triple matching; never matches on title alone.
6. Improved `database/db.py`: added `save_job_with_status()` and read-only `fetch_existing_jobs()`, kept `save_job()` compatible. No schema migration was needed at that time.
7. Added `app.py --dry-run` and 31 new mocked tests (81 total at that time).
8. Executed one live dry-run on 2026-12-26: fetched Youth4work 14 + Remotive 11 = 25 normalized; location rejected 11 (7 ambiguous review); low-match rejected 14; duplicate 0; accepted 0; source errors none; database unchanged.
9. Task 03 committed and pushed in `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183`; a subsequent documentation-only synchronization recorded the Task 04-08 roadmap. Latest repository commit before Task 04 edits is `0518cb3f2dae80f98f496ad111fd54f0f9577b78`.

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

1. **Live relevance/coverage issue (ongoing):** Task 04 live smoke fetched 148 ATS jobs across three verified boards but accepted 0: 146 were location-rejected (77 ambiguous remote flagged for review) and 2 passed location but were low-match below score 70. Task 03 similarly accepted 0 of 25 fetched jobs. Actual job relevance, location rule strictness and source coverage need Product Manager-guided investigation; Task 04 did not change threshold or location rules.
2. Live Task 04 smoke did not exercise real insert/update/company-status writes because accepted = 0. Those paths are verified only by mocked/temp-SQLite tests.
3. Real `database/jobs.db` still has the pre-Task-04 schema (no `companies` table). The registry migration will run on the next normal save-mode startup (currently `initialize_database()`). Dry-run works before migration by falling back to in-memory verified seeds.
4. Normal live `app.py` save run has not been executed against the real database; requires Product Manager approval. `cleanup_jobs.py` was not run.
5. Only 3 verified ATS boards exist in the registry. There is no company discovery/auto-discovery; each additional company must be manually verified (official careers page + real ATS board ID) before adding via registry functions.
6. ATS raw payloads often lack structured skills (connectors set `skills` empty unless tags/fields exist); matching for ATS relies on title + description + skills. ATS-specific fields such as department/team/workplace type/timestamps are extracted into raw candidates but only the 14 common fields are persisted in `jobs`.
7. Lever pagination is capped at 20 pages × 50 = 1000 postings per board and stops on empty/short/duplicate pages. Greenhouse and Ashby connectors make one board request per run (no pagination).
8. All Task 04 edits and documentation are uncommitted; no commit/push performed. `.gitattributes`/line-ending warnings (LF -> CRLF) appeared in Git diff output; no line-ending normalization was performed.
9. Existing stored jobs remain 6 rows, all score 0 / Not Relevant / status discovered, unchanged.
10. Roadmap not yet implemented: Task 05 Indeed/Naukri/Hirect feasibility and connectors; Task 06 dashboard; Task 07 resume/profile and application tracking; Task 08 assisted application automation with user approval. P1 experience filtering remains open.

## Current Priority

Priority 0: Product Manager review of Task 04 (including the live-relevance/location-rule findings) and approval for commit/push.

Priority 1: Task 05 - Indeed, Naukri and Hirect integration feasibility and supported connectors.

Priority 2: Task 06 - Dashboard; Task 07 - Resume/profile and application tracking; Task 08 - Assisted application automation with user approval before final submission.

Priority 3: Remaining P1 experience filtering and live-source relevance/query quality follow-up as directed by the Product Manager.

## Important
Do not mark an issue as fixed until the updated code has been tested. Keep mocked tests separate from live verification results. Do not run normal save mode, `cleanup_jobs.py`, or any database reset/deletion without approval.
