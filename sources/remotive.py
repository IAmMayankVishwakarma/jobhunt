import logging

import requests

from logging_config import configure_logging
from sources.http_client import request_json

logger = logging.getLogger(__name__)

API_URL = "https://remotive.com/api/remote-jobs"

SEARCH_TERMS = [
    "PHP",
    "Laravel",
    "PHP Developer",
    "Laravel Developer",
    "Backend Developer"
]

TIMEOUT = 30
MAX_HTTP_ATTEMPTS = 3
MAX_RETRY_BACKOFF = 10.0


def fetch_jobs():
    """Fetch unique raw Remotive jobs for the unified ingestion pipeline.

    This source module intentionally does not score jobs or decide location
    eligibility. The pipeline normalizes each job and applies the single
    common matcher and location policy.
    """
    configure_logging()
    logger.info("[Remotive] Fetch started | terms=%d", len(SEARCH_TERMS))

    headers = {
        "User-Agent": "MayankAIJobHunter/1.0"
    }

    collected = {}

    for term in SEARCH_TERMS:

        try:
            data = request_json(
                "GET",
                API_URL,
                params={"search": term},
                headers=headers,
                timeout=TIMEOUT,
                max_attempts=MAX_HTTP_ATTEMPTS,
                max_backoff=MAX_RETRY_BACKOFF,
                expected_type=dict,
            )
        except (requests.RequestException, ValueError, TypeError) as error:
            logger.error(
                "[Remotive] Search failure | term=%s: %s",
                term, error,
            )
            continue

        if "jobs" not in data:
            logger.warning(
                "[Remotive] Missing 'jobs' field | term=%s", term
            )
            continue

        jobs = data.get("jobs")

        if not isinstance(jobs, list):
            logger.error(
                "[Remotive] Unexpected 'jobs' structure | term=%s: %s",
                term, type(jobs).__name__,
            )
            continue

        print(f"[{term}] Found: {len(jobs)}")

        for job in jobs:

            if not isinstance(job, dict):
                logger.warning(
                    "[Remotive] Skipping malformed job entry | term=%s",
                    term,
                )
                continue

            job_id = str(job.get("id") or job.get("url") or "").strip()

            if not job_id:
                continue

            collected[job_id] = job

    results = list(collected.values())

    logger.info(
        "[Remotive] Fetch completed | unique_jobs=%d", len(results)
    )

    return results
