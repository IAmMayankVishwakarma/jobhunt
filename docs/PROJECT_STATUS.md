# PROJECT STATUS

Last Updated: 2026-12-26

## Overall Status
Project Stage: Initial Development - Task 01 (Matching Engine Stabilization), Task 02 (API Reliability and Error Logging), Task 02.1 (Retry-After correction and controlled live smoke test) and Task 03 (Unified Job Ingestion Pipeline) completed and pushed. Latest commit: `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183` ("task completed", 2026-12-26T15:59:46+05:30) on `main`, matching `origin/main` (`git rev-list --left-right --count origin/main...HEAD` returned `0 0`). Task 03 is committed and pushed; the working tree was clean before this documentation-only synchronization. Only the five documentation files listed in `docs/SESSION_HANDOFF.md` are modified afterward; no code, database, tests, or live checks were changed or run by this synchronization. Current automated suite result (from Task 03, not re-run here): 81 mocked tests passing (`Ran 81 tests in 0.682s`, `OK`). One controlled live dry-run (`app.py --dry-run`) was executed on 2026-12-26: exit code 0, actual Youth4work and Remotive network calls, read-only SQLite access, no database writes. Known issue: Task 03 live dry-run fetched 25 jobs (Youth4work 14 + Remotive 11) but accepted 0; actual job relevance and source coverage need further investigation.

## Next Roadmap
- **Task 04:** Company careers pages and ATS integrations (Greenhouse, Lever, Ashby).
- **Task 05:** Indeed, Naukri and Hirect integration feasibility and supported connectors.
- **Task 06:** Dashboard.
- **Task 07:** Resume/profile and application tracking.
- **Task 08:** Assisted application automation with user approval before final submission.

Awaiting Product Manager review before starting any implementation task.

## Implemented Components

| Component | Status | Notes |
|---|---|---|
| SQLite database | Implemented | Existing schema unchanged (no migration needed); 6 existing jobs and statuses preserved; `fetch_existing_jobs()` read-only identity query for dedup; `save_job_with_status()` distinguishes inserted/updated while `save_job()` bool API remains compatible; 3 database tests pass; live dry-run left SHA-256 unchanged |
| HTTP reliability layer | Implemented | `sources/http_client.py`: bounded exponential backoff; Retry-After at/below `max_backoff` respected; above `max_backoff` logs deferral and raises `HTTPError` without early retry; retries 429/500/502/503/504 and connection/timeout errors; 20 tests pass |
| Centralized logging | Implemented | `logging_config.py`: console + rotating file handler `logs/jobhunt.log`; 1 test passes |
| Youth4work API | Implemented | Uses shared HTTP helper; preserves endpoint, payloads, cities, queries, pagination, exact-city validation, normalization and 60 req/min spacing; 5 mocked reliability tests pass; live dry-run fetched 14 unique jobs (search/detail errors 0), all later rejected as low-match score 0 |
| Remotive API | Implemented | Uses shared HTTP helper with preserved endpoint, query params, headers, timeout, retry/error isolation; returns raw unique candidates only (source-level separate scoring and location filtering removed); 4 mocked reliability tests pass; live dry-run fetched 11 unique jobs, all 11 location-rejected (7 ambiguous/review including 6 Worldwide, 4 non-India) |
| Unified ingestion pipeline | Implemented | `engine/pipeline.py`: fetches both sources independently, normalizes, validates location, applies common matcher, checks duplicates, saves qualified jobs, reports counts; one source exception does not stop the other; 7 pipeline tests pass; live dry-run exit 0 (25 normalized, 0 accepted) |
| Common job normalization | Implemented | `engine/job_normalization.py`: maps both sources to the 14 common fields; source-prefixed external IDs; maps Remotive company_name, candidate_required_location, tags, job_type, salary, url; preserves exact source location text; 4 tests pass |
| Location eligibility | Implemented | `engine/location_eligibility.py`: target cities Nagpur/Pune/Hyderabad for on-site/hybrid; remote requires explicit India eligibility; missing location rejected; Worldwide/broad remote rejected and flagged for manual review; 8 tests pass |
| Duplicate handling | Implemented | `engine/deduplication.py`: normalized application URL key (safe canonicalization) or conservative non-empty company+title+location triple; same source-prefixed external ID updates existing row; title-only never marks duplicate; 6 tests pass; no schema migration |
| Job matcher | Implemented | `engine/job_matcher.py` unchanged: title + skills scoring, aliases, role exclusions; `MINIMUM_MATCH_SCORE = 70` unchanged; Remotive title/description/tags passed to this single matcher; 20 tests pass |
| Job storage | Implemented | `database/db.py`: insert/update distinction via `save_job_with_status`; preserves `status` and `created_at` on update; existing rows compatible; 3 tests pass |
| Company careers pages | Planned | Task 04; not implemented |
| Greenhouse API | Planned | Task 04 ATS integration; requires company board identifiers |
| Lever API | Planned | Task 04 ATS integration; requires company board identifiers |
| Ashby API | Planned | Task 04 ATS integration; requires company board identifiers |
| Indeed / Naukri / Hirect connectors | Planned | Task 05 integration feasibility and supported connectors |
| Dashboard | Planned | Task 06; not implemented/verified yet |
| Resume/profile and application tracking | Planned | Task 07 |
| Assisted application automation | Planned | Task 08; user approval required before final submission |

