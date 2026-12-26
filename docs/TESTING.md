# TESTING REPORT

## Environment
OS: Windows  
Python: 3.15.3  
Virtual Environment: venv (`D:\PROJECT\jobhunt\venv`)  
Installed relevant packages: requests 2.34.2, beautifulsoup4 4.15.0

## Documentation Synchronization Note (2026-12-26)

Task 03 is committed and pushed at `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183` ("task completed") on `main`, matching `origin/main`. This documentation-only synchronization did not modify Python code or database files, did not run `cleanup_jobs.py`, did not run normal live save mode, and did not re-run tests or live checks. The actual Task 03 test results and live dry-run observations below are preserved unchanged. Known issue: Task 03 live dry-run fetched 25 jobs but accepted 0; actual job relevance and source coverage need further investigation. Next roadmap: Task 04 careers pages/ATS (Greenhouse, Lever, Ashby); Task 05 Indeed/Naukri/Hirect feasibility and connectors; Task 06 dashboard; Task 07 resume/profile and application tracking; Task 08 assisted application automation with user approval before final submission.

## Test Results (latest: Task 03, 2026-12-26)

| Test | Result | Notes |
|---|---|---|
| Full automated suite (mocked) | Passed - 81/81 | 2026-12-26, unittest discovery; no real network calls |
| Matcher regression suite | Passed - 20/20 | Unchanged scoring/threshold from Task 01 |
| HTTP client tests | Passed - 20/20 | Unchanged Task 02.1 Retry-After policy coverage |
| Source reliability tests | Passed - 9/9 | Youth4work 5, Remotive 4; mocked, no network |
| Logging configuration test | Passed - 1/1 | Console and rotating file handler verified |
| Location eligibility tests | Passed - 8/8 | New in Task 03 |
| Job normalization tests | Passed - 4/4 | New in Task 03 |
| Deduplication tests | Passed - 6/6 | New in Task 03 |
| Database interface tests | Passed - 3/3 | New in Task 03; temp SQLite only |
| Pipeline integration tests | Passed - 7/7 | New in Task 03; mocked sources/temp SQLite |
| App entry point tests | Passed - 3/3 | New in Task 03; mocked pipeline |
| Python compile check | Passed | 23 relevant files; exit code 0 |
| Controlled live dry-run (`app.py --dry-run`) | Passed - exit code 0 | Actual APIs; read-only; no database writes |
| Database read-only verification | Passed | Before and after live dry-run: same SHA-256/mtime, 6 rows, statuses/scores unchanged |
| Normal live save run (`app.py`) | Not run | Would write to real SQLite; wait for PM approval |
| `cleanup_jobs.py` | Not run | Prohibited in Task 03 |
| Dashboard | Not verified | Not implemented yet |

## Task 03 Automated Test Execution Record

Date: 2026-12-26  
Command: `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`  
Actual Result: `Ran 81 tests in 0.682s` - `OK`  
Exit code: 0  
Pass/Fail: Pass

Compile check command: `.\venv\Scripts\python.exe -m py_compile app.py cleanup_jobs.py config.py logging_config.py database\db.py engine\job_matcher.py engine\location_eligibility.py engine\job_normalization.py engine\deduplication.py engine\pipeline.py sources\http_client.py sources\youth4work.py sources\remotive.py tests\test_http_client.py tests\test_sources.py tests\test_logging_config.py tests\test_job_matcher.py tests\test_location_eligibility.py tests\test_job_normalization.py tests\test_deduplication.py tests\test_database.py tests\test_pipeline.py tests\test_app.py`  
Actual Result: exit code 0, no errors  
Pass/Fail: Pass

Test count breakdown: 20 matcher + 20 HTTP client + 9 source reliability + 1 logging + 8 location + 4 normalization + 6 deduplication + 3 database + 7 pipeline + 3 app = 81.

Change from Task 02.1 (50 tests): +31 new mocked tests across the six new test files. `tests/test_sources.py` remains 9 tests (5 Youth4work + 4 Remotive); the old Remotive scoring/location test was replaced with a raw-candidate fetch test because source-level separate scoring/location filtering was removed in Task 03. All database and pipeline tests use temporary SQLite databases or mocks. No automated test made live API calls.

## Task 03 Required Coverage and Actual Results

