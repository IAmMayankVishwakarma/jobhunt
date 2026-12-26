"""Ashby public Job Posting API connector.

Verified public endpoint (no API key required):
    https://api.ashbyhq.com/posting-api/job-board/{job_board_name}?includeCompensation=true

Only listed public job postings are returned. Malformed entries are skipped and
response-shape/network failures propagate to the pipeline for safe isolation.
"""

import logging
import re
from urllib.parse import quote

from sources.http_client import request_json

logger = logging.getLogger(__name__)

PROVIDER = "ashby"
SOURCE_NAME = "Ashby"
BASE_URL = (
    "https://api.ashbyhq.com/posting-api/job-board/"
    "{board_id}?includeCompensation=true"
)
REQUEST_TIMEOUT = 30
HEADERS = {
    "Accept": "application/json",
    "User-Agent": "MayankAIJobHunter/1.0",
}

_REMOTE_PATTERN = re.compile(r"(?<![a-z0-9])remote(?![a-z0-9])", re.IGNORECASE)
_NON_PUBLIC_STATES = {
    "draft",
    "closed",
    "archived",
    "unpublished",
    "internal",
    "hidden",
    "private",
}


def _text(value):
    if value is None:
        return ""
    return str(value).strip()


def _is_truthy(value):
    if isinstance(value, str):
        return value.strip().casefold() in {"1", "true", "yes", "y"}
    return bool(value)


