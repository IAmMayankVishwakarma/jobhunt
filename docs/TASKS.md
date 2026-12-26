# DEVELOPMENT TASKS

## P0 — Critical

- [x] Fix matcher function argument integration in app.py.
- [x] Fix matcher function argument integration in cleanup_jobs.py.
- [x] Use MINIMUM_MATCH_SCORE consistently.
- [x] Add automated matcher tests.
- [x] Verify irrelevant jobs are rejected.

Task 01 verification (2026-12-26): 20 matcher unit tests passed; database backup and score recalculation completed.

## P1 — Job Search Reliability

- [ ] Add API retry and exponential backoff.
- [ ] Improve API error logging.
- [ ] Prevent duplicate jobs across sources.
- [ ] Normalize locations consistently.
- [ ] Improve experience filtering.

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