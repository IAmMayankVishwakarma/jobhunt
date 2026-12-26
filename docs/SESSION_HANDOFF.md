# SESSION HANDOFF

Last Updated: 2026-12-26 (Task 04.1)

## Current Objective
Task 04.1: Apply URL Persistence + Documentation Correction - implemented and verified locally with mocked tests, compile check and a controlled read-only live diagnostic dry-run. **Status: UNCOMMITTED; awaiting Product Manager review before any commit/push or further work.**

Latest committed task: Task 04 (Company Career Pages + ATS Integrations) committed and pushed in `753ec71`. Next development task after PM approval: Task 05 - Indeed, Naukri and Hirect integration feasibility and supported connectors (not started).

## Git Status (actual, verified 2026-12-26)

- Branch: `main`
- Latest commit (HEAD): `753ec71b620816573793d0eb21363d86d9153855` ("task 4 completed", authored 2026-12-26T19:45:12+05:30)
- Task 04 is committed and pushed; `git rev-list --left-right --count origin/main...HEAD` returned `0 0` (HEAD matches `origin/main`).
- The working tree was clean at the beginning of Task 04.1.
- Task 04.1 changes are **not committed and not pushed**. No commit or push was performed.
- Working tree at end of Task 04.1 (`git status --short --untracked-files=all`):
  - Modified: `database/db.py`, `engine/job_normalization.py`, `tests/test_ats_pipeline.py`, `tests/test_database.py`, `tests/test_job_normalization.py`, `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/ARCHITECTURE.md`, `docs/TESTING.md`
  - No new repository files were created in Task 04.1. `sources/ashby.py`, `tests/test_ats_sources.py`, `tests/test_ats_pipeline.py` were created in Task 04 and are already committed in `753ec71`.
  - The live diagnostic harness temporary script/output live under `%TEMP%`, outside the repository.

## Completed in Task 04.1 (uncommitted, awaiting Product Manager review)

1. **Normalization (`engine/job_normalization.py`)**:
   - `COMMON_JOB_FIELDS` now has 15 fields in fixed order: `external_id, title, company, location, description, skills, job_url, apply_url, source, experience_required, employment_type, salary, salary_min, salary_max, is_remote`.
   - Extracts `apply_url` (or `applyUrl`) from raw payloads and preserves it for Greenhouse, Lever and Ashby.
   - No fallback to `job_url` is added; Youth4work/Remotive or any source without a separate apply URL gets `""` unless its payload actually provides one. No application URLs are fabricated.
   - Existing 14 common fields, source-prefixed IDs, location preservation, salary/remote mapping and Youth4work/Remotive behavior are preserved.

2. **Storage schema/migration (`database/db.py`)**:
   - Fresh `jobs` table definition includes `apply_url TEXT DEFAULT ''` after `job_url`.
   - `initialize_database()` adds `"apply_url": "TEXT DEFAULT ''"` to the migration map, checks `PRAGMA table_info(jobs)`, and runs `ALTER TABLE jobs ADD COLUMN apply_url TEXT DEFAULT ''` only when missing. Existing rows get empty-string backfill; existing IDs, fields, rows and application statuses are preserved.
   - `save_job_with_status()` insert column list/placeholders/parameters include `apply_url`, and `ON CONFLICT(external_id) DO UPDATE SET` includes `apply_url = excluded.apply_url`. `status` is intentionally not updated, so repeated ingestion updates the apply URL without resetting status.
   - No deletion/reset logic added. Real `database/jobs.db` remains unchanged and pre-migration (no `apply_url` column, no `companies` table); migration is verified on temporary SQLite only and will run on the next normal save-mode startup.