## Completed in Task 03 (committed and pushed in 06800c34)
1. Added unified ingestion pipeline `engine/pipeline.py` and wired both Youth4work and Remotive into `app.py`; source fetch exceptions are recorded in `source_errors` and the other source still runs.
2. Added `engine/job_normalization.py` producing the common DB-compatible fields with source-prefixed external IDs (`youth4work_<id>`, `remotive_<id>`) and exact location text preservation.
3. Added `engine/location_eligibility.py`: Nagpur/Pune/Hyderabad on-site eligibility, explicit-India-only remote eligibility, rejection of missing locations, and rejection/flagging of ambiguous remote locations (including Worldwide) for review.
4. Updated `sources/remotive.py` to return raw unique job candidates via the existing endpoint/params/headers/retry/error path without its old separate scoring or location filter; the pipeline's common matcher and location validator now govern all jobs.
5. Added `engine/deduplication.py`: normalized URL duplicate matching (lowercase scheme/host, drop `www.`, default ports, fragments, tracking params, trailing slash) and conservative company+title+location triple matching; never matches on title alone.
6. Improved `database/db.py`: added `save_job_with_status()` returning `inserted`/`updated`/`skipped`, added read-only `fetch_existing_jobs()`, and kept `save_job()` boolean behavior for existing callers. No schema migration was needed.
7. Added `app.py --dry-run`: fetches, normalizes, validates, matches, checks duplicates and reports accepted/rejected/duplicate counts and would-insert/would-update without initializing or writing SQLite.
8. Added 31 new mocked tests (location 8, normalization 4, dedup 6, database 3, pipeline 7, app 3); full suite 81 tests passed.
9. Executed one live read-only dry-run on 2026-12-26: fetched Youth4work 14 + Remotive 11 = 25 normalized; location rejected 11 (7 ambiguous review); low-match rejected 14; duplicate 0; accepted 0; saved 0; updated 0; source errors none; database hash/rows unchanged.
10. Updated documentation with actual commands/outputs. Task 03 was committed and pushed in `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183` ("task completed"); a subsequent documentation-only synchronization updated Git state, current objective and the Task 04-08 roadmap without changing code, database, tests, or live results.

## Completed in Task 02.1 (committed in 7c67026)
1. Retry-After policy corrected in `sources/http_client.py`: within/equal `max_backoff` respected; above `max_backoff` logs deferral and raises `requests.HTTPError` with response attached, no early retry; bounded exponential backoff for ordinary failures preserved.
2. Tests updated for below/equal/above limit (429/503/HTTP-date), bounded backoff, parser, and source continuation (Youth4work/Remotive); suite 43 -> 50 passing.
3. Added `scripts/live_source_smoke_test.py` (read-only; no app/SQLite/cleanup) and ran it: Youth4work Nagpur/Laravel/page 1 HTTP success, 0 jobs; Remotive PHP HTTP success, 12 jobs (6 Worldwide, 0 India mentions); DB unchanged.
4. Corrected stale handoff Git information and documented live observations.

