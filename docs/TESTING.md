# TESTING REPORT

Last Updated: 2026-12-26 (Task 04.3)

## Environment
OS: Windows  
Python: 3.15.3  
Virtual Environment: venv (`D:\PROJECT\jobhunt\venv`)  
Installed relevant packages: requests 2.34.2, beautifulsoup4 4.15.0

## Test Results (latest executed: Task 04.2, 2026-12-26; unchanged by documentation-only Task 04.3)

Repository state at start of Task 04.2: branch `main`, commit `d0be00759a317791351dc03955b2e33800caa4df` ("feat: Implement apply_url persistence and related tests for ATS integrations"), Task 04.1 committed and pushed there, matching `origin/main` (`0 0`); working tree was clean. Task 04.2 was subsequently reviewed, approved, committed and pushed in `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` ("fix: preserve existing apply_url on ingestion and sync docs for task 04.2", 2026-12-26T20:19:02+05:30), which is the latest commit/current HEAD. Task 04.3 is documentation-only: no tests were run or code changed in Task 04.3. Task 05 (Indeed/Naukri/Hirect feasibility and supported connectors) is ready for planning, not implemented.

| Test | Result | Notes |
|---|---|---|
| Full automated suite (mocked) | Passed - 115/115 | 2026-12-26, unittest discovery; `Ran 115 tests in 4.110s`; no real network calls |
| Matcher regression suite | Passed - 20/20 | Unchanged scoring/threshold from Task 01 |
| HTTP client tests | Passed - 20/20 | Unchanged Task 02.1 Retry-After policy coverage |
| Source reliability tests | Passed - 9/9 | Youth4work 5, Remotive 4; mocked, no network |
| Logging configuration test | Passed - 1/1 | Console and rotating file handler verified |
| Location eligibility tests | Passed - 8/8 | Unchanged |
| Job normalization tests | Passed - 7/7 | Unchanged since Task 04.1 (apply_url preservation/15 fields/no fabrication) |
| Deduplication tests | Passed - 6/6 | Unchanged from Task 03 |
| Database interface tests | Passed - 9/9 | +1 in Task 04.2 (empty/missing incoming apply_url preserves stored value; status preserved; new job stores `""`); temp SQLite only |
| Pipeline integration tests | Passed - 7/7 | Helpers isolate ATS registry/status writes; dry-run no-write preserved |
| ATS source connector tests | Passed - 14/14 | Greenhouse 5, Lever 4, Ashby 5; mocked HTTP |
| ATS pipeline tests | Passed - 11/11 | Assertions include apply_url insert + repeated-ingestion v1 -> v2 update preserving status; mocked sources/temp SQLite |
| App entry point tests | Passed - 3/3 | Unchanged from Task 03 |
| Python compile check | Passed | 28 relevant files; exit code 0 |
| Controlled live read-only ATS diagnostic dry-run | Completed in Task 04.1 - 0 accepted (exit 0) | Not rerun in Task 04.2 or Task 04.3; actual ATS APIs, one verified board per provider, real DB read-only; 148 fetched/normalized; rejection reasons/samples/low-match details recorded |
| Database read-only verification | Passed | Baseline unchanged through Task 04.2: SHA-256 `1dcfea3b...`, size 40960, mtime_ns 1798274898368450200, 6 rows, tables `jobs` + `sqlite_sequence` |
| Normal live save run (`app.py`) | Not run | Would write/migrate real SQLite; requires PM approval |
| `cleanup_jobs.py` | Not run | Prohibited |

## Task 04.2 Automated Test Execution Record (committed and pushed in 3a5d096)

Date: 2026-12-26  
Command: `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`  
Actual Result: `Ran 115 tests in 4.110s` - `OK`  
Exit code: 0  
Pass/Fail: Pass

New regression test result:
```text
test_repeated_saves_preserve_apply_url_when_incoming_is_empty_or_missing (test_database.DatabaseInterfaceTests.test_repeated_saves_preserve_apply_url_when_incoming_is_empty_or_missing) ... ok
```

