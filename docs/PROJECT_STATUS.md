# PROJECT STATUS

Last Updated: 2026-12-26

## Overall Status
Project Stage: Initial Development — Task 01 (Matching Engine Stabilization) completed and verified.

## Implemented Components

| Component | Status | Notes |
|---|---|---|
| SQLite database | Implemented | Migration-safe schema; 6 existing jobs preserved after score recalculation |
| Youth4work API | Implemented | Search and job details; not changed in Task 01 |
| Job matcher | Implemented | Title + skills scoring, normalized aliases, safe keyword boundaries, role exclusions; 20 unit tests passing |
| Job storage | Implemented | External ID-based upsert |
| Remotive API | Partially Implemented | Source module exists but is not wired into app.py |
| Greenhouse API | Planned | Requires company board identifiers |
| Lever API | Planned | Requires company board identifiers |
| Dashboard | In Development | Not implemented/verified yet |
| Automatic applications | Not Implemented | Requires separate design |

## Completed in Task 01

1. Fixed matcher argument integration in app.py: title, description and skills are passed separately.
2. Fixed matcher argument integration in cleanup_jobs.py: title, description and skills are passed separately.
3. Removed the duplicate CITIES declaration in config.py.
4. Replaced hardcoded threshold 40 in app.py and cleanup_jobs.py with config.MINIMUM_MATCH_SCORE (70).
5. Reworked matcher scoring so single-technology PHP, Laravel, React, Next.js, Node.js and Express.js developer roles reach the 70 threshold, while PHP/Laravel receive the highest weight.
6. Added boundary-safe title exclusions for Java-only roles, QA/testing, WordPress-only roles, sales, customer/technical support, management/leadership, data analyst and infrastructure-only roles.
7. Added alias normalization for ReactJS, NodeJS, ExpressJS, NextJS and related variants.
8. Added requirements.txt declarations for requests and beautifulsoup4.
9. Added automated regression tests: tests/test_job_matcher.py (20 tests, all passing).
10. Recalculated existing DB scores after creating a verified backup; only id=6 (Full Stack Manager) changed from 70/Good Match to 0/Not Relevant.

## Known Issues / Remaining Work

1. API retry and exponential backoff handling is not implemented.
2. API error logging is basic; improvement is pending.
3. Dashboard is not implemented/verified.
4. Remotive source is not integrated into app.py; only Youth4work is currently wired in.
5. Greenhouse and Lever integrations are planned.
6. Matcher core technology evidence intentionally uses title and structured skills only, not the full job description; this avoids false positives but may miss jobs whose title/skills are empty while the description contains the stack.
7. Existing stored jobs currently contain 0 relevant jobs at threshold 70 after recalculation; new fetches need to be run after API reliability work.
8. Full network run of app.py was not executed in Task 01; source integrations were intentionally left untouched.

## Current Priority

Priority 1: API retry/backoff and improved error logging.

Priority 2: Continue dashboard development.

Priority 3: Re-run job fetch/matching against live sources and verify database results.

Priority 4: Explore additional job sources and application automation within legal/technical limits.

## Important
Do not mark an issue as fixed until the updated code has been tested.
