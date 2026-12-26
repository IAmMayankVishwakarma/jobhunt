# SESSION HANDOFF

Last Updated: 2026-12-26 (Task 04.3)

## Current Objective
Task 04.3: Correct Documentation After Task 04.2 Commit - documentation-only synchronization across the six documentation files. **Status: documentation corrections applied locally and uncommitted; awaiting Product Manager review before any commit/push or further work.**

Task 04.2 (Preserve Existing Apply URLs + Final Documentation Sync) was reviewed and approved by the Product Manager and is **committed and pushed in `3a5d096`**. Task 04.1 was committed and pushed in `d0be007`. Task 04 was committed and pushed in `753ec71`. Next roadmap item: Task 05 - Indeed, Naukri and Hirect integration feasibility and supported connectors is ready for planning; not implemented.

## Git Status (actual, verified 2026-12-26)

- Branch: `main`
- Latest commit (HEAD): `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` ("fix: preserve existing apply_url on ingestion and sync docs for task 04.2", authored 2026-12-26T20:19:02+05:30)
- Task 04.2 is committed and pushed in `3a5d096`; `git rev-list --left-right --count origin/main...HEAD` returned `0 0` (HEAD matches `origin/main`).
- The working tree was clean at the beginning of Task 04.3.
- Task 04.3 documentation corrections are **not committed and not pushed**. No commit or push was performed.
- Working tree after Task 04.3 documentation edits (`git status --short --untracked-files=all`):
  - Modified: `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/TESTING.md`, `docs/ARCHITECTURE.md`
  - No application code, test files, database files or other files were modified.
  - No new repository files were created in Task 04.3.

## Task 04.2 Changes (committed and pushed in 3a5d096)

1. **UPSERT preservation (`database/db.py`, `save_job_with_status()`)**:
   - Changed the `ON CONFLICT(external_id) DO UPDATE SET` expression from `apply_url = excluded.apply_url` to:
     ```sql
     apply_url = COALESCE(
         NULLIF(excluded.apply_url, ''),
         jobs.apply_url,
         ''
     )
     ```
   - Verified semantics:
     - Incoming `apply_url` non-empty -> `NULLIF` returns it -> stored value is updated.
     - Incoming `apply_url` empty `""` -> `NULLIF` returns `NULL` -> existing `jobs.apply_url` is preserved.
     - Incoming `apply_url` missing or `None` -> insert parameter `job.get("apply_url") or ""` supplies `""` -> existing `jobs.apply_url` is preserved.
     - Existing stored value unexpectedly `NULL` -> falls back to `''`.
     - New job without `apply_url` -> insert stores `""` from the parameter.
   - `status` is still excluded from the update clause, so status is never changed. No other job fields, location rules, matcher logic, threshold 70 or schema definitions were changed.
   - No connector, normalization, pipeline or app changes were needed.

2. **Regression test (`tests/test_database.py`)**:
   - Added `DatabaseInterfaceTests.test_repeated_saves_preserve_apply_url_when_incoming_is_empty_or_missing` (database tests grow 8 -> 9; total suite 114 -> 115).
   - Test sequence using temporary SQLite with patched `db.DATABASE_PATH`:
     1. Insert job `greenhouse_202` with `apply_url` v1 (`https://boards.test/apply-v1`).
     2. Set its status to `applied`.
     3. Save same external ID with `apply_url` v2 (`https://boards.test/apply-v2`); result `updated`.
     4. Save same external ID with `apply_url=""`; result `updated`; stored value still v2.
     5. Save same external ID with the `apply_url` key removed; result `updated`; stored value still v2.
     6. Assert stored `apply_url` is v2 and `status` is still `applied`.
     7. Insert a new job `greenhouse_203` without `apply_url`; assert stored `apply_url` is `""`.
   - Existing `test_save_job_persists_and_updates_apply_url_without_resetting_status` still passes (non-empty v1 -> v2 update and status preservation).

3. **Documentation (Task 04.2)**:
   - At implementation time updated `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/TESTING.md` with the then-current Git state: latest commit at that time `d0be007`, Task 04.1 committed/pushed there, Task 04.2 uncommitted/pending review. Task 04.2 was later approved by the Product Manager and committed and pushed in `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a`. Task 04.3 corrects the status references across the six documentation files (including `docs/ARCHITECTURE.md`).

## Last Recorded Commands and Actual Results (Task 04.2)

