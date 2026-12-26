# CHANGELOG

## 2026-12-26 - Task 04.3: Correct Documentation After Task 04.2 Commit - documentation-only sync (uncommitted; pending Product Manager review)

Repository state at start of Task 04.3:
- Branch: `main`
- Latest commit (HEAD): `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` ("fix: preserve existing apply_url on ingestion and sync docs for task 04.2", authored 2026-12-26T20:19:02+05:30)
- Task 04.2 is committed and pushed in `3a5d096` and was approved by the Product Manager; Task 04.1 was committed and pushed in `d0be007`; Task 04 was committed and pushed in `753ec71`; HEAD matches `origin/main` (`git rev-list --left-right --count origin/main...HEAD` -> `0 0`).
- Working tree was clean at the beginning of Task 04.3.

Changed (documentation only):
- `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/TESTING.md`, `docs/ARCHITECTURE.md`: marked Task 04.2 as committed and pushed in `3a5d096`; updated latest-commit references to `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a`; removed statements claiming Task 04.2 is uncommitted or awaiting Product Manager review; marked Task 05 (Indeed/Naukri/Hirect feasibility and supported connectors) as ready for planning and not implemented; preserved historical records, technical details, existing test results and known limitations.
- `docs/ARCHITECTURE.md` additionally documents the Task 04.2 UPSERT `apply_url` preservation semantics (`COALESCE(NULLIF(excluded.apply_url, ''), jobs.apply_url, '')`) and the unchanged real database state.

Unchanged / not executed in Task 04.3:
- No application code, test files, database files, matching or location rules changed.
- No live network calls, ingestion, cleanup, tests or database access/migration performed in Task 04.3.
- Latest executed test/compile results remain Task 04.2's `Ran 115 tests in 4.110s` - `OK` (exit 0) and compile exit 0; no new test results are claimed for Task 04.3.
- No commit or push performed; documentation edits remain uncommitted pending Product Manager review.

Verification: documentation consistency review across all six files; `git diff --check`; `git status --short --branch --untracked-files=all`; `git diff` (documentation-only changes).

## 2026-12-26 - Task 04.2: Preserve Existing Apply URLs + Final Documentation Sync - committed and pushed in 3a5d096

Repository state at start of Task 04.2:
- Branch: `main`
- Latest commit (HEAD at that time): `d0be00759a317791351dc03955b2e33800caa4df` ("feat: Implement apply_url persistence and related tests for ATS integrations", authored 2026-12-26T19:59:16+05:30)
- Task 04.1 was committed and pushed in `d0be007`; Task 04 was committed and pushed in `753ec71`; HEAD matched `origin/main` (`git rev-list --left-right --count origin/main...HEAD` -> `0 0`).
- Working tree was clean at the beginning of Task 04.2.
- Task 04.2 was reviewed and approved by the Product Manager and committed and pushed in `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` ("fix: preserve existing apply_url on ingestion and sync docs for task 04.2", 2026-12-26T20:19:02+05:30), which is the current HEAD.

Changed:
- `database/db.py` (`save_job_with_status()`): UPSERT `apply_url` expression changed to `COALESCE(NULLIF(excluded.apply_url, ''), jobs.apply_url, '')`. Verified semantics: a non-empty incoming `apply_url` updates the stored value; an empty or missing incoming `apply_url` (missing/`None` becomes `""` in the insert parameter) preserves the existing stored value; a new job without `apply_url` still stores `""`; `status` remains excluded from the update clause and no other fields, schema, connectors, normalization, matcher logic, threshold 70 or location rules changed.
- `tests/test_database.py`: +1 regression test (now 9), `test_repeated_saves_preserve_apply_url_when_incoming_is_empty_or_missing`: insert `apply_url` v1 -> save v2 stores v2 -> save with empty `apply_url` still stores v2 -> save without `apply_url` key still stores v2 -> `status='applied'` remains unchanged -> new job without `apply_url` stores `""`.
- `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/TESTING.md`: at implementation time updated with then-current repository state (latest commit `d0be007`; Task 04.1 committed/pushed; Task 04.2 uncommitted/pending review). Task 04.3 later corrected those status references to the committed/pushed state in `3a5d096`.

