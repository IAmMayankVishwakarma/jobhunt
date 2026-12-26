# CHANGELOG

## 2026-12-26 - Task 02: API Reliability and Error Logging

Added:
- `sources/http_client.py`: reusable HTTP helper with configurable max attempts, bounded exponential backoff, Retry-After handling, retry of 429/500/502/503/504 and connection/timeout errors, permanent client-error pass-through, JSON parsing and response type validation.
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
- Large Retry-After values are capped by max_backoff (bounded retry delays).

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