Mocked suite:
```powershell
.\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py" -v
```
```text
Ran 115 tests in 4.110s
OK
```
Exit code 0. New test line in output:
```text
test_repeated_saves_preserve_apply_url_when_incoming_is_empty_or_missing (test_database.DatabaseInterfaceTests.test_repeated_saves_preserve_apply_url_when_incoming_is_empty_or_missing) ... ok
```
Breakdown: 20 matcher + 20 HTTP client + 9 sources + 1 logging + 8 location + 7 normalization + 6 deduplication + 9 database + 7 pipeline + 14 ATS sources + 11 ATS pipeline + 3 app = 115.

Compile check:
```powershell
.\venv\Scripts\python.exe -m py_compile app.py cleanup_jobs.py config.py logging_config.py database\db.py engine\job_matcher.py engine\location_eligibility.py engine\job_normalization.py engine\deduplication.py engine\pipeline.py sources\http_client.py sources\youth4work.py sources\remotive.py sources\greenhouse.py sources\lever.py sources\ashby.py tests\test_http_client.py tests\test_sources.py tests\test_ats_sources.py tests\test_logging_config.py tests\test_job_matcher.py tests\test_location_eligibility.py tests\test_job_normalization.py tests\test_deduplication.py tests\test_database.py tests\test_pipeline.py tests\test_ats_pipeline.py tests\test_app.py
```
Exit code 0, no errors (28 files).

Git verification during Task 04.2 implementation: branch `main`; HEAD then was `d0be00759a317791351dc03955b2e33800caa4df`; Task 04.1 committed/pushed; Task 04.2 modifications were uncommitted at that time. After Product Manager review and approval, Task 04.2 was committed and pushed in `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` ("fix: preserve existing apply_url on ingestion and sync docs for task 04.2", 2026-12-26T20:19:02+05:30), which is the current HEAD matching `origin/main` (`0 0`).

Real database read-only check after code/test edits (and no writes from Task 04.2 work):
- `database/jobs.db` size 40960, mtime_ns 1798274898368450200, SHA-256 `1dcfea3bf05feb0aba2513e17b390220b83bd37d85727b25b45e7085cf286ef4`
- Tables: `jobs`, `sqlite_sequence`; 6 job rows, all `match_score=0`, `match_category='Not Relevant'`, `status='discovered'`
- No `apply_url` column and no `companies` table yet (normal save-mode migration has never run)

Not performed during Task 04.2 implementation: live network calls, normal save mode, `cleanup_jobs.py`, real DB migration or commit/push. The reviewed and approved Task 04.2 changes were later committed and pushed in `3a5d096`. No threshold/location-rule/status changes.

## Current Task 04.3 - Correct Documentation After Task 04.2 Commit (documentation-only; uncommitted)

- Marked Task 04.2 as committed and pushed in `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a` and removed all claims that Task 04.2 is uncommitted or awaiting Product Manager review.
- Updated latest-commit references to `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a`, preserved historical Task 04/04.1/04.2 records, technical details, test results and known limitations, and marked Task 05 (Indeed, Naukri, Hirect feasibility and supported connectors) as ready for planning but not implemented.
- Synchronized the same state across `docs/PROJECT_STATUS.md`, `docs/SESSION_HANDOFF.md`, `docs/TASKS.md`, `docs/CHANGELOG.md`, `docs/TESTING.md` and `docs/ARCHITECTURE.md` (including documenting the Task 04.2 `apply_url` UPSERT preservation semantics).
- No application code, test files, database files, matching/location rules, live network calls, ingestion or cleanup were changed/run in Task 04.3. No tests were executed in Task 04.3; the latest executed results remain Task 04.2's `Ran 115 tests in 4.110s` / `OK` (exit 0) and compile exit 0.
- Verification run for Task 04.3: documentation consistency review, `git diff --check`, `git status --short --branch --untracked-files=all`, `git diff` (documentation-only changes; no commit/push).

## Prior Task 04.1 Summary (committed and pushed in d0be007)