Tests and verification (actual Task 04.2 results):
- Full mocked suite: `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v` -> `Ran 115 tests in 4.110s` - `OK` (exit code 0). New regression test result: `ok`. Breakdown: 20 matcher + 20 HTTP client + 9 sources + 1 logging + 8 location + 7 normalization + 6 deduplication + 9 database + 7 pipeline + 14 ATS sources + 11 ATS pipeline + 3 app = 115.
- Compile: `py_compile` on 28 relevant files -> exit code 0.
- Real `database/jobs.db` read-only check: size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`; tables `jobs` + `sqlite_sequence`; 6 rows (all score 0 / `Not Relevant` / `discovered`); no `apply_url` column and no `companies` table yet. Unchanged by Task 04.2 work.
- During Task 04.2 implementation/verification itself: no live network calls, normal save run, `cleanup_jobs.py`, real database migration or commit/push were performed. The reviewed and approved Task 04.2 changes were later committed and pushed in `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a`.

Review/Commit:
- Product Manager reviewed and approved Task 04.2; committed and pushed in `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a`.

## 2026-12-26 - Task 04.1: Apply URL Persistence + Documentation Correction - committed and pushed in d0be007

Repository state at start of Task 04.1:
- Branch: `main`
- Latest commit at that time (HEAD): `753ec71b620816573793d0eb21363d86d9153855` ("task 4 completed", 2026-12-26T19:45:12+05:30)
- Task 04 was committed and pushed in `753ec71`; HEAD matched `origin/main` (`git rev-list --left-right --count origin/main...HEAD` -> `0 0`).
- Working tree was clean at the beginning of Task 04.1.
- Task 04.1 was later committed and pushed in `d0be00759a317791351dc03955b2e33800caa4df` ("feat: Implement apply_url persistence and related tests for ATS integrations", 2026-12-26T19:59:16+05:30). Task 04.2 was later committed and pushed in `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` (current HEAD); Task 05 is ready for planning, not implemented.

Changed:
- `engine/job_normalization.py`: added `apply_url` to `COMMON_JOB_FIELDS` (now 15 fields in fixed order, after `job_url`); preserves source-provided `apply_url`/`applyUrl` for Greenhouse, Lever and Ashby; no fallback to `job_url` and no fabricated URLs; Youth4work/Remotive (and other payloads without apply URL) normalize to `apply_url=""`.
- `database/db.py`: fresh `jobs` table includes `apply_url TEXT DEFAULT ''`; migration-safe `initialize_database()` checks `PRAGMA table_info(jobs)` and runs `ALTER TABLE jobs ADD COLUMN apply_url TEXT DEFAULT ''` only when missing, preserving existing rows, fields and statuses (existing rows receive `""`); `save_job_with_status()` insert/update SQL now includes `apply_url`, while `status` remains excluded from the update clause so repeated ingestion updates apply_url without resetting application status.
- `tests/test_job_normalization.py`: +1 test (now 7) covering ATS apply_url preservation for all three providers, empty values for Youth4work/Remotive without payload apply URL, and no fabrication when apply_url is absent.
- `tests/test_database.py`: +1 test (now 8) covering apply_url insert persistence, repeated-save apply_url update with `status='applied'` preserved, and migration of an existing DB without `apply_url` (empty backfill, existing row/status preserved).
- `tests/test_ats_pipeline.py`: all-provider integration now asserts inserted `apply_url` for Greenhouse/Lever/Ashby; repeated-ingestion test asserts apply_url updates v1 -> v2 while status `applied` remains; test count unchanged at 11.
- `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`: updated actual repository state and Task 04.1 status; also synchronized `docs/ARCHITECTURE.md` and `docs/TESTING.md` for apply_url/15 fields/114 tests.

Tests and verification (actual Task 04.1 results):
- Full mocked suite: `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v` -> `Ran 114 tests in 2.803s` - `OK` (exit code 0). Breakdown: 20 matcher + 20 HTTP client + 9 sources + 1 logging + 8 location + 7 normalization + 6 dedup + 8 database + 7 pipeline + 14 ATS sources + 11 ATS pipeline + 3 app = 114.
- Compile: `py_compile` on 28 relevant files -> exit code 0.
- Controlled read-only diagnostic dry-run (actual ATS APIs, one verified board per provider, Youth4work/Remotive stubbed, write functions guarded; no SQLite writes): 8/63/77 = 148 fetched/normalized; 146 location-rejected (`ambiguous_remote_location` 77, all review required; `outside_target_locations` 69); 2 location-eligible low-match rejected (Meesho/Lever, both score 0, `Not Relevant`); duplicate 0; accepted 0; would insert/update 0/0; source errors none; all 3 company fetches `ok`.
- Rejected-job samples and two low-match job details (including original locations, remote flags and scores) recorded in `docs/SESSION_HANDOFF.md`.
- Real `database/jobs.db` unchanged before/after diagnostic: size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`, tables `jobs` + `sqlite_sequence`, 6 rows. Real DB still has pre-migration schema (no `apply_url`, no `companies`).