| # | Required test case | Test method(s) | Actual result | Result |
|---|---|---|---|---|
| 1 | Both sources integrated into pipeline | `test_both_sources_are_integrated_normalized_and_saved`, `test_main_runs_unified_pipeline_with_dry_run_flag` | Fetched `{'Youth4work': 1, 'Remotive': 1}`; 2 normalized; 2 saved with correct source fields; app invokes pipeline | Pass |
| 2 | Common field normalization | `test_youth4work_job_normalizes_to_common_fields`, `test_remotive_job_normalizes_to_common_fields`, `test_external_ids_are_source_prefixed_without_double_prefixes` | Exact 14-field common shape; source-prefixed IDs (`youth4work_101`, `remotive_501`); exact location text preserved; tags mapped to skills | Pass |
| 3 | Remotive India eligibility | `test_remote_india_eligible_locations_are_accepted`, `test_remotive_location_validation_rejects_worldwide_and_missing` | "India", "Remote - India", "India only", "Pune, India" eligible; India-located Remotive job saved | Pass |
| 4 | Worldwide and missing-location rejection | `test_remote_worldwide_is_rejected_and_flagged_for_review`, `test_missing_or_blank_location_is_never_eligible`, `test_remotive_location_validation_rejects_worldwide_and_missing` | Worldwide/missing rejected; Worldwide/ambiguous flagged `review_required=True`; 2 rejected, 1 review count in pipeline test | Pass |
| 5 | Local city eligibility | `test_local_target_cities_are_eligible`, `test_local_non_target_cities_are_rejected`, `test_india_marker_uses_word_boundaries` | Nagpur, Pune, Hyderabad eligible; Mumbai/Bengaluru/Delhi/"Puneet" rejected; word-boundary checks pass | Pass |
| 6 | Common matcher usage | `test_remotive_jobs_use_common_matcher_inputs_and_threshold`, `test_both_sources_are_integrated_normalized_and_saved`, `test_fetch_jobs_returns_candidates_without_scoring_or_location_filtering` | `calculate_match_score(title, description, skills)` called with Remotive title/HTML description/joined tags; returned 75 accepted as Good Match, 20 rejected; source no longer computes separate score | Pass |
| 7 | Duplicate detection | `test_duplicate_url_and_repeated_runs_update_instead_of_inserting`, `test_duplicate_by_normalized_url_across_sources`, `test_duplicate_by_conservative_company_title_location`, `test_matching_title_alone_is_not_a_duplicate`, `test_incomplete_triple_is_not_used_for_duplicate_matching`, `test_existing_external_id_is_update_and_repeat_in_run_is_duplicate` | URL/triple duplicates skipped; title-only and incomplete triple allowed as new; existing external ID updates; second run updates not insert | Pass |
| 8 | Dry-run without database writes | `test_dry_run_reports_candidates_without_initializing_or_writing`, `test_main_runs_unified_pipeline_with_dry_run_flag` | Database initialize/save mocked to fail if called; both not called; file bytes and mtime unchanged; existing row title/status unchanged; summary reported would-insert 1, would-update 1, writes none | Pass |
| 9 | Database insert versus update counts | `test_save_job_with_status_distinguishes_insert_and_update`, `test_duplicate_url_and_repeated_runs_update_instead_of_inserting` | New job -> `inserted`; repeated external ID -> `updated`; first pipeline run saved 1/updated 0; second ran saved 0/updated 1; row count stayed 1 | Pass |
| 10 | One source failure while other continues | `test_youth4work_failure_does_not_prevent_remotive`, `test_remotive_failure_does_not_prevent_youth4work` | Each failure recorded in `source_errors`; other source still fetched and saved 1 job; summary prints source error | Pass |
| 11 | Existing database compatibility | `test_existing_database_migration_and_status_are_preserved` | Legacy schema migrated with existing `initialize_database`; existing row updated in place; `status='applied'` and created record preserved; new second row inserted | Pass |

Additional Task 03 tests:
- `test_fetch_existing_jobs_is_read_only_and_does_not_create_database`: missing DB stays absent; existing DB bytes and mtime unchanged after read-only identity fetch.
- `test_url_normalization_removes_safe_variants`: host/`www`/default port/trailing slash/fragment/tracking params/query order canonicalization; invalid port/invalid URL returns empty key.
- `test_malformed_or_idless_jobs_raise_value_error`: malformed payloads skipped without crashing pipeline normalization.
- `test_main_defaults_to_normal_pipeline_mode`, `test_main_rejects_unknown_option`: app entry point defaults to save mode and rejects unknown options with exit code 2.
- `test_configure_logging_creates_rotating_log_file`: unchanged from Task 02.

