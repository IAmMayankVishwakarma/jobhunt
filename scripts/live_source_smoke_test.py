"""Controlled live API smoke test for the hardened job sources.

This is a read-only diagnostic:
- It does not import or run ``app.py``.
- It does not open, read, or write the SQLite database.
- It does not run ``cleanup_jobs.py``.
- Youth4work: one city, one query, page 1 only, at most two job details.
- Remotive: one search term only.
"""

import logging
from pathlib import Path
import sys

import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from logging_config import configure_logging  # noqa: E402
from sources import remotive, youth4work  # noqa: E402
from sources.http_client import request_json  # noqa: E402

YOUTH4WORK_CITY = "Nagpur"
YOUTH4WORK_QUERY = "Laravel"
YOUTH4WORK_PAGE = 1
YOUTH4WORK_MAX_DETAILS = 2

REMOTIVE_TERM = "PHP"
REMOTIVE_HEADERS = {"User-Agent": "MayankAIJobHunter/1.0"}

MAX_TITLES_TO_PRINT = 15


class RetryLogCapture(logging.Handler):
    """Capture retry/error log records emitted by sources.http_client."""

    def __init__(self):
        super().__init__(level=logging.WARNING)
        self.records = []

    def emit(self, record):
        self.records.append((record.levelname, record.getMessage()))


def print_retry_summary(records):
    if not records:
        print(
            "Retry/error logs from sources.http_client: none "
            "(no retries or HTTP errors observed)"
        )
        return

    print(f"Retry/error logs from sources.http_client ({len(records)}):")
    for level, message in records:
        print(f"  [{level}] {message}")


def youth4work_checks():
    payload = {
        "query": YOUTH4WORK_QUERY,
        "city": YOUTH4WORK_CITY,
        "type": "full-time",
        "page": YOUTH4WORK_PAGE,
    }

    with requests.Session() as session:
        session.headers.update(youth4work.HEADERS)

        try:
            data = youth4work.api_post(session, "search_jobs", payload)
        except (requests.RequestException, ValueError, TypeError) as error:
            print("Search HTTP success: False")
            print(f"Search error: {type(error).__name__}: {error}")
            return False

        print("Search HTTP success: True")
        print(f"Search endpoint: {youth4work.API_URL}/search_jobs")
        print(f"Search payload: {payload}")

        if not isinstance(data, dict):
            print(
                "Search response structure valid: False "
                f"(type={type(data).__name__}, expected dict)"
            )
            return False

        print(f"Search top-level keys: {sorted(data.keys())}")
        print(f"hasMore: {data.get('hasMore')!r}")

        if "results" not in data:
            print("Search response structure valid: False (missing 'results')")
            return False

        results = data.get("results")
        if not isinstance(results, list):
            print(
                "Search response structure valid: False "
                f"('results' is {type(results).__name__}, expected list)"
            )
            return False

        print("Search response structure valid: True")
        print(f"Jobs returned on page {YOUTH4WORK_PAGE}: {len(results)}")

        print("Search job titles/locations:")
        if not results:
            print("  (none)")
        for job in results[:MAX_TITLES_TO_PRINT]:
            if not isinstance(job, dict):
                print(f"  - <malformed entry: {type(job).__name__}>")
                continue
            print(
                f"  - id={job.get('id')!r} | title={job.get('title')!r} "
                f"| city={job.get('city')!r}"
            )
        if len(results) > MAX_TITLES_TO_PRINT:
            print(
                f"  ... {len(results) - MAX_TITLES_TO_PRINT} more returned "
                "but not printed"
            )

        detail_ids = []
        for job in results:
            if not isinstance(job, dict):
                continue
            job_id = str(job.get("id") or "").strip()
            if job_id and job_id not in detail_ids:
                detail_ids.append(job_id)
            if len(detail_ids) >= YOUTH4WORK_MAX_DETAILS:
                break

        print(
            f"Detail requests planned: {len(detail_ids)} "
            f"(limit {YOUTH4WORK_MAX_DETAILS})"
        )

        details_ok = True
        for job_id in detail_ids:
            try:
                details = youth4work.fetch_job_details(session, job_id)
            except (requests.RequestException, ValueError, TypeError) as error:
                details_ok = False
                print(
                    f"  - job_id={job_id}: HTTP success=False | "
                    f"error={type(error).__name__}: {error}"
                )
                continue

            if not isinstance(details, dict):
                details_ok = False
                print(
                    f"  - job_id={job_id}: HTTP success=True | "
                    "structure valid=False "
                    f"(type={type(details).__name__}, expected dict)"
                )
                continue

            print(
                f"  - job_id={job_id}: HTTP success=True | "
                "structure valid=True"
            )
            print(
                f"    title={details.get('title')!r} | "
                f"city={details.get('city')!r} | "
                f"type={details.get('type')!r}"
            )
            print(f"    detail keys: {sorted(details.keys())}")

        return details_ok