Known Remaining Issues:
- Live dry-run still accepts 0 jobs: 77 ambiguous remote locations flagged review, 69 outside target cities, 2 low-match at score 0 below unchanged threshold 70. Needs Product Manager-guided investigation; location rules/threshold unchanged.
- Live insert/update/apply_url persistence/registry-write paths not exercised (accepted 0); covered by mocked/temp-SQLite tests only.
- Real DB remains unmigrated until next normal save-mode startup; no normal live save run and no `cleanup_jobs.py` execution.
- No commit or push was performed during the Task 04.1 work itself; the changes were later committed and pushed in `d0be007`.

## 2026-12-26 - Task 04: Company Career Pages + ATS Integrations (Greenhouse, Lever, Ashby) - committed and pushed in 753ec71

Added:
- `database/db.py` company registry: migration-safe `companies` table with `name, careers_url, provider, board_id, active, last_checked_at, last_success_at, last_error, verification_url, verification_evidence, verified_at, created_at, updated_at`, unique `(provider, board_id)` plus index `idx_companies_provider_board_id`; functions `add_company`, `update_company`, `disable_company`, `list_companies(active_only, read_only)`, `update_company_fetch_status`. Re-initialization uses `INSERT OR IGNORE` for seeds and never overwrites existing rows or deletes jobs/companies.
- Verified seed rows (only verified boards; evidence stored): Groww (`greenhouse`/`groww`, official `https://groww.in/careers`, API returned 8 jobs), Meesho (`lever`/`meesho`, official `https://www.meesho.io/jobs`, API returned 63 postings), Supabase (`ashby`/`supabase`, official `https://supabase.com/careers`, API returned 77 jobs) - all verified 2026-12-26.
- Read-only registry fallback: when the DB/table is absent, `list_companies(active_only=True, read_only=True)` returns the verified seeds in memory so `--dry-run` works before migration without creating SQLite objects or writing.
- `sources/greenhouse.py` connector (file previously empty/tracked): public Job Board API `https://boards-api.greenhouse.io/v1/boards/{board_id}/jobs?content=true` via shared `request_json`; published public jobs only; malformed entries skipped; extracts ID, title, company, location, unescaped description, departments, employment type, official/apply URLs, timestamps, remote inference.
- `sources/lever.py` connector (file previously empty/tracked): verified public postings API `https://api.lever.co/v0/postings/{board_id}` with `mode=json`, `limit`/`skip` pagination (50/page, max 20 pages, 1.0s spacing), public postings only, malformed/duplicate page handling, title/categories/location(allLocations)/workplace type/hosted & apply URLs/salary range/min-max/timestamp extraction.
- `sources/ashby.py` connector: public Job Posting API `https://api.ashbyhq.com/posting-api/job-board/{board_id}?includeCompensation=true` (not authenticated `jobPosting.list`) via shared `request_json`; listed public jobs only (`isListed` false filtered); primary + `secondaryLocations` combined, compensation summary/salary min-max, department/team, employment type, workplace/remote, URLs and timestamps extracted; malformed entries skipped.
- Tests: `tests/test_ats_sources.py` (14 mocked connector tests: Greenhouse 5, Lever 4, Ashby 5) and `tests/test_ats_pipeline.py` (11 mocked/temp-SQLite tests covering all-provider integration, company/provider failure isolation, registry failure isolation, duplicate board fetch prevention, common matcher/threshold 70, location eligibility, cross-source URL duplicate, repeated-run updates, dry-run read-only, dry-run before registry migration).

