# CHANGELOG

## 2026-12-26 — Task 01: Matching Engine Stabilization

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