def run_youth4work_smoke():
    print("=" * 72)
    print("YOUTH4WORK LIVE SMOKE TEST (read-only)")
    print("=" * 72)
    print(
        f"Scope: city={YOUTH4WORK_CITY!r} | query={YOUTH4WORK_QUERY!r} | "
        f"page={YOUTH4WORK_PAGE} | max_details={YOUTH4WORK_MAX_DETAILS}"
    )

    capture = RetryLogCapture()
    http_logger = logging.getLogger("sources.http_client")
    http_logger.addHandler(capture)
    try:
        ok = youth4work_checks()
    finally:
        http_logger.removeHandler(capture)
        print_retry_summary(capture.records)
    print(f"Youth4work smoke result: {'PASS' if ok else 'FAIL'}")
    return ok


def remotive_checks():
    try:
        data = request_json(
            "GET",
            remotive.API_URL,
            params={"search": REMOTIVE_TERM},
            headers=REMOTIVE_HEADERS,
            timeout=remotive.TIMEOUT,
            max_attempts=remotive.MAX_HTTP_ATTEMPTS,
            max_backoff=remotive.MAX_RETRY_BACKOFF,
            expected_type=dict,
        )
    except (requests.RequestException, ValueError, TypeError) as error:
        print("HTTP success: False")
        print(f"Error: {type(error).__name__}: {error}")
        return False

    print("HTTP success: True")
    print(f"Endpoint: {remotive.API_URL}")
    print(f"Query params: {{'search': {REMOTIVE_TERM!r}}}")
    print(f"Top-level keys: {sorted(data.keys())}")

    if "jobs" not in data:
        print("Response structure valid: False (missing 'jobs' field)")
        return False

    jobs = data.get("jobs")
    if not isinstance(jobs, list):
        print(
            "Response structure valid: False "
            f"('jobs' is {type(jobs).__name__}, expected list)"
        )
        return False

    print("Response structure valid: True")
    print(f"Jobs returned: {len(jobs)}")

    dict_jobs = [job for job in jobs if isinstance(job, dict)]
    malformed = len(jobs) - len(dict_jobs)
    print(
        f"Dict job entries: {len(dict_jobs)} | malformed entries: {malformed}"
    )
    if dict_jobs:
        print(f"Sample job keys: {sorted(dict_jobs[0].keys())}")

    print(f"Job titles (showing up to {MAX_TITLES_TO_PRINT}):")
    if not dict_jobs:
        print("  (none)")
    for job in dict_jobs[:MAX_TITLES_TO_PRINT]:
        print(f"  - {job.get('title')!r}")
    if len(dict_jobs) > MAX_TITLES_TO_PRINT:
        print(
            f"  ... {len(dict_jobs) - MAX_TITLES_TO_PRINT} more returned "
            "but not printed"
        )

    location_counts = {}
    missing_locations = 0
    for job in dict_jobs:
        location = job.get("candidate_required_location")
        if location is None or str(location).strip() == "":
            missing_locations += 1
        else:
            key = str(location).strip()
            location_counts[key] = location_counts.get(key, 0) + 1

    print("candidate_required_location values (all returned jobs):")
    if not location_counts and not missing_locations:
        print("  (none)")
    for location, count in sorted(
        location_counts.items(), key=lambda item: (-item[1], item[0])
    ):
        print(f"  - {location!r}: {count}")
    if missing_locations:
        print(f"  - <missing/blank>: {missing_locations}")

    india_mentions = sum(
        count
        for location, count in location_counts.items()
        if "india" in location.lower()
    )
    worldwide_mentions = sum(
        count
        for location, count in location_counts.items()
        if "worldwide" in location.lower()
    )
    print(
        "Location summary: "
        f"India mentions={india_mentions} | "
        f"Worldwide mentions={worldwide_mentions} | "
        f"missing/blank={missing_locations}"
    )
    print(
        "Eligibility note: values are reported as supplied by Remotive. "
        "'Worldwide' is not treated as guaranteed India eligibility by this "
        "diagnostic; the actual location values are listed above for review."
    )
    return True


def run_remotive_smoke():
    print("=" * 72)
    print("REMOTIVE LIVE SMOKE TEST (read-only)")
    print("=" * 72)
    print(f"Scope: search term={REMOTIVE_TERM!r} only")

    capture = RetryLogCapture()
    http_logger = logging.getLogger("sources.http_client")
    http_logger.addHandler(capture)
    try:
        ok = remotive_checks()
    finally:
        http_logger.removeHandler(capture)
        print_retry_summary(capture.records)
    print(f"Remotive smoke result: {'PASS' if ok else 'FAIL'}")
    return ok


def main():
    configure_logging()

    print("JobHunt controlled live API smoke test")
    print(
        "Read-only diagnostic: does not call app.py, does not open or write "
        "SQLite, and does not modify jobs."
    )
    print()

    youth4work_ok = run_youth4work_smoke()
    print()
    remotive_ok = run_remotive_smoke()
    print()

    print("=" * 72)
    print("SMOKE TEST SUMMARY")
    print("=" * 72)
    print(f"Youth4work: {'PASS' if youth4work_ok else 'FAIL'}")
    print(f"Remotive:   {'PASS' if remotive_ok else 'FAIL'}")
    return 0 if (youth4work_ok and remotive_ok) else 1


if __name__ == "__main__":
    sys.exit(main())
