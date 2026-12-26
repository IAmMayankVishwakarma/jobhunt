# ARCHITECTURAL DECISIONS

## Decision 001: Local SQLite Database
Status: Accepted

Reason:
- Free
- No external database hosting
- Lightweight
- Suitable for initial development

## Decision 002: Strict City Filtering
Status: Accepted

Target cities:
- Nagpur
- Pune
- Hyderabad

Reason:
The job-search system should not store jobs from unrelated locations.

## Decision 003: Zero-Budget Development
Status: Accepted

Prefer:
- Free public APIs
- Open-source libraries
- Local processing
- Free hosting or deployment options where practical

Do not introduce paid services without discussing the cost first.

## Decision 004: Job Matching Must Be Explainable
Status: Accepted

The system should be able to explain why a job received its match score.

Avoid relying only on title similarity or arbitrary keyword counts.