Compile check command:
```powershell
.\venv\Scripts\python.exe -m py_compile app.py cleanup_jobs.py config.py logging_config.py database\db.py engine\job_matcher.py engine\location_eligibility.py engine\job_normalization.py engine\deduplication.py engine\pipeline.py sources\http_client.py sources\youth4work.py sources\remotive.py sources\greenhouse.py sources\lever.py sources\ashby.py tests\test_http_client.py tests\test_sources.py tests\test_ats_sources.py tests\test_logging_config.py tests\test_job_matcher.py tests\test_location_eligibility.py tests\test_job_normalization.py tests\test_deduplication.py tests\test_database.py tests\test_pipeline.py tests\test_ats_pipeline.py tests\test_app.py
```
Actual Result: exit code 0, no errors (28 files).  
Pass/Fail: Pass

Test count breakdown (Task 04.2): 20 matcher + 20 HTTP client + 9 source reliability + 1 logging + 8 location + 7 normalization + 6 deduplication + 9 database + 7 pipeline + 14 ATS sources + 11 ATS pipeline + 3 app = 115.

Change from Task 04.1 (114 tests): +1 test. `tests/test_database.py` grows 8 -> 9 (`test_repeated_saves_preserve_apply_url_when_incoming_is_empty_or_missing`); all other test files unchanged. Tests are mocked/temp-SQLite; no automated test makes live API calls.

### Task 04.2 Required Regression Coverage and Actual Results

Test: `tests/test_database.py::DatabaseInterfaceTests.test_repeated_saves_preserve_apply_url_when_incoming_is_empty_or_missing` (uses temporary SQLite; real DB untouched).

| # | Required scenario | Actual assertion in test | Result |
|---|---|---|---|
| 1 | Insert job with apply_url v1 | Insert `greenhouse_202` with `https://boards.test/apply-v1`; result `inserted`; stored row has `apply_url` v1 and `status='discovered'` | Pass |
| 2 | Re-ingest same job with apply_url v2; database contains v2 | Save same external ID with `https://boards.test/apply-v2`; result `updated` | Pass |
| 3 | Re-ingest same job with empty apply_url; database still contains v2 | Save with `apply_url=""`; result `updated`; stored value remains v2 (`COALESCE(NULLIF('', ''), jobs.apply_url, '')`) | Pass |
| 4 | Re-ingest same job without apply_url; database still contains v2 | Save with `apply_url` key removed; parameter becomes `""`; result `updated`; stored value remains v2 | Pass |
| 5 | Existing status `applied` remains unchanged | Status set to `applied` before repeats; final assert `status='applied'` after both empty/missing saves | Pass |
| 6 | New job with no apply_url stores empty string | Insert `greenhouse_203` without `apply_url`; result `inserted`; stored `apply_url == ""` | Pass |

Existing regression coverage retained and passing: `test_save_job_persists_and_updates_apply_url_without_resetting_status` (non-empty v1 -> v2 updates, `status='applied'` preserved), migration test (`test_existing_database_migration_and_status_are_preserved`), and all earlier Task 01-04.1 tests.