Changed:
- `engine/job_normalization.py`: supports `Greenhouse`, `Lever`, `Ashby` alongside `Youth4work`/`Remotive`; same fixed 14-field common shape; source-prefixed IDs `greenhouse_<job_id>`, `lever_<board_id>_<job_id>`, `ashby_<board_id>_<job_id>` with no prefix doubling; ATS salary/remote mapping; existing Youth4work/Remotive behavior preserved.
- `engine/pipeline.py`: after existing sources, loads active registry companies and fetches each verified board once per run (case-insensitive `(provider, board_id)` dedupe, `skipped_duplicate_boards`), spaces company boards by `REQUEST_DELAY = 1.0s`, isolates per-company/provider/source exceptions with `source_errors` context (`Provider:Company (board)`), logs company/provider/board, tracks `company_fetches`; updates registry fetch status only in save mode; dry-run skips `initialize_database`, `save_job_with_status`, and `update_company_fetch_status`, uses read-only DB access and reports `would_insert`/`would_update`; `format_ingestion_summary` reports company boards and source errors; `fetched_by_source` keeps original keys and only adds ATS providers when attempted.
- `tests/test_database.py`: +4 tests (now 7) for verified seed preservation, add/update/disable/list validation, fetch-status timestamps/error preservation, and read-only fallback/no-mutation.
- `tests/test_job_normalization.py`: +2 tests (now 6) for ATS common-field normalization and non-doubling prefixed IDs.
- `tests/test_pipeline.py`: existing 7 tests preserved with `database.list_companies`/`update_company_fetch_status` mocks so seeded ATS boards do not add unplanned network calls or dry-run writes.
- `docs/PROJECT_STATUS.md`, `docs/TASKS.md`, `docs/ARCHITECTURE.md`, `docs/TESTING.md`, `docs/SESSION_HANDOFF.md`: updated with Task 04 registry design, endpoints, schema, actual test/live results, limitations, Git state and next task.

Improved:
- All ATS jobs now flow through the existing single pipeline: normalization -> existing location eligibility -> existing `engine/job_matcher.calculate_match_score(title, description, skills)` with threshold 70 -> existing duplicate detection -> `save_job_with_status`; no threshold or matcher scoring changes.
- Failures on one company board, one provider or one source do not stop other boards/sources; ATS registry failure does not block Youth4work/Remotive.
- Official URLs are preserved from provider payloads; no URLs or board IDs invented; no arbitrary company discovery/scraping.

Files Created:
- `sources/ashby.py`
- `tests/test_ats_sources.py`
- `tests/test_ats_pipeline.py`

Files Modified:
- `database/db.py`
- `engine/job_normalization.py`
- `engine/pipeline.py`
- `sources/greenhouse.py`
- `sources/lever.py`
- `tests/test_database.py`
- `tests/test_job_normalization.py`
- `tests/test_pipeline.py`
- `docs/PROJECT_STATUS.md`
- `docs/TASKS.md`
- `docs/ARCHITECTURE.md`
- `docs/TESTING.md`
- `docs/CHANGELOG.md`
- `docs/SESSION_HANDOFF.md`