## Completed in Task 02 (committed in 20bd097)
1. Added `sources/http_client.py` retry/backoff/response validation and `logging_config.py` rotating console/file logging.
2. Updated Youth4work and Remotive sources to use the shared helper while preserving endpoints, payloads, rate limits, and source error isolation (Retry-After policy later corrected in Task 02.1).
3. Added mocked HTTP/source/logging tests (43 total at that time); no live API calls or DB changes.

## Completed in Task 01
1. Fixed matcher argument integration in `app.py` and `cleanup_jobs.py`; removed duplicate `CITIES`; enforced `MINIMUM_MATCH_SCORE = 70` consistently.
2. Reworked matcher scoring and exclusions; added alias normalization and 20 regression tests.
3. Created DB backup and recalculated scores: id=6 Full Stack Manager changed from 70/Good Match to 0/Not Relevant; all 6 records preserved. `cleanup_jobs.py` has not been run since Task 01.

## Known Issues / Remaining Work
1. **Known issue - Task 03 live dry-run accepted 0 of 25 fetched jobs:** Youth4work fetched 14 jobs (all scored 0 under the strict common matcher and were rejected as low-match) and Remotive fetched 11 jobs (all location-rejected: 7 ambiguous/review including 6 `Worldwide`, plus 4 non-India). Actual job relevance and source coverage need further investigation. Live insert/update/duplicate paths were therefore not exercised live; they are verified with mocked/temp SQLite tests only.
2. Normal live `app.py` save run has not been executed against the real database; requires Product Manager approval. Dry-run is safe/read-only. `cleanup_jobs.py` was not run.
3. Remotive live results in this dry-run contained no India-eligible listing; actual India-eligible Remotive supply and query quality remain unverified in production.
4. P1 remaining: improve experience filtering. Duplicate prevention, location normalization and Worldwide handling are implemented in Task 03.
5. Roadmap not yet implemented: Task 04 careers pages/ATS (Greenhouse, Lever, Ashby); Task 05 Indeed/Naukri/Hirect feasibility and connectors; Task 06 dashboard; Task 07 resume/profile and application tracking; Task 08 assisted application automation with user approval before final submission.
6. Matcher evidence uses title + structured skills/tags, not full description; this avoids false positives but may miss jobs with empty/weak title/skills even if description mentions target tech. Threshold and scoring rules were intentionally not changed in Task 03 and are part of the relevance investigation above.
7. Existing stored jobs: 6 rows, all score 0 / Not Relevant / status discovered; preserved unchanged.
8. Deduplication uses normalized URL or exact normalized company+title+location triple; conservative by design. Distinct jobs sharing all three text fields could be treated as duplicates; no title-only suppression.
9. Git: Task 03 is committed and pushed as `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183` on `main`, matching `origin/main`. This documentation-only synchronization leaves only the five documentation files modified and uncommitted; no commit or push was performed.

## Current Priority

Priority 0: Product Manager review/approval and investigation of the known issue (Task 03 live dry-run fetched 25 jobs, accepted 0; job relevance and source coverage need further investigation).

Priority 1: Task 04 - Company careers pages and ATS integrations (Greenhouse, Lever, Ashby).

Priority 2: Task 05 - Indeed, Naukri and Hirect integration feasibility and supported connectors.

Priority 3: Task 06 - Dashboard; Task 07 - Resume/profile and application tracking; Task 08 - Assisted application automation with user approval before final submission.

Priority 4: Remaining P1 experience filtering and live-source coverage/query quality follow-up as directed by the Product Manager.

## Important
Do not mark an issue as fixed until the updated code has been tested. Keep mocked tests separate from live verification results.