3. **Tests**:
   - `tests/test_job_normalization.py` (+1, now 7): all three ATS providers preserve apply_url; Youth4work/Remotive without apply URL yield empty; payloads omitting apply_url produce `""` without fabrication.
   - `tests/test_database.py` (+1, now 8): apply_url persisted on insert; repeated save updates apply_url while preserving `status='applied'`; legacy DB without `apply_url` migrates with empty backfill and preserves existing row/status.
   - `tests/test_ats_pipeline.py` (still 11 tests): all-provider integration asserts inserted apply_url for Greenhouse/Lever/Ashby; existing repeated-ingestion test now asserts apply_url changes from v1 to v2 and `status='applied'` remains.
   - Existing Youth4work/Remotive, dry-run no-write and registry tests all pass; no automated tests make live network calls.
   - Full mocked suite: **114 tests pass** (`Ran 114 tests in 2.803s`, `OK`, exit 0). Compile check (28 files): exit 0.

4. **Rejected-job diagnostics (controlled read-only live dry-run, 2026-12-26)**:
   - Harness ran `pipeline.run_ingestion(dry_run=True)` with Youth4work/Remotive.fetch_jobs stubbed to `[]`, actual APIs for one verified board per provider, and `initialize_database`/`save_job_with_status`/`update_company_fetch_status` patched to raise if called. Real DB accessed read-only.
   - Fetched/normalized: Groww/Greenhouse 8, Meesho/Lever 63, Supabase/Ashby 77 = 148; invalid 0.
   - Rejection counts grouped by exact location reason:
     | Reason | Count | Review required |
     |---|---|---|
     | `ambiguous_remote_location` | 77 | true |
     | `outside_target_locations` | 69 | false |
     | **Total location-rejected** | **146** | 77 review required |
   - Eligible location: 2.
   - Low-match rejected: 2 (score 0, `Not Relevant`, threshold remains 70):
     | Title | Company / provider | Location | is_remote | Location reason | Score |
     |---|---|---|---|---|---|
     | Cluster Head - Security & Investigation | Meesho / Lever | Hyderabad, Telangana | false | `target_city` | 0 |
     | Cluster Head- Last Mile | Meesho / Lever | Delhi, Delhi; Bangalore, Karnataka; Mumbai, Maharashtra; Ahmedabad, Gujarat; Ranchi, Jharkhand; Pune, Maharashtra; Agra, Uttar Pradesh; Varanasi, Uttar Pradesh | false | `target_city` | 0 |
   - Sample rejected jobs (5 per reason):
     - `ambiguous_remote_location` (all Supabase/Ashby, `is_remote=true`, `review_required=true`):
       - Head of Ecosystem - `Remote, AMER` - `ashby_supabase_a0b46de3-5617-41cc-8623-2be9b6fd6b49`
       - Senior Accountant - `Remote, AMER` - `ashby_supabase_a6fc3980-3f96-4df9-a1b4-d7ed0e1ff7c4`
       - AI Platform Engineer - `Remote, Global` - `ashby_supabase_3b5d54ca-741b-45ac-bd3f-31605a0d3541`
       - Customer Solution Architect (AMER) - `Remote, AMER` - `ashby_supabase_d5573afa-636c-4219-832f-386f498243bf`
       - Support Engineer (EMEA) - `Remote, EMEA` - `ashby_supabase_c01f7436-1fdd-4a3e-8b96-8cadc33b006e`
     - `outside_target_locations` (all Groww/Greenhouse, `is_remote=false`, `review_required=false`):
       - Assistant Manager - Internal Audit - `Bengaluru-VTP, India` - `greenhouse_4970739101`
       - Associate - Enterprise Risk Management - `Bengaluru, India` - `greenhouse_5079986101`
       - Finance Content Creator - `Bengaluru, India` - `greenhouse_5000706101`
       - Manager - NBFC Compliance - `Bengaluru, India` - `greenhouse_5059901101`
       - Portfolio Specialist - Wealth - `Bengaluru-VTP, India` - `greenhouse_4714065101`
   - Overall result: duplicate candidates 0; accepted 0; new jobs saved 0; existing updated 0; would insert/update 0/0; source errors none; all 3 company fetches `ok`. Rejected jobs were not written to SQLite.
   - Real DB read-only verification before/after: size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`, tables `jobs` + `sqlite_sequence`, 6 rows unchanged. `db_unchanged: true`.

5. **Documentation**:
   - Updated `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md` with actual repository state (`main`, latest commit `753ec71`, Task 04 committed/pushed, clean tree at start, Task 04.1 current and uncommitted).
   - Also synchronized `docs/ARCHITECTURE.md` and `docs/TESTING.md` for `apply_url`/15 fields/114 tests so documentation stays consistent with implemented code.

## Prior Task 04 Summary (committed and pushed in 753ec71)

- Added migration-safe `companies` registry in `database/db.py` with verified seeds (Groww/greenhouse/`groww`, Meesho/lever/`meesho`, Supabase/ashby/`supabase`), evidence stored, `INSERT OR IGNORE` preservation, add/update/disable/list/fetch-status functions, read-only seed fallback for dry-run before migration.
- Implemented/created ATS connectors `sources/greenhouse.py`, `sources/lever.py`, `sources/ashby.py` using shared `http_client`; public listings only, pagination for Lever, malformed/public filtering, provider/company/board logs.
- Extended pipeline/normalization for ATS registry boards with per-company/provider/source isolation, one fetch per board per run, company reporting, save-mode status updates and read-only dry-run.
- Added Task 04 tests (`tests/test_ats_sources.py` 14, `tests/test_ats_pipeline.py` 11, extensions to database/normalization tests) -> Task 04 suite 112 tests pass; controlled live smoke 148 fetched, 146 location-rejected, 2 low-match, 0 accepted, DB unchanged.
- Task 04 committed and pushed in `753ec71b620816573793d0eb21363d86d9153855` ("task 4 completed", 2026-12-26T19:45:12+05:30).

## Last Recorded Commands and Actual Results

Mocked suite (Task 04.1):
```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```
```text
Ran 114 tests in 2.803s
OK
```
Exit code 0. Breakdown: 20 matcher + 20 HTTP client + 9 sources + 1 logging + 8 location + 7 normalization + 6 deduplication + 8 database + 7 pipeline + 14 ATS sources + 11 ATS pipeline + 3 app = 114.

Compile check:
```powershell
.\venv\Scripts\python.exe -m py_compile app.py cleanup_jobs.py config.py logging_config.py database\db.py engine\job_matcher.py engine\location_eligibility.py engine\job_normalization.py engine\deduplication.py engine\pipeline.py sources\http_client.py sources\youth4work.py sources\remotive.py sources\greenhouse.py sources\lever.py sources\ashby.py tests\test_http_client.py tests\test_sources.py tests\test_ats_sources.py tests\test_logging_config.py tests\test_job_matcher.py tests\test_location_eligibility.py tests\test_job_normalization.py tests\test_deduplication.py tests\test_database.py tests\test_pipeline.py tests\test_ats_pipeline.py tests\test_app.py
```
Exit code 0, no errors (28 files).

Controlled read-only live diagnostic dry-run (2026-12-26):
```text
Fetched by source: Youth4work 0 (stubbed), Remotive 0 (stubbed), Greenhouse 8, Lever 63, Ashby 77
Normalized jobs: 148
Invalid jobs: 0
Location rejected: 146
  ambiguous_remote_location: 77 (review required: true)
  outside_target_locations: 69 (review required: false)
