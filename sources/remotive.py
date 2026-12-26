import logging

import requests
from bs4 import BeautifulSoup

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


def clean_text(html):
    soup = BeautifulSoup(html or "", "html.parser")
    return soup.get_text(" ", strip=True).lower()


def calculate_score(job):

    title = (job.get("title") or "").lower()
    description = clean_text(job.get("description"))
    tags = " ".join(job.get("tags") or []).lower()

    text = f"{title} {description} {tags}"

    score = 0

    if "laravel" in title:
        score += 45
    elif "php" in title:
        score += 40
    elif "backend developer" in title:
        score += 20

    if "laravel" in text:
        score += 20

    if "php" in text:
        score += 15

    for skill in ["mysql", "rest api", "redis"]:
        if skill in text:
            score += 5

    return min(score, 100)


def location_eligible(job):

    location = (
        job.get("candidate_required_location") or ""
    ).lower()

    allowed = [
        "india",
        "worldwide",
        "anywhere",
        "all countries",
        "everywhere"
    ]

    return any(item in location for item in allowed)


def fetch_jobs():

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

            try:
                score = calculate_score(job)

                if score < 30:
                    continue

                if not location_eligible(job):
                    continue
            except (TypeError, ValueError, AttributeError) as error:
                logger.warning(
                    "[Remotive] Skipping malformed job %s | term=%s: %s",
                    job_id, term, error,
                )
                continue

            job["match_score"] = score

            collected[job_id] = job

    results = list(collected.values())

    results.sort(
        key=lambda item: item["match_score"],
        reverse=True
    )

    logger.info(
        "[Remotive] Fetch completed | unique_jobs=%d", len(results)
    )

    return results