Task 04.2 did not run live network calls, normal save mode, `cleanup_jobs.py` or real DB migration, and did not modify `database/jobs.db` (size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`; tables `jobs`, `sqlite_sequence`; 6 rows; still no `apply_url` column or `companies` table).

Git state at start of Task 04.2: branch `main`; HEAD `d0be00759a317791351dc03955b2e33800caa4df`; Task 04.1 committed and pushed; matching `origin/main` (`0 0`). Task 04.2 changes were uncommitted during implementation; after Product Manager review and approval they were committed and pushed in `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` ("fix: preserve existing apply_url on ingestion and sync docs for task 04.2", 2026-12-26T20:19:02+05:30), which is the current HEAD matching `origin/main`. Task 05 is ready for planning, not implemented.

## Task 04.3 Documentation-Only Verification

Task 04.3 corrected documentation status references after the Task 04.2 commit. It did not modify application code, tests, database files, matcher/location rules or schema, and it did not run live network calls, ingestion, cleanup, tests or database migration.

Verification performed:
- Documentation consistency review across `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/TESTING.md`, `docs/ARCHITECTURE.md`.
- `git diff --check`
- `git status --short --branch --untracked-files=all`
- `git diff`

Latest executed test result remains Task 04.2: `Ran 115 tests in 4.110s` - `OK` (exit code 0), compile exit code 0. No test results are claimed for Task 04.3. No commit or push was performed for Task 04.3; the documentation changes remain uncommitted pending Product Manager review.

## Task 04.1 Automated Test Execution Record (committed and pushed in d0be007)

Date: 2026-12-26  
Command: `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`  
Actual Result: `Ran 114 tests in 2.803s` - `OK`  
Exit code: 0  
Pass/Fail: Pass

Compile check command:
```powershell
.\venv\Scripts\python.exe -m py_compile app.py cleanup_jobs.py config.py logging_config.py database\db.py engine\job_matcher.py engine\location_eligibility.py engine\job_normalization.py engine\deduplication.py engine\pipeline.py sources\http_client.py sources\youth4work.py sources\remotive.py sources\greenhouse.py sources\lever.py sources\ashby.py tests\test_http_client.py tests\test_sources.py tests\test_ats_sources.py tests\test_logging_config.py tests\test_job_matcher.py tests\test_location_eligibility.py tests\test_job_normalization.py tests\test_deduplication.py tests\test_database.py tests\test_pipeline.py tests\test_ats_pipeline.py tests\test_app.py
```
Actual Result: exit code 0, no errors (28 files).  
Pass/Fail: Pass

Test count breakdown (Task 04.1): 20 matcher + 20 HTTP client + 9 source reliability + 1 logging + 8 location + 7 normalization + 6 deduplication + 8 database + 7 pipeline + 14 ATS sources + 11 ATS pipeline + 3 app = 114.

Change from Task 04 (112 tests): +2 tests. `tests/test_job_normalization.py` grows 6 -> 7 (+1); `tests/test_database.py` grows 7 -> 8 (+1); `tests/test_ats_pipeline.py` remains 11 with extended assertions. All new/extended tests are mocked/temp-SQLite; no automated test makes live API calls.

### Task 04.1 Required Coverage and Actual Results

| # | Required test case | Test method(s) | Actual result | Result |
|---|---|---|---|---|
| 1 | apply_url normalization for all three ATS providers | `test_ats_jobs_normalize_to_common_fields`, `test_apply_url_is_not_fabricated_when_source_payload_omits_it` (same file) | Greenhouse/Lever/Ashby preserve payload apply_url into 15-field common shape; Youth4work/Remotive without apply URL yield `""`; ATS payloads missing apply_url yield `""` (no fallback to job_url) | Pass |
| 2 | apply_url persistence on insert | `test_ats_pipeline.test_all_three_ats_providers_integrate_and_save_common_fields`, `test_database.test_save_job_persists_and_updates_apply_url_without_resetting_status` | Inserted Greenhouse/Lever/Ashby rows persist distinct source apply_url values; direct DB row has stored apply_url | Pass |
| 3 | apply_url update on repeated ingestion + status preserved | `test_ats_pipeline.test_repeated_run_updates_ats_job_instead_of_inserting`, `test_database.test_save_job_persists_and_updates_apply_url_without_resetting_status` | Second save/ingestion updates apply_url v1 -> v2 (and title) with result `updated`; `status='applied'` stays `applied` | Pass |
| 4 | Migration of existing SQLite DB without apply_url | `test_database.test_existing_database_migration_and_status_are_preserved` | Legacy table lacking apply_url gets column via `ALTER TABLE`; existing row has `apply_url=""`, keeps `status='applied'`; later save with apply_url updates it; 6-row/other data preserved | Pass |
| 5 | Existing Youth4work/Remotive tests continue passing | `test_pipeline.py` (7), `test_sources.py` (9), original normalization assertions, `test_app.py` (3) | All pass; common field order updated with apply_url at expected position; existing source behavior unchanged | Pass |
| 6 | Dry-run still performs no DB writes | `test_ats_pipeline.test_dry_run_does_not_write_jobs_or_registry_metadata`, `test_ats_pipeline.test_dry_run_before_registry_migration_uses_seeds_without_writing`, `test_pipeline.test_dry_run_reports_candidates_without_initializing_or_writing` | Guards fail if `initialize_database`/`save_job_with_status`/`update_company_fetch_status` called; DB bytes/mtime unchanged; registry metadata null; `would_insert`/`would_update` reported | Pass |

## Task 04.1 Rejected-Job Diagnostics (read-only live dry-run, 2026-12-26)

Harness: `pipeline.run_ingestion(dry_run=True)` with Youth4work/Remotive stubbed to `[]`, actual ATS APIs for one verified board per provider (`groww`/greenhouse, `meesho`/lever, `supabase`/ashby), and write functions patched to raise if called; real DB accessed read-only.

Actual results:
- Fetched/normalized: Groww/Greenhouse 8, Meesho/Lever 63, Supabase/Ashby 77 = 148; invalid 0.
- Location rejection counts grouped by exact reason:
  - `ambiguous_remote_location`: 77 (all `review_required=true`)
  - `outside_target_locations`: 69 (`review_required=false`)
  - Total location-rejected: 146
- Eligible location: 2; low-match rejected: 2 (both Meesho/Lever, score 0, `Not Relevant`);
  - `Cluster Head - Security & Investigation` — Meesho, location `Hyderabad, Telangana`, `is_remote=false`, reason `target_city`, score 0
  - `Cluster Head- Last Mile` — Meesho, location `Delhi, Delhi; Bangalore, Karnataka; Mumbai, Maharashtra; Ahmedabad, Gujarat; Ranchi, Jharkhand; Pune, Maharashtra; Agra, Uttar Pradesh; Varanasi, Uttar Pradesh`, `is_remote=false`, reason `target_city`, score 0
- Rejected samples (full 5-per-reason samples in `docs/SESSION_HANDOFF.md`): Supabase/Ashby remote roles such as `Head of Ecosystem` (`Remote, AMER`, remote true, review required) and Groww/Greenhouse non-target-city roles such as `Assistant Manager - Internal Audit` (`Bengaluru-VTP, India`, remote false).
- Duplicate candidates 0; accepted 0; would insert/update 0/0; source errors none; company fetches all `ok`.
- Real `database/jobs.db` unchanged: size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`, tables `jobs` + `sqlite_sequence`, 6 rows. Rejected jobs were not written.

## Task 04 Automated Test Execution Record (historical, committed in 753ec71)

Date: 2026-12-26  
Command: `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`  
Actual Result: `Ran 112 tests in 4.805s` - `OK`  
Exit code: 0  
Pass/Fail: Pass

Compile check command:
```powershell
.\venv\Scripts\python.exe -m py_compile app.py cleanup_jobs.py config.py logging_config.py database\db.py engine\job_matcher.py engine\location_eligibility.py engine\job_normalization.py engine\deduplication.py engine\pipeline.py sources\http_client.py sources\youth4work.py sources\remotive.py sources\greenhouse.py sources\lever.py sources\ashby.py tests\test_http_client.py tests\test_sources.py tests\test_ats_sources.py tests\test_logging_config.py tests\test_job_matcher.py tests\test_location_eligibility.py tests\test_job_normalization.py tests\test_deduplication.py tests\test_database.py tests\test_pipeline.py tests\test_ats_pipeline.py tests\test_app.py
```
Actual Result: exit code 0, no errors (28 files).  
Pass/Fail: Pass

Test count breakdown: 20 matcher + 20 HTTP client + 9 source reliability + 1 logging + 8 location + 6 normalization + 6 deduplication + 7 database + 7 pipeline + 14 ATS sources + 11 ATS pipeline + 3 app = 112.

Change from Task 03 (81 tests): +31 new mocked tests. `tests/test_ats_sources.py` adds 14; `tests/test_ats_pipeline.py` adds 11; `tests/test_database.py` grows 3 -> 7 (+4); `tests/test_job_normalization.py` grows 4 -> 6 (+2). `tests/test_pipeline.py` keeps 7 tests, with 4 tests updated to mock `database.list_companies` (or guard `update_company_fetch_status`) so existing Task 03 expectations exclude seeded ATS boards and dry-run makes no registry writes. All new database/pipeline tests use temporary SQLite or mocks; no automated test made live API calls.

## Task 04 Required Coverage and Actual Results

| # | Required test case | Test method(s) | Actual result | Result |
|---|---|---|---|---|
| 1 | Greenhouse success/empty/malformed/errors | `test_greenhouse_success_extracts_common_fields_and_urls`, `test_greenhouse_empty_jobs_returns_empty_list`, `test_greenhouse_malformed_payload_raises_value_error`, `test_greenhouse_malformed_entries_are_skipped`, `test_greenhouse_http_error_propagates_without_fake_jobs` | Verified endpoint `.../boards/groww/jobs?content=true`, timeout 30, extracted fields/unescaped HTML/URLs/timestamps, empty -> `[]`, missing/non-list `jobs` or malformed entries handled safely, HTTP error propagates without fabricated jobs | Pass |
| 2 | Lever success/pagination/empty/errors/public filter | `test_lever_pagination_and_field_extraction`, `test_lever_empty_response_returns_empty_list`, `test_lever_excludes_internal_draft_and_closed_postings`, `test_lever_http_error_propagates_with_context` | Verified `mode=json&limit&skip` pagination with second page and 1.0s spacing, empty list stops cleanly, internal/draft/closed/confidential excluded, timeout retried 3 times then propagates with provider/company/board logs | Pass |
| 3 | Ashby success/empty/malformed/errors/public filter | `test_ashby_success_extracts_locations_compensation_and_urls`, `test_ashby_empty_jobs_returns_empty_list`, `test_ashby_malformed_payload_raises_value_error`, `test_ashby_malformed_entries_are_skipped`, `test_ashby_network_error_propagates_with_context` | Verified `?includeCompensation=true`, primary+secondary locations combined, salary summary/min/max, workplace remote, timestamps/URLs; `isListed:false` excluded; malformed payload/entries handled; connection error retried 3 times with context logs | Pass |
| 4 | Registry add/update/disable/list/status/seed preservation | `test_company_registry_seeds_verified_boards_and_preserves_state`, `test_company_registry_add_update_disable_and_list`, `test_company_fetch_status_tracks_checked_success_and_error_timestamps`, `test_list_companies_read_only_fallback_does_not_create_database` | 3 verified seeds with evidence/URLs; re-init preserves disabled state; add/update/list/disable work with validation; failures preserve prior `last_success_at` and record `last_error`; re-success clears error; read-only fallback returns seeds without creating DB/table; read-only real table access leaves file bytes/mtime unchanged | Pass |
| 5 | Migration compatibility | `test_existing_database_migration_and_status_are_preserved`, `test_dry_run_before_registry_migration_uses_seeds_without_writing` | Legacy `jobs` schema migrated by `initialize_database`; existing row status preserved; dry-run on DB without `companies` table uses in-memory seeds, creates no table and leaves bytes/mtime unchanged | Pass |
| 6 | One company failure isolation | `test_one_company_failure_does_not_prevent_other_companies` | Groww Greenhouse failure recorded; Elastic Greenhouse and Meesho Lever still fetched/saved 2 jobs; Groww `last_error` recorded with `last_checked_at`, no `last_success_at`; other companies clear | Pass |
| 7 | ATS failure isolation from existing sources | `test_ats_failure_does_not_prevent_youth4work_or_remotive`, `test_registry_failure_does_not_stop_existing_sources` | All 3 ATS providers failing still saved 2 Youth4work/Remotive jobs and summary reported all errors; registry load failure still saved Youth4work job | Pass |
| 8 | No repeated board fetch in a run | `test_no_repeated_board_fetch_in_one_run` | Duplicate Groww board (case-insensitive) fetched once; `skipped_duplicate_boards == 1`; other providers not called | Pass |
| 9 | Common normalization and stable prefixed IDs | `test_ats_jobs_normalize_to_common_fields`, `test_ats_external_ids_do_not_double_source_prefixes`, `test_all_three_ats_providers_integrate_and_save_common_fields` | Exact common-field key order (14 fields at Task 04; now 15 including `apply_url` after Task 04.1); IDs `greenhouse_101`, `lever_meesho_job-1`, `ashby_supabase_ashby-1`; no prefix doubling; ATS fields persisted (`source`, `company`, `location`, `job_url`, `apply_url` asserted in Task 04.1, `employment_type`, `salary*`, `is_remote`) | Pass |
| 10 | Existing location eligibility on ATS jobs | `test_ats_location_eligibility_applies_existing_rules` | Pune and Remote-India accepted; Bengaluru, Worldwide, and bare "Remote" rejected (3 rejected, 2 flagged review); only 2 saved | Pass |
| 11 | Single common matcher and threshold 70 | `test_ats_uses_common_matcher_inputs_and_threshold_70` | `calculate_match_score` called with title/description/skills only; scores 70 accepted as Good Match, 69 rejected; 1 saved with score 70 | Pass |
| 12 | Cross-source duplicate handling | `test_cross_source_duplicate_url_with_remotive_is_skipped` | Greenhouse URL variant matching Remotive normalized URL skipped as duplicate; only Remotive job saved; duplicate count 1 | Pass |
| 13 | Repeated run updates, not inserts | `test_repeated_run_updates_ats_job_instead_of_inserting` | Second run updated existing job (`inserted 0 / updated 1`), preserved `status='applied'`, row count stayed 1, title updated | Pass |
| 14 | Dry-run read-only with planned actions | `test_dry_run_does_not_write_jobs_or_registry_metadata` | `initialize_database`, `save_job_with_status`, `update_company_fetch_status` guarded to fail if called; would-insert 1 / would-update 1 reported; DB bytes/mtime unchanged; registry timestamps remain null; existing row untouched; summary includes planned counts and company boards | Pass |
| 15 | Youth4work/Remotive regression | Existing `test_pipeline.py` (7), `test_sources.py` (9), `test_job_normalization.py` original tests, `test_app.py` (3) | All pass; `fetched_by_source` preserves `Youth4work`/`Remotive` keys and exact counts when no active ATS companies are patched in | Pass |

Additional Task 04 automated checks:
- `test_ats_pipeline` verifies save-mode registry timestamps are populated on success for all three providers.
- `test_dry_run_before_registry_migration_uses_seeds_without_writing` verifies missing `companies` table is not created and all three verified boards are fetched in memory with the right company names/board IDs.
- All 6 original Task 03 pipeline tests and the new/updated dry-run tests continue to assert read-only behavior.

## Task 04 Mocked Tests vs Live Smoke

Mocked verification (no network):
- 112 unit/integration tests passed.
- All ATS connector tests patch `sources.http_client.requests.get`; all pipeline tests patch source/connector `fetch_jobs`; no live APIs called.
- Database tests use temporary SQLite files under `tempfile.TemporaryDirectory()` with `database.db.DATABASE_PATH` patched; no real database touched.
- Live persistence, registry timestamp writes, duplicate skipping in live data, and live insert/update counts were not exercised by automated tests.

Controlled live smoke (actual ATS network calls, read-only, 2026-12-26):
- Harness: inline Python calling `engine.pipeline.run_ingestion(dry_run=True)` with `youth4work.fetch_jobs` and `remotive.fetch_jobs` stubbed to `[]` (so only the three verified ATS boards made network calls); `database.initialize_database`, `database.save_job_with_status`, and `database.update_company_fetch_status` patched to raise `AssertionError` if called. One verified board per provider, read-only real DB access. Not a full `app.py --dry-run` and not a save run.
- Actual result table:

| Metric | Actual live Task 04 result |
|---|---|
| Mode | DRY RUN (no database writes) |
| Groww / Greenhouse (`groww`) | HTTP success - 8 jobs fetched |
| Meesho / Lever (`meesho`) | HTTP success - 63 jobs fetched |
| Supabase / Ashby (`supabase`) | HTTP success - 77 jobs fetched |
| Fetched by source | Youth4work 0 (stubbed), Remotive 0 (stubbed), Greenhouse 8, Lever 63, Ashby 77 |
| Normalized jobs | 148 |
| Invalid jobs | 0 |
| Location rejected | 146 (ambiguous remote for review: 77) |
| Low-match rejected | 2 |
| Duplicate candidates | 0 |
| Accepted candidates | 0 |
| New jobs saved | 0 |
| Existing jobs updated | 0 |
| Would insert / would update | 0 / 0 |
| Source errors | none |
| Company fetch statuses | all 3 `ok` (error null) |

Live observations:
- All three verified boards responded with the same counts recorded during board verification: Groww 8, Meesho 63 (Lever pagination across pages), Supabase 77.
- 148 jobs normalized without invalid rows; only 2 passed location eligibility, and both were rejected below match threshold 70. The remaining 146 were location-rejected, of which 77 were flagged for review (ambiguous remote listings including `Remote, AMER`, `Remote, Global`, `Remote, EMEA`, `Remote, APAC`, etc.).
- Live smoke accepted 0 jobs, so live insert/update/registry-status persistence paths were not exercised end-to-end; they are verified with mocked/temp-SQLite tests only. The 0-accepted live relevance/coverage issue continues from Task 03 and needs PM-guided review; Task 04 did not alter threshold or location rules.

Database non-modification verification (read-only before and after live smoke):
- `database/jobs.db` size: 40960 bytes (unchanged)
- mtime_ns: 1798274898368450200 (unchanged)
- SHA-256: `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4` (unchanged)
- Rows: 6; all existing IDs/external IDs/scores/categories/statuses unchanged (`[(1, 'youth4work_249286', 0, 'Not Relevant', 'discovered'), ..., (6, 'youth4work_250508', 0, 'Not Relevant', 'discovered')]`)
- Real database still has pre-Task-04 schema (no `companies` table); migration did not run because dry-run skips `initialize_database()`.

## Previous Task Verification (Historical)

Task 03 (2026-12-26, committed `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183`):
- Mocked suite: `Ran 81 tests in 0.682s` - `OK`; compile exit 0.
- Live `app.py --dry-run` on 2026-12-26: exit 0; fetched Youth4work 14 + Remotive 11 = 25 normalized; location rejected 11 (7 ambiguous review); low-match rejected 14; duplicate 0; accepted 0; saved 0; updated 0; source errors none; DB unchanged (SHA-256 above).
- Breakdown then: 20 matcher + 20 HTTP client + 9 sources + 1 logging + 8 location + 4 normalization + 6 dedup + 3 database + 7 pipeline + 3 app = 81. Known issue: 25 fetched, 0 accepted.

Task 02.1 (2026-12-26, before Task 03):
- Mocked suite: `Ran 50 tests in 0.084s` - `OK`; compile exit 0.
- One controlled live smoke via `scripts/live_source_smoke_test.py` exit 0: Youth4work Nagpur/Laravel/page 1 returned 0 jobs; Remotive PHP returned 12 jobs with 6 `Worldwide` and 0 India mentions; DB unchanged.
- Retry-After above `max_backoff` defers/aborts with `HTTPError` instead of retrying early; below/equal respected; ordinary failures use bounded exponential backoff. Covered by 20 HTTP client and 9 source tests still passing in the 112-test suite.

Task 02 (historical initial delivery, commit `20bd097`): 43 mocked tests passed; no live API calls.

Task 01 (historical): 20 matcher regression tests passed; backup created at `database/backups/jobs_20261226_141818.db`; id=6 Full Stack Manager recalculated from 70/Good Match to 0/Not Relevant; all 6 rows preserved. `cleanup_jobs.py` has not been run since Task 01.

## Not Executed in Task 04 / Task 04.1 / Task 04.2 / Task 04.3

- Normal live `app.py` save run against real SQLite (no migration to `companies` or `apply_url`, no live inserts/updates/apply_url persistence/registry timestamps). Task 04.2 and Task 04.3 did not run any live network calls.
- Tests in Task 04.3 (documentation-only changes; latest actual test run was Task 04.2's 115 tests).
- `cleanup_jobs.py`.
- Automated tests with live network calls (all mocked).
- Live acceptance of any ATS job (Task 04 and Task 04.1 diagnostics accepted 0), so live apply_url persistence/duplicate/update/registry-status paths were not exercised.
- Dashboard verification; Indeed/Naukri/Hirect connectors; experience filtering implementation; resume/profile and auto-apply features.
