import logging
import time

import requests

from logging_config import configure_logging
from sources.http_client import request_json

logger = logging.getLogger(__name__)

API_URL = "https://mcp.youth4work.com/api/v1/public/tools"

CITIES = ["Nagpur", "Pune", "Hyderabad"]

QUERIES = [
    "PHP",
    "Laravel",
    "React",
    "Next.js",
    "Node.js",
    "MySQL",
    "Backend",
    "Developer",
    "Software"
]

HEADERS = {"Content-Type": "application/json"}
TIMEOUT = 30

# Maximum pages per city/query to control API usage.
MAX_PAGES = 3

# Youth4work public API limit: 60 requests per minute.
REQUEST_DELAY = 1.05

# Retry policy for this API. Retry delays never go below REQUEST_DELAY
# so retries also respect the 60 requests/minute limit.
MAX_HTTP_ATTEMPTS = 3
MAX_RETRY_BACKOFF = 10.0


def api_post(session, endpoint, payload):
    url = f"{API_URL}/{endpoint}"

    try:
        return request_json(
            "POST",
            url,
            session=session,
            json=payload,
            timeout=TIMEOUT,
            max_attempts=MAX_HTTP_ATTEMPTS,
            backoff_base=REQUEST_DELAY,
            max_backoff=MAX_RETRY_BACKOFF,
            min_retry_delay=REQUEST_DELAY,
            expected_type=dict,
        )
    finally:
        # Keep the existing rate limit spacing after every request,
        # including failed requests and final retry attempts.
        time.sleep(REQUEST_DELAY)


def normalize_city(city):
    return str(city or "").strip().split(",")[0].strip().lower()


def normalize_skills(skills):
    if isinstance(skills, list):
        return ", ".join(str(skill) for skill in skills if skill)

    return str(skills or "").strip()


def fetch_job_details(session, job_id):
    return api_post(
        session,
        "get_job",
        {"job_id": int(job_id)}
    )


def fetch_jobs():
    configure_logging()

    logger.info(
        "[Youth4work] Fetch started | cities=%d | queries=%d",
        len(CITIES),
        len(QUERIES),
    )

    collected = {}
    search_errors = 0
    detail_errors = 0
    rejected_locations = 0

    with requests.Session() as session:
        session.headers.update(HEADERS)

        for city in CITIES:
            for query in QUERIES:

                for page in range(1, MAX_PAGES + 1):

                    try:
                        data = api_post(
                            session,
                            "search_jobs",
                            {
                                "query": query,
                                "city": city,
                                "type": "full-time",
                                "page": page
                            }
                        )

                        if "results" not in data:
                            logger.warning(
                                "[Youth4work] Missing 'results' field | "
                                "city=%s | query=%s | page=%s",
                                city, query, page,
                            )
                            jobs = []
                        else:
                            jobs = data.get("results")
                            if not isinstance(jobs, list):
                                raise ValueError(
                                    "Unexpected 'results' type: "
                                    f"{type(jobs).__name__}"
                                )

                        print(
                            f"[Youth4work] {city} | {query} "
                            f"| Page {page}: {len(jobs)} results"
                        )

                        for job in jobs:
                            if not isinstance(job, dict):
                                logger.warning(
                                    "[Youth4work] Skipping malformed job "
                                    "entry | city=%s | query=%s | page=%s",
                                    city, query, page,
                                )
                                continue

                            job_id = str(job.get("id") or "").strip()

                            if not job_id:
                                continue

                            external_id = f"youth4work_{job_id}"

                            if external_id in collected:
                                continue

                            try:
                                details = fetch_job_details(
                                    session, job_id
                                )

                                # Prefer detail data, fallback to search data.
                                actual_city = (
                                    details.get("city")
                                    or job.get("city")
                                    or ""
                                )

                                if normalize_city(actual_city) != normalize_city(city):
                                    rejected_locations += 1
                                    continue

                                skills = (
                                    details.get("skills")
                                    or job.get("skills")
                                    or []
                                )

                                description = (
                                    details.get("description") or ""
                                )

                                summary = (
                                    details.get("summary") or ""
                                )

                                collected[external_id] = {
                                    "external_id": external_id,

                                    "title": (
                                        details.get("title")
                                        or job.get("title")
                                        or ""
                                    ),

                                    "company": (
                                        details.get("company")
                                        or job.get("company")
                                        or ""
                                    ),

                                    "location": actual_city,

                                    "description": (
                                        f"{summary}\n\n{description}"
                                    ).strip(),

                                    "skills": normalize_skills(skills),

                                    "experience_required": (
                                        details.get("experienceYears")
                                        or job.get("experienceYears")
                                        or ""
                                    ),

                                    "employment_type": (
                                        details.get("type")
                                        or job.get("type")
                                        or ""
                                    ),

                                    "salary": (
                                        details.get("salary")
                                        or job.get("salary")
                                    ),

                                    "salary_min": details.get("salary_min"),
                                    "salary_max": details.get("salary_max"),

                                    "is_remote": False,

                                    "url": (
                                        details.get("applyUrl")
                                        or details.get("url")
                                        or job.get("url")
                                        or ""
                                    ),

                                    "source": "Youth4work"
                                }

                            except (
                                requests.RequestException,
                                ValueError,
                                TypeError
                            ) as error:
                                detail_errors += 1
                                logger.error(
                                    "[Youth4work] Detail failure | "
                                    "job_id=%s: %s",
                                    job_id, error,
                                )

                    except (
                        requests.RequestException,
                        ValueError,
                        TypeError
                    ) as error:
                        search_errors += 1
                        logger.error(
                            "[Youth4work] Search failure | city=%s | "
                            "query=%s | page=%s: %s",
                            city, query, page, error,
                        )
                        break

                    # Stop pagination when API reports no more results.
                    if not data.get("hasMore") or not jobs:
                        break

    results = list(collected.values())

    print("\n================================")
    print("YOUTH4WORK SEARCH SUMMARY")
    print("================================")
    print(f"Cities searched: {len(CITIES)}")
    print(f"Search queries: {len(QUERIES)}")
    print(f"Unique jobs collected: {len(results)}")
    print(f"Location mismatches: {rejected_locations}")
    print(f"Search errors: {search_errors}")
    print(f"Detail errors: {detail_errors}")
    print("================================\n")

    logger.info(
        "[Youth4work] Fetch completed | unique_jobs=%d | "
        "search_errors=%d | detail_errors=%d | location_mismatches=%d",
        len(results), search_errors, detail_errors, rejected_locations,
    )

    return results