Tests Executed:
- Mocked suite: `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v` -> `Ran 112 tests in 4.805s` - `OK` (exit code 0). Breakdown: 20 matcher + 20 HTTP client + 9 sources + 1 logging + 8 location + 6 normalization + 6 dedup + 7 database + 7 pipeline + 14 ATS sources + 11 ATS pipeline + 3 app. Net +31 vs Task 03's 81; no real network calls in tests.
- Compile: `.\venv\Scripts\python.exe -m py_compile ...` (28 relevant app/database/engine/sources/test files) -> exit code 0.
- Controlled live read-only ATS smoke (actual network calls, 2026-12-26): inline Python `pipeline.run_ingestion(dry_run=True)` with Youth4work/Remotive stubbed and DB write functions guarded; Groww/Greenhouse 8 + Meesho/Lever 63 + Supabase/Ashby 77 = 148 fetched and normalized; 146 location-rejected (77 ambiguous remote flagged review); 2 low-match rejected; duplicate 0; accepted 0; would insert/update 0/0; source errors none; real DB unchanged.
- Database read-only verification before/after live smoke: size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`, 6 rows/scores/categories/statuses identical; real DB still has no `companies` table (migration not run).
- Git verification after Task 04: branch `main`; latest commit `753ec71b620816573793d0eb21363d86d9153855` ("task 4 completed", 2026-12-26T19:45:12+05:30), matching `origin/main` (`0 0`). Task 04 committed and pushed; Task 04.1 later committed and pushed in `d0be007`; Task 04.2 later committed and pushed in `3a5d096` (current HEAD); Task 05 is ready for planning, not implemented.

Known Remaining Issues:
- Live ATS smoke accepted 0 of 148 jobs (146 location-rejected, 77 ambiguous flagged review; 2 low-match below 70); 0-accepted live relevance/coverage issue continues from Task 03 and needs Product Manager-guided investigation. Threshold and location rules were not changed.
- Live persistence/status-write/duplicate/update paths not exercised (accepted 0); verified only with mocked/temp-SQLite tests.
- Real `database/jobs.db` remains on pre-Task-04 schema (no `companies` table); migration will occur on next normal save-mode startup. Normal live save run and `cleanup_jobs.py` not executed; require PM approval.
- Only 3 manually verified boards are seeded; no automatic company discovery. Additional boards require official careers page + ATS board ID verification.
- ATS `skills` are generally empty; ATS-specific department/team/workplace/timestamps are not persisted in the 14 common `jobs` columns. Lever pagination capped at 20 pages × 50 postings. Experience filtering still open; Task 05-08 not implemented.
- Task 04 committed and pushed in `753ec71b620816573793d0eb21363d86d9153855`; Task 04.1 later committed and pushed in `d0be007`; Task 04.2 later committed and pushed in `3a5d096` (current HEAD); Task 05 is ready for planning, not implemented.

## 2026-12-26 - Task 03 Documentation Synchronization

Changed:
- `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/TESTING.md`: documentation-only synchronization after Task 03 was committed and pushed in `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183` ("task completed") on `main`, matching `origin/main`.
- Corrected outdated statements describing Task 03 as uncommitted and replaced old latest-commit references with `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183`.
- Synchronized current objective and recorded the next roadmap: Task 04 company careers pages and ATS integrations (Greenhouse, Lever, Ashby); Task 05 Indeed, Naukri and Hirect integration feasibility and supported connectors; Task 06 dashboard; Task 07 resume/profile and application tracking; Task 08 assisted application automation with user approval before final submission.
- Recorded known issue: Task 03 live dry-run fetched 25 jobs but accepted 0; actual job relevance and source coverage need further investigation.
- Preserved actual Task 03 test results (81 mocked tests, `Ran 81 tests in 0.682s`, `OK`) and live dry-run observations; no additional tests or live verification were run or claimed.

Unchanged:
- No Python code, test files, database files, `cleanup_jobs.py`, or runtime data changed/executed. No commit or push performed for this documentation synchronization.

Documentation sync verification:
- Branch `main`; latest local commit and `origin/main` both `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183`; tracking count `0 0`; working tree clean before documentation edits, only the five documentation files modified afterward.

## 2026-12-26 - Task 03: Unified Job Ingestion Pipeline

Added:
- `engine/pipeline.py`: unified ingestion orchestrator for Youth4work and Remotive. Fetches both sources independently, normalizes, validates locations, applies the single common matcher, checks duplicates, saves qualified jobs, reports counts, and isolates one source failure from the other. Supports `dry_run=True`.
- `engine/job_normalization.py`: common 14-field normalization for both sources; source-prefixed external IDs (`youth4work_<id>`, `remotive_<id>`); maps Remotive `company_name`, `candidate_required_location`, `tags`, `job_type`, `salary`, `url`; preserves exact source location text.
- `engine/location_eligibility.py`: testable location validation. On-site/hybrid requires Nagpur/Pune/Hyderabad; remote requires explicit India wording; missing locations rejected; Worldwide/broad ambiguous remote locations rejected and flagged `review_required`.
- `engine/deduplication.py`: conservative duplicate tracker. Normalized application URL (safe canonicalization) or exact normalized company+title+location triple; same external ID updates; title-only never marks duplicate.
- Tests: `tests/test_location_eligibility.py` (8), `tests/test_job_normalization.py` (4), `tests/test_deduplication.py` (6), `tests/test_database.py` (3), `tests/test_pipeline.py` (7), `tests/test_app.py` (3) — 31 new mocked tests.

Changed:
- `app.py`: now runs the unified pipeline for both sources, prints accepted job details and ingestion summary, supports `--dry-run` (no database writes), and rejects unknown options with exit code 2.
- `sources/remotive.py`: `fetch_jobs()` now returns raw unique candidates using the preserved endpoint, query params, headers, timeout, retry/backoff and per-term error isolation; removed separate Remotive scoring and old location eligibility filtering so only the common matcher and location validator govern ingestion.
- `database/db.py`: added `save_job_with_status()` returning `inserted`/`updated`/`skipped` and read-only `fetch_existing_jobs()` for duplicate detection; kept existing `save_job()` boolean return compatible; preserves existing `status`/`created_at` on update; no schema migration required.
- `tests/test_sources.py`: Remotive fetch tests updated for raw candidate output (no source-level scoring/location filters); source test count remains 9.
- `docs/PROJECT_STATUS.md`, `docs/TASKS.md`, `docs/TESTING.md`, `docs/SESSION_HANDOFF.md`: updated with Task 03 architecture, tests, live dry-run observations, actual Git state and remaining risks.

Improved:
- Both sources are now wired through one application pipeline and one matching engine (`engine/job_matcher.py`), threshold still 70.
- Cross-source duplicate prevention, consistent location validation, separate insert/update reporting, safe read-only dry-run, and source failure isolation.
- Existing SQLite data remains compatible; no schema migration, no deletions, no `cleanup_jobs.py` run.

Files Created:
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

Files Modified:
- `app.py`
- `database/db.py`
- `sources/remotive.py`
- `tests/test_sources.py`
- `docs/PROJECT_STATUS.md`
- `docs/TASKS.md`
- `docs/TESTING.md`
- `docs/CHANGELOG.md`
- `docs/SESSION_HANDOFF.md`

Tests Executed:
- Mocked: `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v` -> `Ran 81 tests in 0.682s` - `OK` (exit code 0). Breakdown: 20 matcher + 20 HTTP client + 9 source + 1 logging + 8 location + 4 normalization + 6 dedup + 3 database + 7 pipeline + 3 app.
- Compile: `.\venv\Scripts\python.exe -m py_compile app.py cleanup_jobs.py config.py logging_config.py database\db.py engine\job_matcher.py engine\location_eligibility.py engine\job_normalization.py engine\deduplication.py engine\pipeline.py sources\http_client.py sources\youth4work.py sources\remotive.py tests\test_http_client.py tests\test_sources.py tests\test_logging_config.py tests\test_job_matcher.py tests\test_location_eligibility.py tests\test_job_normalization.py tests\test_deduplication.py tests\test_database.py tests\test_pipeline.py tests\test_app.py` -> exit code 0.
- Live read-only dry-run: `.\venv\Scripts\python.exe app.py --dry-run` -> exit code 0. Fetched Youth4work 14 + Remotive 11 = 25 normalized; location rejected 11 (7 ambiguous for review); low-match rejected 14; duplicate 0; accepted 0; new saved 0; existing updated 0; would insert/update 0/0; source errors none; database writes none.
- Database read-only check before/after live dry-run: size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4` unchanged; 6 rows, all score/category/status unchanged.
- Git verification after Task 03 delivery: branch `main`, latest commit `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183` ("task completed", 2026-12-26T15:59:46+05:30), matching `origin/main` (`0 0`); Task 03 committed and pushed. The earlier uncommitted-state note was superseded by the documentation synchronization entry above.