## Task 03 Mocked Tests vs Live Dry-Run

Mocked verification (no network):
- 81 unit/integration tests passed; all source fetch calls in pipeline tests are mocked.
- Database tests use temporary SQLite files under `tempfile.TemporaryDirectory()` and patch `database.db.DATABASE_PATH`; no real database was touched.
- Live API calls, real DB saves, updates, duplicate skipping and source-failure isolation were not performed inside automated tests.

Live execution (actual network calls, read-only dry-run):
- Command: `.\venv\Scripts\python.exe app.py --dry-run`
- Exit code: 0
- Date: 2026-12-26
- Safety: `dry_run=True` skips `initialize_database()` and `save_job_with_status()`; only `fetch_existing_jobs()` reads SQLite in `mode=ro`. No `cleanup_jobs.py` and no normal `app.py` save run.
- Actual summary:

| Metric | Actual live result |
|---|---|
| Mode | DRY RUN (no database writes) |
| Fetched Youth4work | 14 unique jobs (3 cities x 9 queries; search_errors=0, detail_errors=0, location_mismatches=0) |
| Fetched Remotive | 11 unique jobs (5 search terms; search errors=0) |
| Normalized jobs | 25 |
| Location rejected | 11 (ambiguous remote for review: 7) |
| Low-match rejected | 14 |
| Duplicate candidates | 0 |
| Accepted candidates | 0 |
| New jobs saved | 0 |
| Existing jobs updated | 0 |
| Would insert / would update | 0 / 0 |
| Database writes | none (dry run) |
| Source errors | none |

Live observation detail:
- Youth4work: 14 unique jobs returned across Pune and Hyderabad; all 14 scored 0 with the strict common matcher and were rejected as low-match. Nagpur queries returned 0 results in this run.
- Remotive: 11 unique jobs returned; all 11 were location-rejected: 6 `Worldwide` plus 1 broad multi-region list flagged ambiguous for review (7 total), and 4 `USA` / `USA`-only timezone listings rejected as not India-eligible. No India-eligible Remotive job appeared in this dry run.
- Because accepted jobs = 0, the live run did not exercise insert/update persistence or duplicate skipping; those paths are verified by mocked/temp-DB tests only.

Database non-modification verification (read-only before and after live dry-run):
- `database/jobs.db` size: 40960 bytes
- mtime_ns: 1798274898368450200 (unchanged)
- SHA-256: `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4` (unchanged)
- Rows: 6; all existing statuses/categories/scores unchanged: `[(1, 0, 'Not Relevant', 'discovered'), ..., (6, 0, 'Not Relevant', 'discovered')]`

## Previous Task Verification (Historical)

Task 02.1 (2026-12-26, before Task 03):
- Mocked suite: 50 tests passed (`Ran 50 tests in 0.084s` - `OK`); compile exit 0.
- One controlled live smoke test via `scripts/live_source_smoke_test.py` exit 0: Youth4work Nagpur/Laravel/page 1 returned 0 jobs; Remotive PHP returned 12 jobs with 6 `Worldwide` and 0 India mentions; DB unchanged.
- Retry-After above `max_backoff` defers/aborts with `HTTPError` instead of retrying early; below/equal respected; ordinary failures use bounded exponential backoff. Covered by 20 HTTP client and 9 source tests still passing in the 81-test suite.

Task 02 (historical initial delivery, commit `20bd097`): 43 mocked tests passed; no live API calls.

Task 01 (historical): 20 matcher regression tests passed; backup created at `database/backups/jobs_20261226_141818.db`; id=6 Full Stack Manager recalculated from 70/Good Match to 0/Not Relevant; all 6 rows preserved. `cleanup_jobs.py` was not run in Task 02, Task 02.1, or Task 03.

## Not Executed in Task 03

- Normal live `app.py` run against real SQLite (no live saves/updates).
- `cleanup_jobs.py`.
- Automated tests with live network calls (none; tests mocked).
- Live acceptance of any job (dry-run accepted 0), so live duplicate/update paths not exercised.
- Dashboard verification; Greenhouse/Lever/Ashby and other Task 04-08 roadmap items; auto-apply; experience filtering implementation.
