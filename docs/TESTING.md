# TESTING REPORT

## Environment
OS: Windows  
Python: 3.15.3  
Virtual Environment: venv (`D:\PROJECT\jobhunt\venv`)  
Installed relevant packages: requests 2.34.2, beautifulsoup4 4.15.0

## Test Results (latest: Task 02.1, 2026-12-26)

| Test | Result | Notes |
|---|---|---|
| Full automated suite (mocked) | Passed - 50/50 | 2026-12-26, unittest discovery; no real network calls |
| Matcher regression suite | Passed - 20/20 | Unchanged from Task 01 |
| HTTP client tests | Passed - 20/20 | Mocked sessions; includes Retry-After below/equal/above `max_backoff` |
| Source reliability tests | Passed - 9/9 | Youth4work 5, Remotive 4; mocked, no network |
| Logging configuration test | Passed - 1/1 | Console and rotating file handler verified |
| Python compile check | Passed | 11 relevant modules including `scripts/live_source_smoke_test.py`; exit code 0 |
| Controlled live smoke test | Passed - exit code 0 | Actual Youth4work and Remotive network calls; read-only, no SQLite access |
| Database read-only verification | Passed | Before and after live smoke: same SHA-256, 6 rows, scores/categories unchanged |
| `app.py` live run | Not run | Out of scope |
| `cleanup_jobs.py` | Not run | Out of scope |
| Dashboard | Not verified | Still in development |

## Task 02.1 Automated Test Execution Record

Date: 2026-12-26  
Command: `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`  
Actual Result: `Ran 50 tests in 0.084s` - `OK`  
Exit code: 0  
Pass/Fail: Pass

Compile check command: `.\venv\Scripts\python.exe -m py_compile app.py cleanup_jobs.py config.py logging_config.py sources\http_client.py sources\youth4work.py sources\remotive.py scripts\live_source_smoke_test.py tests\test_http_client.py tests\test_sources.py tests\test_logging_config.py tests\test_job_matcher.py`  
Actual Result: exit code 0, no errors  
Pass/Fail: Pass

Test count breakdown: 20 matcher + 20 HTTP client + 9 source reliability + 1 logging = 50.

Change from Task 02 (43 tests): HTTP client 15 -> 20; source reliability 7 -> 9. The old `test_retry_after_is_bounded_by_max_backoff` (which asserted clamping to 5.0s) was removed and replaced by the below/equal/above `max_backoff` policy tests.

## Task 02.1 Retry-After Coverage and Actual Results

| Case | Test method(s) | Actual result | Result |
|---|---|---|---|
| Retry-After below `max_backoff` | `test_retry_after_below_max_backoff_is_respected` (Retry-After 4, max 10) | 2 calls; sleep called once with 4.0; success | Pass |
| Retry-After equal to `max_backoff` | `test_retry_after_equal_to_max_backoff_is_respected` (Retry-After 10, max 10) | 2 calls; sleep called once with 10.0; success | Pass |
| Retry-After above `max_backoff` (429) | `test_retry_after_above_max_backoff_defers_retry` (Retry-After 120, max 10) | 1 call; no sleep; `requests.HTTPError` raised; ERROR log contains "exceeds max_backoff", "retry deferred", "120.00" | Pass |
| Retry-After above `max_backoff` (503) | `test_retry_after_above_max_backoff_for_503_defers_retry` (Retry-After 11, max 10) | 1 call; no sleep; `requests.HTTPError` raised | Pass |
| Retry-After HTTP-date above `max_backoff` | `test_retry_after_http_date_above_max_backoff_defers_retry` (2099 date, max 10) | 1 call; no sleep; `requests.HTTPError` raised; deferral logged | Pass |
| Retry-After within limit (existing behavior) | `test_retry_after_header_is_respected` (4s) | 2 calls; sleep(4.0); success | Pass |
| Bounded exponential backoff preserved | `test_exponential_backoff_remains_bounded_without_retry_after` (base 8, max 10) | 3 calls; delays [8.0, 10.0]; success | Pass |
| Retry exhaustion delays unchanged | `test_max_retries_exhausted_raises`, `test_connection_errors_exhausted_raises` | 3 attempts, delays [1.0, 2.0], final error raised | Pass |
| Retry-After parser | `test_retry_after_parser_handles_seconds_and_invalid_values` | "2" -> 2.0; "0" -> 0.0; None/""/"not-a-date" -> None; 2099 HTTP-date > 10.0; 2015 HTTP-date -> 0.0 | Pass |
| Youth4work source safety | `test_retry_after_above_limit_is_not_retried_early` | 429 with Retry-After 120 on PHP: 1 call for PHP, no retry; Laravel requested next; recorded sleeps only [1.05, 1.05] rate-limit spacing; logs include "retry deferred" and "Search failure" | Pass |
| Remotive source safety | `test_retry_after_beyond_limit_does_not_retry_early_and_continues` | 429 with Retry-After 120 on PHP: 1 call for PHP, no sleep; Laravel requested next and valid job collected (id 501) | Pass |