- `engine/job_normalization.py`: `COMMON_JOB_FIELDS` now 15 fields fixed order with `apply_url` after `job_url`; preserves source-provided `apply_url`/`applyUrl` for Greenhouse/Lever/Ashby; no fallback to `job_url` and no URL fabrication; sources without an apply URL normalize to `""`.
- `database/db.py`: fresh `jobs` schema and migration-safe `ALTER TABLE jobs ADD COLUMN apply_url TEXT DEFAULT ''` (checked via `PRAGMA table_info(jobs)`); existing rows/statuses preserved with empty backfill; insert/update SQL included `apply_url`; `status` excluded from update clause.
- Tests at Task 04.1: 114 mocked tests passed (`Ran 114 tests in 2.803s`, `OK`, exit 0); compile exit 0. `tests/test_job_normalization.py` 7, `tests/test_database.py` 8, `tests/test_ats_pipeline.py` 11 with apply_url assertions.
- Controlled read-only live ATS diagnostic dry-run (2026-12-26, one verified board per provider, actual network calls, real DB read-only, Youth4work/Remotive stubbed, write functions guarded):
  - Fetched/normalized: Groww/Greenhouse 8, Meesho/Lever 63, Supabase/Ashby 77 = 148; invalid 0.
  - Location rejected: 146 (`ambiguous_remote_location` 77, all review required; `outside_target_locations` 69).
  - Eligible location: 2; low-match rejected: 2 (both Meesho/Lever, score 0, `Not Relevant`, threshold 70 unchanged).
  - Duplicate 0; accepted 0; would insert/update 0/0; source errors none; all 3 company fetches `ok`.
  - Low-match rejected jobs: `Cluster Head - Security & Investigation` (Meesho/Lever, `Hyderabad, Telangana`, `is_remote=false`, reason `target_city`, score 0) and `Cluster Head- Last Mile` (Meesho/Lever, `Delhi, Delhi; Bangalore, Karnataka; Mumbai, Maharashtra; Ahmedabad, Gujarat; Ranchi, Jharkhand; Pune, Maharashtra; Agra, Uttar Pradesh; Varanasi, Uttar Pradesh`, `is_remote=false`, reason `target_city`, score 0).
  - Sample `ambiguous_remote_location` rejections (Supabase/Ashby, `is_remote=true`): `Head of Ecosystem` (`Remote, AMER`), `Senior Accountant` (`Remote, AMER`), `AI Platform Engineer` (`Remote, Global`), `Customer Solution Architect (AMER)` (`Remote, AMER`), `Support Engineer (EMEA)` (`Remote, EMEA`).
  - Sample `outside_target_locations` rejections (Groww/Greenhouse, `is_remote=false`): `Assistant Manager - Internal Audit` (`Bengaluru-VTP, India`), `Associate - Enterprise Risk Management` (`Bengaluru, India`), `Finance Content Creator` (`Bengaluru, India`), `Manager - NBFC Compliance` (`Bengaluru, India`), `Portfolio Specialist - Wealth` (`Bengaluru-VTP, India`).
  - Real `database/jobs.db` unchanged before/after diagnostic (same size/mtime/SHA-256, 6 rows).
- Task 04.1 committed and pushed in `d0be00759a317791351dc03955b2e33800caa4df`.

## Prior Task 04 Summary (committed and pushed in 753ec71)

- Added migration-safe `companies` registry in `database/db.py` with verified seeds (Groww/greenhouse/`groww`, Meesho/lever/`meesho`, Supabase/ashby/`supabase`), evidence stored, `INSERT OR IGNORE` preservation, add/update/disable/list/fetch-status functions, read-only seed fallback for dry-run before migration.
- Implemented/created ATS connectors `sources/greenhouse.py`, `sources/lever.py`, `sources/ashby.py` using shared `http_client`; public listings only, pagination for Lever, malformed/public filtering, provider/company/board logs.
- Extended pipeline/normalization for ATS registry boards with per-company/provider/source isolation, one fetch per board per run, company reporting, save-mode status updates and read-only dry-run.
- Added Task 04 tests (`tests/test_ats_sources.py` 14, `tests/test_ats_pipeline.py` 11, extensions to database/normalization tests) -> Task 04 suite 112 tests passed; controlled live smoke 148 fetched, 146 location-rejected, 2 low-match, 0 accepted, DB unchanged.
- Task 04 committed and pushed in `753ec71b620816573793d0eb21363d86d9153855` ("task 4 completed", 2026-12-26T19:45:12+05:30).

## Prior Completed Work (committed history)
- Task 01: matcher argument fixes, alias normalization, role exclusions, threshold 70, 20 matcher tests, DB backup/recalculation.
- Task 02 (commit `20bd097`): shared HTTP helper with bounded retry/backoff, source migration to helper, centralized rotating logging, 43 mocked tests.
- Task 02.1 (commit `7c67026`): Retry-After above `max_backoff` defers/aborts with `HTTPError`; 50 mocked tests; controlled read-only smoke test; stale Git docs corrected.
- Task 03 (commit `06800c34ad9b1502d2b0f3a1dbe1fd36f26d5183`, docs sync `0518cb3f`): unified ingestion pipeline, normalization, location validation, single common matcher, deduplication, insert/update DB reporting, safe dry-run, 81 mocked tests passing, one controlled live dry-run (25 fetched, accepted 0), DB unchanged.
- Task 04 (commit `753ec71b620816573793d0eb21363d86d9153855`): company registry + verified seeds, Greenhouse/Lever/Ashby connectors, ATS pipeline integration, 112 mocked tests, controlled live read-only smoke (148 fetched, 0 accepted), DB unchanged.
- Task 04.1 (commit `d0be00759a317791351dc03955b2e33800caa4df`): `apply_url` normalization + migration-safe column + insert/update persistence, 114 mocked tests, controlled read-only diagnostic dry-run, docs correction.
- Task 04.2 (commit `3a5d09626fb9a96719c7aacfa46af2cb9396ea6a`): `apply_url` UPSERT preservation (`COALESCE(NULLIF(excluded.apply_url, ''), jobs.apply_url, '')`) so non-empty updates and empty/missing incoming values preserve the stored apply URL without resetting status; regression test added (115 mocked tests), docs sync; reviewed/approved and committed/pushed.

