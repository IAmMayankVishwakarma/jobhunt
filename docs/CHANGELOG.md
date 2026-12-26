# CHANGELOG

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