Known Remaining Issues:
- **Known issue:** live dry-run fetched 25 jobs (Youth4work 14 + Remotive 11) but accepted 0 (Youth4work 14 low-match; Remotive 11 location-rejected). Actual job relevance and source coverage need further investigation. Live insert/update/duplicate persistence paths were not exercised; covered by mocked/temp-SQLite tests only.
- Normal live save run against real SQLite not executed; `cleanup_jobs.py` not run; dashboard not verified.
- Experience filtering remains open; roadmap Task 04 careers pages/ATS (Greenhouse, Lever, Ashby), Task 05 Indeed/Naukri/Hirect feasibility and connectors, Task 06 dashboard, Task 07 resume/profile and application tracking, Task 08 assisted application automation (user approval before final submission) not implemented.
- Existing 6 DB jobs remain all score 0 / Not Relevant / discovered.

## 2026-12-26 - Task 02.1: Retry-After Policy Correction and Controlled Live Smoke Test

Added:
- `scripts/live_source_smoke_test.py`: controlled read-only live smoke test. Does not call `app.py`, does not import or write SQLite, and does not run `cleanup_jobs.py`. Youth4work is limited to Nagpur / Laravel / page 1 / at most 2 details; Remotive is limited to search term PHP. Reports HTTP success, response structure validity, jobs, titles, location values and captured retry/error logs.
- Added 8 tests and removed 1 obsolete clamping test (net +7 tests, suite 43 -> 50): HTTP client 15 -> 20 tests; source reliability 7 -> 9 tests.