## Task 02 Required Coverage (still in suite; Retry-After item updated for Task 02.1)

| # | Required test case | Test method(s) | Actual result (latest run) | Result |
|---|---|---|---|---|
| 1 | Successful HTTP request | `test_successful_request_returns_json`, `test_post_request_preserves_json_payload_and_timeout` | 200 response returned; timeout and JSON payload preserved | Pass |
| 2 | Connection timeout followed by success | `test_timeout_then_success_retries`, `test_connection_error_then_success_retries` | Retried after 1.0s and succeeded | Pass |
| 3 | HTTP 429 followed by success | `test_http_429_then_success_retries` | Retried after 1.0s and succeeded | Pass |
| 4 | HTTP 503 followed by success | `test_http_503_then_success_retries` | Retried after 1.0s and succeeded | Pass |
| 5 | HTTP 404 without retry | `test_permanent_client_errors_are_not_retried` | 400/401/403/404 each made 1 call, no sleep, raised HTTPError | Pass |
| 6 | Maximum retries exhausted | `test_max_retries_exhausted_raises`, `test_connection_errors_exhausted_raises` | 3 attempts, delays [1.0, 2.0], raised final error | Pass |
| 7 | Retry-After handling (policy updated in Task 02.1) | Below/equal/above `max_backoff` tests, `test_retry_after_http_date_above_max_backoff_defers_retry`, parser test | Within limit respected; above limit deferred with HTTPError and no retry; see table above | Pass |
| 8 | Invalid JSON response | `test_invalid_json_raises_and_logs`, `test_invalid_json_search_failure_continues_to_next_query`, `test_invalid_json_and_unexpected_structure_continue_to_next_term` | Logged error, raised ValueError, source continued next query/term | Pass |
| 9 | Unexpected API response structure | `test_unexpected_json_type_raises_and_logs`, `test_unexpected_search_structure_is_handled_safely`, `test_invalid_json_and_unexpected_structure_continue_to_next_term` | Non-dict JSON, non-list results/jobs and missing fields handled/logged safely | Pass |
| 10 | Youth4work search failure does not terminate all searches | `test_search_failure_does_not_terminate_all_searches` | First query retried 3x on 503 then continued to next query and collected job | Pass |
| 11 | Youth4work detail failure does not terminate all jobs | `test_detail_failure_does_not_terminate_all_jobs` | Job 1 detail 404 logged; job 2 collected successfully | Pass |
| 12 | Remotive failure for one search term does not terminate other terms | `test_failure_for_one_term_does_not_terminate_other_terms` | First term exhausted 503 retries; second term returned job | Pass |

Additional tests in the current suite:
- Rate-limit spacing in `test_search_failure_does_not_terminate_all_searches` and `test_retry_after_above_limit_is_not_retried_early`: recorded sleeps are >= `REQUEST_DELAY` (1.05s).
- `test_location_eligibility_and_scoring_logic_unchanged`: Remotive location eligibility and scoring sample (Laravel job score 90) unchanged.
- `test_configure_logging_creates_rotating_log_file`: nested log directory auto-created; RotatingFileHandler configured with maxBytes/backupCount; INFO record contains timestamp/level/logger/message; repeated configure without force does not duplicate handlers.
- `test_invalid_max_attempts_is_rejected`: max_attempts=0 raises ValueError.