## Current Problem / Remaining Risks
- **Known live relevance/coverage issue:** Task 04.1 diagnostic live dry-run fetched 148 jobs and accepted 0: `ambiguous_remote_location` 77 (all review required), `outside_target_locations` 69, and 2 eligible-location jobs scored 0 (`Not Relevant`, below threshold 70). Task 03/04 also accepted 0. Current location rules (Nagpur/Pune/Hyderabad on-site or explicit India remote) and strict matcher/threshold 70 yield no accepted jobs from these sources so far. Needs Product Manager-guided investigation; threshold/location rules were intentionally not changed.
- Live Task 04.1 diagnostic did not exercise real insert/update/apply_url persistence/registry-timestamp writes because accepted = 0. Mocked/temp-SQLite tests cover apply_url persistence/update, empty/missing preservation (Task 04.2), status preservation, migration, duplicate detection and registry writes. No live save run executed.
- Real DB remains on pre-migration schema (no `apply_url` column, no `companies` table); next normal save run `initialize_database()` will add `apply_url` (empty backfill) and create/seed `companies`. No normal `app.py` save run and no `cleanup_jobs.py` executed.
- ATS raw `skills` are generally empty; ATS-specific fields (department/team/workplace/timestamps) are not persisted; only the 15 common fields (including `apply_url`) are stored in `jobs`. Lever pagination capped at 20 pages × 50. Only 3 verified boards seeded; no discovery automation.
- For Greenhouse/Lever/Ashby, connectors use the provider payload's explicit apply URL when present and fall back to the source-provided job URL otherwise; normalization does not add any further fallback and never constructs/fabricates URLs. Youth4work/Remotive normalize to empty apply_url on their current payloads. Future ingestions that omit apply_url now preserve the previously stored apply_url instead of clearing it.
- Experience filtering (P1) remains open. Task 05 (Indeed/Naukri/Hirect feasibility and connectors) is ready for planning but not implemented; dashboard, resume/profile and assisted automation are not implemented.
- Task 04.2 is committed and pushed in `3a5d096` and approved by the Product Manager. Task 04.3 documentation corrections are uncommitted and await Product Manager review. Existing 6 DB jobs remain all score 0 / Not Relevant / discovered.

## Next Exact Step
Wait for Product Manager review of Task 04.3 documentation corrections. **Do not commit or push without explicit approval. Task 05 is ready for planning, not implemented; do not start implementation or normal save-mode execution until instructed.** If PM requests fixes, address them before any commit.

## Do Not Repeat
- Do not commit or push Task 04.3 documentation corrections without explicit Product Manager approval. Task 04.2 is already committed and pushed in `3a5d096`.
- Do not claim Task 04.3 documentation corrections are committed or pushed; they remain uncommitted until approved.
- Do not run normal live save mode against real SQLite, do not run `cleanup_jobs.py`, and do not delete/reset the database or registry records without approval. A save-mode run will migrate `database/jobs.db` by adding `apply_url` and creating/seeding `companies`.
- Do not make live API calls inside automated tests; keep tests mocked.
- Do not alter matcher scoring/threshold 70, location eligibility rules, shared HTTP retry policy or existing source endpoints unless explicitly assigned.
- Do not fabricate apply URLs or default apply_url to job_url during normalization; preserve source-provided values or use empty.
- Do not overwrite an existing non-empty stored `apply_url` with an empty/missing incoming value in the UPSERT.
- Do not invent board IDs/verification evidence or auto-discover companies; only verified official careers page + ATS board pairs may be seeded/added.
- Do not treat "Worldwide", missing locations or ambiguous remote locations as India-eligible; they must remain rejected/flagged for review.
- Do not start dashboard, Indeed/Naukri/Hirect, resume/profile or assisted auto-apply without assigned task instructions.
- Do not commit `database/jobs.db`, `database/backups/`, `logs/`, `venv/`, or `__pycache__/`.
- Do not modify unrelated files.