Changed:
- `sources/http_client.py`: Retry-After within `max_backoff` is respected. Retry-After above `max_backoff` no longer gets clamped and retried early; the helper logs an ERROR that the retry is deferred because the requested delay exceeds the configured limit and raises `requests.HTTPError` with the response attached. Callers catch `requests.RequestException` and continue safely. Bounded exponential backoff for ordinary network failures is unchanged.
- `tests/test_http_client.py`: replaced the old clamping test with below/equal/above `max_backoff` tests (429 and 503), HTTP-date above `max_backoff`, bounded exponential backoff without Retry-After, and HTTP-date parser cases.
- `tests/test_sources.py`: added Youth4work and Remotive tests confirming a Retry-After beyond the limit is not retried early and the source continues with the next query/term.
- `docs/SESSION_HANDOFF.md`: corrected stale Git information to branch `main`, latest commit `20bd097` matching remote `origin/main` (verified with `git ls-remote`), and documented Task 02.1 changes.

Fixed:
- Clients no longer retry earlier than a server-requested Retry-After when that delay exceeds `max_backoff`.

Files Created:
- `scripts/live_source_smoke_test.py`

Files Modified:
- `sources/http_client.py`
- `tests/test_http_client.py`
- `tests/test_sources.py`
- `docs/PROJECT_STATUS.md`
- `docs/TASKS.md`
- `docs/TESTING.md`
- `docs/CHANGELOG.md`
- `docs/SESSION_HANDOFF.md`

Tests Executed:
- Mocked: `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v` -> `Ran 50 tests in 0.084s` - `OK` (exit code 0).
- Compile: `.\venv\Scripts\python.exe -m py_compile app.py cleanup_jobs.py config.py logging_config.py sources\http_client.py sources\youth4work.py sources\remotive.py scripts\live_source_smoke_test.py tests\test_http_client.py tests\test_sources.py tests\test_logging_config.py tests\test_job_matcher.py` -> exit code 0.
- Live smoke (actual network calls, read-only): `.\venv\Scripts\python.exe scripts\live_source_smoke_test.py` -> exit code 0, both sources PASS.
  - Youth4work Nagpur / Laravel / page 1: HTTP success, valid structure, 0 jobs, 0 detail requests, no retries/errors observed.
  - Remotive PHP: HTTP success, valid structure, 12 jobs; locations Worldwide 6, USA 3, three mixed non-India regions; 0 India mentions; no retries/errors observed.
- Database read-only check before and after live smoke: 6 rows, same SHA-256 `1dcfea3b...`, scores unchanged; no database modifications.

Known Remaining Issues:
- Youth4work detail path was not exercised live because the scoped search returned 0 jobs; covered by mocked tests only.
- Remotive PHP results include many non-PHP titles and 6 "Worldwide" locations; actual India eligibility and existing `location_eligible` handling of "Worldwide" need review.
- Dashboard not implemented/verified; Remotive not wired into `app.py`; Greenhouse and Lever planned; duplicate prevention, location normalization and experience filtering still open.

## 2026-12-26 - Task 02: API Reliability and Error Logging

Added:
- `sources/http_client.py`: reusable HTTP helper with configurable max attempts, bounded exponential backoff, Retry-After handling (initial policy clamped Retry-After to `max_backoff`; corrected in Task 02.1), retry of 429/500/502/503/504 and connection/timeout errors, permanent client-error pass-through, JSON parsing and response type validation.
- `logging_config.py`: centralized console + rotating file logging at `logs/jobhunt.log`, auto-created log directory, 1 MB max size with 3 backups.
- Tests: `tests/test_http_client.py` (15 tests), `tests/test_sources.py` (7 tests), `tests/test_logging_config.py` (1 test).

Changed:
- `sources/youth4work.py` now uses the shared HTTP helper while preserving endpoints, payload fields, cities, queries, pagination, exact-city validation and job normalization. Retry delays enforce at least `REQUEST_DELAY` (1.05s) and failed searches/details log errors and continue.
- `sources/remotive.py` now uses the shared HTTP helper with response validation and logging; endpoint, query params, location eligibility and scoring logic are unchanged. One failed term continues to the next.
- `app.py` calls `configure_logging()` at startup.

Fixed:
- Temporary network errors, timeouts, HTTP 429 and temporary server errors now retry with bounded backoff.
- Invalid JSON, unexpected API response structures and malformed entries are handled safely with logging.
- API failures are logged with levels and timestamps instead of only basic prints.

