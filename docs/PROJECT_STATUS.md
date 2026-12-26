# PROJECT STATUS

Last Updated: 2026-12-26

## Overall Status
Project Stage: Initial Development

## Implemented Components

| Component | Status | Notes |
|---|---|---|
| SQLite database | Implemented | Migration-safe schema |
| Youth4work API | Implemented | Search and job details |
| Job matcher | Implemented | Skill and title-based scoring |
| Job storage | Implemented | External ID-based upsert |
| Remotive API | Partially Implemented | Remote-only source |
| Greenhouse API | Planned | Requires company board identifiers |
| Lever API | Planned | Requires company board identifiers |
| Dashboard | In Development | Verify current implementation |
| Automatic applications | Not Implemented | Requires separate design |

## Known Issues

1. app.py passes description and skills together as the second matcher argument.
   The matcher accepts skills as its third argument.
2. cleanup_jobs.py has the same argument issue.
3. config.py has a duplicate CITIES declaration.
4. MINIMUM_MATCH_SCORE is configured as 70, but app.py previously used a hardcoded threshold of 40.
5. requirements.txt needs its actual dependencies declared.
6. Java-specific role filtering needs stronger classification.
7. API retry and backoff handling needs improvement.

## Current Priority

Priority 1: Fix matcher integration.

Priority 2: Make score threshold consistent across the application.

Priority 3: Add automated matcher tests.

Priority 4: Verify database results.

Priority 5: Improve API reliability.

Priority 6: Continue dashboard development.

## Important
Do not mark an issue as fixed until the updated code has been tested.