def _to_number(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().replace(",", "")
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _is_public_listing(job):
    if "isListed" in job and not _is_truthy(job.get("isListed")):
        return False
    if any(
        _is_truthy(job.get(key))
        for key in (
            "isInternal",
            "internal",
            "confidential",
            "isArchived",
            "archived",
        )
    ):
        return False
    for key in ("isPublished", "published"):
        if key in job and job.get(key) is False:
            return False
    state = _text(
        job.get("state") or job.get("status") or job.get("visibility")
    ).casefold()
    if state in _NON_PUBLIC_STATES:
        return False
    return True


def _extract_secondary_locations(job):
    raw = job.get("secondaryLocations")
    if raw is None:
        raw = job.get("secondary_locations")
    locations = []
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                location = _text(
                    item.get("location")
                    or item.get("name")
                    or item.get("label")
                )
                if not location:
                    address = item.get("address")
                    if isinstance(address, dict):
                        location = _text(
                            address.get("location")
                            or address.get("name")
                            or address.get("addressLocality")
                        )
            else:
                location = _text(item)
            if location and location not in locations:
                locations.append(location)
    elif raw:
        location = _text(raw)
        if location:
            locations.append(location)
    return locations


def _extract_primary_location(job):
    raw = job.get("location")
    if isinstance(raw, dict):
        return _text(
            raw.get("location") or raw.get("name") or raw.get("label")
        )
    return _text(raw)


def _combine_locations(primary, secondary):
    parts = []
    for location in [primary] + list(secondary or []):
        if location and location not in parts:
            parts.append(location)
    return "; ".join(parts)


def _infer_remote(job, location_text):
    if "isRemote" in job and job.get("isRemote") is not None:
        return _is_truthy(job.get("isRemote"))
    if "is_remote" in job and job.get("is_remote") is not None:
        return _is_truthy(job.get("is_remote"))
    workplace = _text(
        job.get("workplaceType") or job.get("workplace_type")
    ).casefold()
    if workplace in {"remote", "telecommute", "work from home"}:
        return True
    if workplace:
        return False
    return bool(_REMOTE_PATTERN.search(location_text or ""))


def _extract_compensation(job):
    compensation = job.get("compensation")
    salary = ""
    salary_min = None
    salary_max = None

    if isinstance(compensation, dict):
        salary = _text(
            compensation.get("compensationTierSummary")
            or compensation.get("scrapeableCompensationSalarySummary")
            or compensation.get("summary")
        )
        components = compensation.get("summaryComponents")
        if not isinstance(components, list):
            tiers = compensation.get("compensationTiers")
            if isinstance(tiers, list) and tiers:
                first_tier = tiers[0]
                if isinstance(first_tier, dict):
                    components = first_tier.get("components")
        if isinstance(components, list):
            fallback_min = None
            fallback_max = None
            for component in components:
                if not isinstance(component, dict):
                    continue
                component_min = _to_number(
                    component.get("minValue")
                    if "minValue" in component
                    else component.get("min")
                )
                component_max = _to_number(
                    component.get("maxValue")
                    if "maxValue" in component
                    else component.get("max")
                )
                if component_min is not None or component_max is not None:
                    if fallback_min is None and fallback_max is None:
                        fallback_min = component_min
                        fallback_max = component_max
                comp_type = _text(
                    component.get("compensationType")
                ).casefold()
                if comp_type == "salary" and (
                    component_min is not None or component_max is not None
                ):
                    salary_min = component_min
                    salary_max = component_max
                    break
            if salary_min is None and salary_max is None:
                salary_min = fallback_min
                salary_max = fallback_max
    elif compensation:
        salary = _text(compensation)

    if not salary:
        salary = _text(
            job.get("salary")
            or job.get("salary_summary")
            or ""
        )
    if salary_min is None:
        salary_min = _to_number(job.get("salary_min"))
    if salary_max is None:
        salary_max = _to_number(job.get("salary_max"))

    return salary, salary_min, salary_max


def fetch_jobs(board_id, company_name=""):
    """Fetch raw Ashby candidates for one verified job board name."""
    board = _text(board_id)
    if not board:
        raise ValueError("Ashby board_id is required")

    url = BASE_URL.format(board_id=quote(board, safe=""))
    company = _text(company_name) or board
    try:
        data = request_json(
            "GET",
            url,
            expected_type=dict,
            timeout=REQUEST_TIMEOUT,
            headers=HEADERS,
        )
    except Exception:
        logger.error(
            "Ashby fetch failed | provider=%s | company=%s | board_id=%s",
            PROVIDER, company, board,
        )
        raise

    if "jobs" not in data:
        logger.error(
            "Missing 'jobs' field in Ashby response | provider=%s | "
            "company=%s | board_id=%s",
            PROVIDER, company, board,
        )
        raise ValueError("Missing 'jobs' field in Ashby response")

    jobs = data.get("jobs")
    if not isinstance(jobs, list):
        logger.error(
            "Unexpected 'jobs' structure in Ashby response | provider=%s | "
            "company=%s | board_id=%s | type=%s",
            PROVIDER, company, board, type(jobs).__name__,
        )
        raise ValueError("Unexpected 'jobs' structure: expected list")

    candidates = []
    skipped = 0

    for job in jobs:
        if not isinstance(job, dict):
            skipped += 1
            logger.warning(
                "Malformed Ashby job entry skipped | provider=%s | company=%s | "
                "board_id=%s | entry_type=%s",
                PROVIDER, company, board, type(job).__name__,
            )
            continue
        if not _is_public_listing(job):
            skipped += 1
            continue

        raw_id = _text(job.get("id"))
        title = _text(job.get("title"))
        if not raw_id or not title:
            skipped += 1
            logger.warning(
                "Ashby job missing required id/title skipped | provider=%s | "
                "company=%s | board_id=%s",
                PROVIDER, company, board,
            )
            continue

        primary_location = _extract_primary_location(job)
        secondary_locations = _extract_secondary_locations(job)
        location = _combine_locations(primary_location, secondary_locations)
        workplace_type = _text(
            job.get("workplaceType") or job.get("workplace_type")
        )
        is_remote = _infer_remote(job, location)
        salary, salary_min, salary_max = _extract_compensation(job)
        job_url = _text(job.get("jobUrl") or job.get("url"))
        apply_url = _text(
            job.get("applyUrl") or job.get("apply_url") or job_url
        )
        description = job.get("descriptionPlain")
        if not description:
            description = job.get("descriptionHtml")
        if not description:
            description = job.get("description") or ""
        description = "" if description is None else str(description)

        candidates.append({
            "external_id": f"{board}_{raw_id}",
            "id": raw_id,
            "board_id": board,
            "title": title,
            "company": _text(company_name) or _text(job.get("company")) or company,
            "location": location,
            "primary_location": primary_location,
            "secondary_locations": secondary_locations,
            "description": description,
            "skills": "",
            "department": _text(job.get("department")),
            "team": _text(job.get("team")),
            "employment_type": _text(
                job.get("employmentType")
                or job.get("employment_type")
            ),
            "workplace_type": workplace_type,
            "is_remote": is_remote,
            "salary": salary,
            "salary_min": salary_min,
            "salary_max": salary_max,
            "compensation": job.get("compensation"),
            "job_url": job_url,
            "url": job_url,
            "apply_url": apply_url,
            "published_at": _text(
                job.get("publishedAt") or job.get("published_at")
            ),
            "updated_at": _text(
                job.get("updatedAt") or job.get("updated_at")
            ),
            "source": SOURCE_NAME,
        })

    logger.info(
        "Ashby fetch completed | provider=%s | company=%s | board_id=%s | "
        "fetched=%d | skipped=%d",
        PROVIDER, company, board, len(candidates), skipped,
    )
    return candidates