## Task 02 Historical Execution Record (initial delivery, commit 20bd097)

- Date: 2026-12-26
- Command: `.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v`
- Actual Result at that time: `Ran 43 tests in 0.073s` - `OK` (20 matcher + 15 HTTP client + 7 source + 1 logging)
- That record is superseded by the Task 02.1 run above (50 tests). No live API calls were made in Task 02.
- Default logging smoke check (Task 02 historical): `logs/jobhunt.log` created at `D:\PROJECT\jobhunt\logs\jobhunt.log` with timestamped INFO record `2026-12-26 14:29:00 | INFO | jobhunt.smoke | default logging smoke test`.

## Task 02.1 Controlled Live API Smoke Test (Actual Network Calls)

Script: `scripts/live_source_smoke_test.py` (new)  
Command: `.\venv\Scripts\python.exe scripts\live_source_smoke_test.py`  
Exit code: 0  
Pass/Fail: Pass

First invocation note: the first run failed before making any network call with `ModuleNotFoundError: No module named 'logging_config'`, because the script is under `scripts/` and the project root was not on `sys.path`. The script was updated to add the project root to `sys.path`; the rerun succeeded with the results below. No live data was affected by the failed import.

Safety scope actually executed:
- Did not import or call `app.py`.
- Did not import the database module and did not open or write SQLite.
- Did not run `cleanup_jobs.py`.
- Youth4work: city `Nagpur`, query `Laravel`, page `1` only, at most 2 job-detail requests (0 needed).
- Remotive: one search term `PHP` only.
- No full job descriptions were printed; only titles, locations, response keys and structural fields were reported.

### Live Youth4work Results

| Item | Actual result |
|---|---|
| Endpoint | `https://mcp.youth4work.com/api/v1/public/tools/search_jobs` |
| Payload | `{'query': 'Laravel', 'city': 'Nagpur', 'type': 'full-time', 'page': 1}` |
| HTTP success | True |
| Top-level keys | `['browseAll', 'hasMore', 'page', 'pageSize', 'query', 'results', 'tip']` |
| `hasMore` | False |
| Response structure valid | True (`results` is a list) |
| Jobs returned | 0 |
| Job titles / locations | None (no results) |
| Detail requests | 0 planned (limit 2; no jobs returned) |
| Retry/HTTP error logs captured | None observed |
| Smoke result | PASS for HTTP + structure; live detail-fetch path NOT exercised |

### Live Remotive Results

| Item | Actual result |
|---|---|
| Endpoint | `https://remotive.com/api/remote-jobs` |
| Query params | `{'search': 'PHP'}` |
| HTTP success | True |
| Top-level keys | `['0-legal-notice', '00-warning', 'job-count', 'jobs', 'total-job-count']` |
| Response structure valid | True (`jobs` is a list) |
| Jobs returned | 12 (12 dict entries, 0 malformed) |
| Sample job keys | `candidate_required_location`, `category`, `company_logo`, `company_logo_url`, `company_name`, `description`, `id`, `job_type`, `publication_date`, `salary`, `tags`, `title`, `url` |
| Retry/HTTP error logs captured | None observed |
| Smoke result | PASS for HTTP + structure |

Returned job titles (all 12, as reported by the script):
1. Senior React Full-stack Developer
2. Relentlessly Curious Payments Operations Specialist
3. Tech Lead Full-Stack Rails Engineer
4. Remote Office Assistant
5. Customer Service Representative
6. Inside Sales Contractor
7. Tier III Service Desk Engineer
8. US Remote Patient Care Advocate (Customer Service)
9. Freelance Writer
10. Freelance Copywriter
11. Full-Stack Developer
12. WordPress Theme & Plugin Developer

