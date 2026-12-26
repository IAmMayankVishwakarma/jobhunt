# DEVELOPMENT TASKS

## P0 — Critical

- [x] Fix matcher function argument integration in app.py.
- [x] Fix matcher function argument integration in cleanup_jobs.py.
- [x] Use MINIMUM_MATCH_SCORE consistently.
- [x] Add automated matcher tests.
- [x] Verify irrelevant jobs are rejected.

Task 01 verification (2026-12-26): 20 matcher unit tests passed; database backup and score recalculation completed.

## P1 - Job Search Reliability

- [x] Add API retry and exponential backoff.
- [x] Improve API error logging.
- [ ] Prevent duplicate jobs across sources.
- [ ] Normalize locations consistently.
- [ ] Review Remotive "Worldwide" listings for actual India eligibility.
- [ ] Improve experience filtering.

Task 02 verification (2026-12-26): 23 new mocked tests passed; full suite 43 tests passed; no live API calls and no database changes were made.

Task 02.1 verification (2026-12-26): Retry-After policy corrected (values above `max_backoff` now defer the retry and raise `HTTPError` instead of retrying early); full mocked suite 50 tests passed (net +7 vs Task 02); one controlled live smoke test executed (exit code 0) with no database changes. Live observations: Youth4work Nagpur/Laravel/page 1 returned HTTP success with valid structure and 0 jobs (no live detail calls); Remotive PHP returned HTTP success with valid structure and 12 jobs, including 6 "Worldwide" locations whose India eligibility is not established. No scoring, threshold, endpoint or schema changes.

## P2 — Dashboard

- [ ] Review current dashboard implementation.
- [ ] Add job search and filtering.
- [ ] Add match score display.
- [ ] Add source and application links.
- [ ] Add application status tracking.

## P3 — Future Features

- [ ] Add more job sources.
- [ ] Add scheduled job searches.
- [ ] Add notifications.
- [ ] Explore supported application automation.
- [ ] Generate job-search reports.

## Completion Rule
A task is complete only after code changes and verification.