Files Created:
- `logging_config.py`
- `sources/http_client.py`
- `tests/test_http_client.py`
- `tests/test_sources.py`
- `tests/test_logging_config.py`

Files Modified:
- `app.py`
- `sources/youth4work.py`
- `sources/remotive.py`
- `docs/PROJECT_STATUS.md`
- `docs/TASKS.md`
- `docs/TESTING.md`
- `docs/CHANGELOG.md`
- `docs/SESSION_HANDOFF.md`

Tests Executed:
- `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v` -> Ran 43 tests in 0.073s - OK (exit code 0)
- `.\venv\Scripts\python.exe -m py_compile app.py cleanup_jobs.py config.py logging_config.py sources\http_client.py sources\youth4work.py sources\remotive.py tests\test_http_client.py tests\test_sources.py tests\test_logging_config.py tests\test_job_matcher.py` -> exit code 0
- Default logging smoke check -> `logs/jobhunt.log` created and contains formatted INFO record.

Known Remaining Issues:
- No live API calls were executed in Task 02; mocked tests only.
- Dashboard not implemented/verified.
- Remotive source not wired into `app.py`.
- Greenhouse and Lever integrations are planned.
- Large Retry-After values were clamped to max_backoff (corrected in Task 02.1: now deferred and aborted with HTTPError).

## 2026-12-26 - Task 01: Matching Engine Stabilization

Added:
- Regression test suite `tests/test_job_matcher.py` with 20 automated unittest cases.
- Database backup creation in `cleanup_jobs.py` before any score update.

Changed:
- Matcher scoring reworked: PHP/Laravel have the highest weight; single React, Next.js, Node.js and Express.js developer roles now reach the configured 70 threshold.
- Added boundary-safe phrase matching and technology alias normalization (ReactJS, NodeJS, ExpressJS, NextJS, React.js, Node JS, Express JS, Next JS, Node Dot Js).
- `cleanup_jobs.py` now passes title, description and skills separately, creates a backup, and updates only changed `match_score` / `match_category` values.
- Removed duplicate `CITIES` declaration in `config.py`.
- Declared runtime dependencies `requests` and `beautifulsoup4` in `requirements.txt`.

Fixed:
- `app.py` and `cleanup_jobs.py` no longer merge description and skills into one matcher argument.
- Hardcoded threshold 40 replaced with `config.MINIMUM_MATCH_SCORE` (70).
- Java-only, QA/testing, WordPress-only, sales, customer/technical support, management/leadership, data analyst and infrastructure roles are rejected.
- Generic titles such as Software Developer, Backend Developer, Full Stack Developer and Web Developer return 0 when no target technology is present.

Files Modified:
- `app.py`
- `cleanup_jobs.py`
- `config.py`
- `engine/job_matcher.py`
- `requirements.txt`
- `tests/test_job_matcher.py` (new)
- `docs/PROJECT_STATUS.md`
- `docs/TASKS.md`
- `docs/TESTING.md`
- `docs/SESSION_HANDOFF.md`
- `docs/CHANGELOG.md`

Tests Executed:
- `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v` → Ran 20 tests in 0.020s — OK
- `.\venv\Scripts\python.exe -m py_compile app.py cleanup_jobs.py config.py engine\job_matcher.py database\db.py tests\test_job_matcher.py` → OK
- `.\venv\Scripts\python.exe cleanup_jobs.py` → 6 jobs recalculated; backup created at `database/backups/jobs_20261226_141818.db`; 1 row updated (id=6 Full Stack Manager 70 Good Match → 0 Not Relevant); 0 relevant jobs.

Known Remaining Issues:
- API retry/exponential backoff and richer error logging not implemented.
- Dashboard not implemented/verified.
- Remotive source not wired into `app.py`.
- Greenhouse and Lever integrations are planned.

## 2026-12-26

- Reviewed initial project architecture.
- Integrated Youth4work job-search API.
- Implemented SQLite database initialization and job upsert.
- Improved job matching rules.
- Identified matcher argument integration bug.
- Identified inconsistent score thresholds.
- Identified missing dependency declarations.

## Update Format

### YYYY-MM-DD
Added:
- 

Changed:
- 

Fixed:
- 

Files Modified:
- 

Tests Executed:
- 

Known Remaining Issues:
- 