`candidate_required_location` values (all 12 returned jobs):

| Location value | Count |
|---|---|
| Worldwide | 6 |
| USA | 3 |
| Americas, LATAM, Canada, USA timezones | 1 |
| USA, Canada, South Africa, Morocco, Europe, APAC, Latin America (LATAM), Western Asia (Middle East) | 1 |
| USA, Canada, USA timezones | 1 |

Summary: India mentions = 0, Worldwide mentions = 6, missing/blank = 0.

Observation: no returned Remotive listing mentioned India, while 6 of 12 listed "Worldwide". The existing `location_eligible` logic treats "Worldwide" as eligible; actual India eligibility of those listings was not established by this smoke test and is recorded as a remaining risk. Many returned titles are not PHP-specific. No scoring or location logic was changed in Task 02.1.

### Database Non-Modification Verification

Read-only checks run before and after the live smoke test:
- `database/jobs.db` size: 40960 bytes
- mtime_ns: 1798274898368450200 (same before and after)
- SHA-256: `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4` (same before and after)
- Rows: 6
- Scores: `[(1, 0, 'Not Relevant'), (2, 0, 'Not Relevant'), (3, 0, 'Not Relevant'), (4, 0, 'Not Relevant'), (5, 0, 'Not Relevant'), (6, 0, 'Not Relevant')]`

The smoke script contains no database imports or connections; verification was done separately with read-only queries. Result: no database modifications.

## Task 01 Matcher Regression Summary (Still Passing)

| # | Test case | Actual result | Result |
|---|---|---|---|
| 1 | PHP Laravel Developer (PHP, Laravel, MySQL) | Score 100, Strong Match | Pass |
| 2 | Mid-Level Laravel Developer (MySQL, REST API) | Score 85, Strong Match | Pass |
| 3 | React Developer (React, JavaScript) | Score 75, Good Match | Pass |
| 4 | Next.js Developer (Next.js, JavaScript) | Score 75, Good Match | Pass |
| 5 | Node.js Backend Developer (Node.js, MySQL) | Score 75, Good Match | Pass |
| 6 | Node.js + Express.js Developer (Node.js, Express.js, REST API) | Score 90, Strong Match | Pass |
| 7 | Java-only roles | Score 0, Not Relevant | Pass |
| 8 | QA/testing roles | Score 0, Not Relevant | Pass |
| 9 | WordPress-only developer | Score 0, Not Relevant | Pass |
| 10 | Sales Executive | Score 0, Not Relevant | Pass |
| 11 | Technical Support Engineer | Score 0, Not Relevant | Pass |
| 12 | Management/leadership roles | Score 0, Not Relevant | Pass |
| 13 | Empty title and description | Score 0, safely handled | Pass |
| 14 | Missing skills | Laravel 75, React 70; safely handled | Pass |
| 15 | Technology aliases | Normalized; alias titles score 70 | Pass |
| 16 | Single PHP/Laravel roles | Score 75 each | Pass |
| 17 | Generic developer titles without target tech | Score 0, Not Relevant | Pass |
| 18 | Full-stack role with unrelated description tech | Score 100, Strong Match | Pass |
| 19 | Senior Web Developer with unrelated skills | Score 0, Not Relevant | Pass |
| 20 | Laravel Developer (Qatar) keyword boundary | Score 100, Strong Match | Pass |

## Task 01 Database Recalculation Record (Historical)

- Backup created: `database/backups/jobs_20261226_141818.db`
- 6 rows preserved; id=6 Full Stack Manager updated from 70/Good Match to 0/Not Relevant.
- `cleanup_jobs.py` was NOT executed during Task 02 or Task 02.1.

## Not Executed in Task 02.1

- `app.py` (not run against the database).
- `cleanup_jobs.py` (explicitly out of scope).
- Full Youth4work or Remotive fetch loops across all cities/queries/terms.
- Youth4work job-detail calls live (0 search results in the scoped smoke test).
- Dashboard verification.
- Any live database-touching command; no database write commands exist in this task.

Only the commands/tests recorded above were executed.
