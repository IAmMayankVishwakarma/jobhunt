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
- [x] Prevent duplicate jobs across sources.
- [x] Normalize locations consistently.
- [x] Review Remotive "Worldwide" listings for actual India eligibility.
- [ ] Improve experience filtering.

Task 02 verification (2026-12-26): 23 new mocked tests passed; full suite 43 tests passed; no live API calls and no database changes were made.

Task 02.1 verification (2026-12-26): Retry-After policy corrected (values above `max_backoff` now defer the retry and raise `HTTPError` instead of retrying early); full mocked suite 50 tests passed (net +7 vs Task 02); one controlled live smoke test executed (exit code 0) with no database changes. Live observations: Youth4work Nagpur/Laravel/page 1 returned HTTP success with valid structure and 0 jobs (no live detail calls); Remotive PHP returned HTTP success with valid structure and 12 jobs, including 6 "Worldwide" locations whose India eligibility is not established. No scoring, threshold, endpoint or schema changes.

Task 03 verification (2026-12-26): Unified ingestion pipeline integrates Youth4work + Remotive, normalizes to common fields, enforces Nagpur/Pune/Hyderabad on-site and explicit-India remote location rules, rejects/flags ambiguous remote (including Worldwide) and missing locations, uses only `engine/job_matcher.py` with threshold 70, prevents duplicates via normalized URL or conservative company+title+location, adds insert/update status tracking and safe dry-run. Full mocked suite 81 tests passed (31 new); compile exit 0. One controlled live `app.py --dry-run` executed (exit 0, read-only, no DB writes): fetched Youth4work 14 + Remotive 11 = 25 normalized; location rejected 11 (7 ambiguous review); low-match rejected 14; duplicate 0; accepted 0; saved 0; updated 0; source errors none; `database/jobs.db` unchanged (same SHA-256, 6 rows). No schema migration. Task 03 committed and pushed in `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183` ("task completed"), matching `origin/main`. Known issue: 25 fetched but 0 accepted; actual job relevance and source coverage need further investigation. Awaiting PM review.

## Next Roadmap (Task 04-08; not started)

- [ ] **Task 04:** Company careers pages and ATS integrations (Greenhouse, Lever, Ashby).
- [ ] **Task 05:** Indeed, Naukri and Hirect integration feasibility and supported connectors.
- [ ] **Task 06:** Dashboard.
- [ ] **Task 07:** Resume/profile and application tracking.
- [ ] **Task 08:** Assisted application automation with user approval before final submission.

### Task 06 Dashboard details (when assigned)
- [ ] Review current dashboard implementation.
- [ ] Add job search and filtering.
- [ ] Add match score display.
- [ ] Add source and application links.
- [ ] Add application status tracking.

### Future items beyond the Task 04-08 roadmap
- [ ] Add scheduled job searches.
- [ ] Add notifications.
- [ ] Generate job-search reports.

## Known Issue
Task 03 live dry-run fetched 25 jobs (Youth4work 14 + Remotive 11) but accepted 0. Actual job relevance and source coverage need further investigation before/alongside the next roadmap work; this is separate from the documented mocked/temp-DB verification.

## Completion Rule
A task is complete only after code changes and verification.