Eligible location: 2
Low-match rejected: 2 (scores 0, 0)
Duplicate candidates: 0
Accepted candidates: 0
New jobs saved: 0
Existing jobs updated: 0
Would insert: 0
Would update: 0
Source errors: none
Company boards: Groww (greenhouse:groww) 8 ok; Meesho (lever:meesho) 63 ok; Supabase (ashby:supabase) 77 ok
Database writes: none; db_unchanged: true
```

Git verification: branch `main`; HEAD `753ec71b620816573793d0eb21363d86d9153855`; `git rev-list --left-right --count origin/main...HEAD` -> `0 0`; Task 04 committed/pushed; Task 04.1 modifications listed above are uncommitted.

## Prior Completed Work (committed history)
- Task 01: matcher argument fixes, alias normalization, role exclusions, threshold 70, 20 matcher tests, DB backup/recalculation.
- Task 02 (commit `20bd097`): shared HTTP helper with bounded retry/backoff, source migration to helper, centralized rotating logging, 43 mocked tests.
- Task 02.1 (commit `7c67026`): Retry-After above `max_backoff` defers/aborts with `HTTPError`; 50 mocked tests; controlled read-only smoke test; stale Git docs corrected.
- Task 03 (commit `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183`, docs sync `0518cb3f`): unified ingestion pipeline, normalization, location validation, single common matcher, deduplication, insert/update DB reporting, safe dry-run, 81 mocked tests passing, one controlled live dry-run (25 fetched, accepted 0), DB unchanged.
- Task 04 (commit `753ec71b620816573793d0eb21363d86d9153855`): company registry + verified seeds, Greenhouse/Lever/Ashby connectors, ATS pipeline integration, 112 mocked tests, controlled live read-only smoke (148 fetched, 0 accepted), DB unchanged.

## Current Problem / Remaining Risks
- **Known live relevance/coverage issue:** Task 04.1 diagnostic live dry-run fetched 148 jobs and accepted 0: `ambiguous_remote_location` 77 (all review required), `outside_target_locations` 69, and 2 eligible-location jobs scored 0 (`Not Relevant`, below threshold 70). Task 03/04 also accepted 0. Current location rules (Nagpur/Pune/Hyderabad on-site or explicit India remote) and strict matcher/threshold 70 yield no accepted jobs from these sources so far. Needs Product Manager-guided investigation; threshold/location rules were intentionally not changed.
- Live Task 04.1 diagnostic did not exercise real insert/update/apply_url persistence/registry-timestamp writes because accepted = 0. Mocked/temp-SQLite tests cover apply_url persistence/update, status preservation, migration, duplicate detection and registry writes. No live save run executed.
- Real DB remains on pre-migration schema (no `apply_url` column, no `companies` table); next normal save run `initialize_database()` will add `apply_url` (empty backfill) and create/seed `companies`. No normal `app.py` save run and no `cleanup_jobs.py` executed.
- ATS raw `skills` are generally empty; ATS-specific fields (department/team/workplace/timestamps) are not persisted; only the 15 common fields (including `apply_url`) are stored in `jobs`. Lever pagination capped at 20 pages × 50. Only 3 verified boards seeded; no discovery automation.
- For Greenhouse/Lever/Ashby, connectors use the provider payload's explicit apply URL when present and fall back to the source-provided job URL otherwise; normalization does not add any further fallback and never constructs/fabricates URLs. Youth4work/Remotive normalize to empty apply_url on their current payloads.
- Experience filtering (P1) remains open. Dashboard, Indeed/Naukri/Hirect, resume/profile and assisted automation are not implemented.
- Task 04.1 changes uncommitted; awaiting PM review. Existing 6 DB jobs remain all score 0 / Not Relevant / discovered.

## Next Exact Step
Wait for Product Manager review of Task 04.1 and approval to commit/push. **Do not commit or push without explicit approval. Do not start Task 05 or normal save-mode execution until instructed.** If PM requests fixes, address them before any commit.

## Do Not Repeat
- Do not commit or push Task 04.1 changes or docs without explicit Product Manager approval.
- Do not run normal live save mode against real SQLite, do not run `cleanup_jobs.py`, and do not delete/reset the database or registry records without approval. `--dry-run` is read-only and safe; a save-mode run will migrate `database/jobs.db` by adding `apply_url` and creating/seeding `companies`.
- Do not make live API calls inside automated tests; keep tests mocked.
- Do not alter matcher scoring/threshold 70, location eligibility rules, shared HTTP retry policy or existing source endpoints unless explicitly assigned.
- Do not fabricate apply URLs or default apply_url to job_url during normalization; preserve source-provided values or use empty.
- Do not invent board IDs/verification evidence or auto-discover companies; only verified official careers page + ATS board pairs may be seeded/added.
- Do not treat "Worldwide", missing locations or ambiguous remote locations as India-eligible; they must remain rejected/flagged for review.
- Do not start dashboard, Indeed/Naukri/Hirect, resume/profile or assisted auto-apply without assigned task instructions.
- Do not commit `database/jobs.db`, `database/backups/`, `logs/`, `venv/`, or `__pycache__/`.
