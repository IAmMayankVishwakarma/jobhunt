"""Greenhouse public Job Board API connector.

Endpoint verified against the official Job Board API documentation:
    https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true

Only publicly listed, published jobs are requested and malformed entries are
skipped safely. Raw candidates are normalized later by the common pipeline.
"""

import html
import logging
import re
from urllib.parse import quote

from sources.http_client import request_json

logger = logging.getLogger(__name__)

PROVIDER = "greenhouse"
SOURCE_NAME = "Greenhouse"
BASE_URL = "https://boards-api.greenhouse.io/v1/boards/{board_id}/jobs?content=true"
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


def _is_public_job(job):
    if any(
        _is_truthy(job.get(key))
        for key in ("isInternal", "internal", "isArchived", "archived")
    ):
        return False
    state = _text(
        job.get("status") or job.get("state") or job.get("visibility")
    ).casefold()
    if state in _NON_PUBLIC_STATES:
        return False
    for key in ("is_published", "isListed", "isPublic"):
        if key in job and job.get(key) is False:
            return False
    return True


def _extract_location_name(location):
    if isinstance(location, dict):
        return _text(location.get("name") or location.get("location"))
    return _text(location)


def _extract_departments(job):
    names = []
    raw = job.get("departments")
    if isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                name = _text(item.get("name"))
            else:
                name = _text(item)
            if name:
                names.append(name)
    elif raw:
        names.append(_text(raw))
    return [name for name in names if name]


def _extract_employment_type(job):
    direct = _text(
        job.get("employment_type")
        or job.get("employmentType")
        or job.get("employment_info")
    )
    if direct:
        return direct

    metadata = job.get("metadata")
    if isinstance(metadata, list):
        for entry in metadata:
            if not isinstance(entry, dict):
                continue
            name = _text(entry.get("name")).casefold().replace("_", " ")
            if name in {"employment type", "job type", "type", "employment"}:
                value = _text(entry.get("value"))
                if value:
                    return value
    return ""


def _is_remote_job(job, location):
    if "is_remote" in job and job.get("is_remote") is not None:
        return _is_truthy(job.get("is_remote"))
    if job.get("workplaceType") or job.get("workplace_type"):
        workplace = _text(
            job.get("workplaceType") or job.get("workplace_type")
        ).casefold()
        if workplace:
            return workplace in {"remote", "telecommute", "work from home"}
    return bool(_REMOTE_PATTERN.search(location or ""))


def fetch_jobs(board_id, company_name=""):
    """Fetch raw Greenhouse candidates for one verified board token."""
    board = _text(board_id)
    if not board:
        raise ValueError("Greenhouse board_id is required")

    url = BASE_URL.format(board_id=quote(board, safe=""))
    data = request_json(
        "GET",
        url,
        expected_type=dict,
        timeout=REQUEST_TIMEOUT,
        headers=HEADERS,
    )

    if "jobs" not in data:
        logger.error(
            "Missing 'jobs' field in Greenhouse response | provider=%s | "
            "company=%s | board_id=%s",
            PROVIDER, company_name or board, board,
        )
        raise ValueError("Missing 'jobs' field in Greenhouse response")

    jobs = data.get("jobs")
    if not isinstance(jobs, list):
        logger.error(
            "Unexpected 'jobs' structure in Greenhouse response | provider=%s | "
            "company=%s | board_id=%s | type=%s",
            PROVIDER, company_name or board, board, type(jobs).__name__,
        )
        raise ValueError("Unexpected 'jobs' structure: expected list")

    candidates = []
    skipped = 0
    default_company = _text(company_name) or board

    for job in jobs:
        if not isinstance(job, dict):
            skipped += 1
            logger.warning(
                "Malformed Greenhouse job entry skipped | provider=%s | "
                "company=%s | board_id=%s | entry_type=%s",
                PROVIDER, company_name or board, board, type(job).__name__,
            )
            continue
        if not _is_public_job(job):
            skipped += 1
            continue

        raw_id = _text(job.get("id"))
        title = _text(job.get("title"))
        if not raw_id or not title:
            skipped += 1
            logger.warning(
                "Greenhouse job missing required id/title skipped | provider=%s | "
                "company=%s | board_id=%s",
                PROVIDER, company_name or board, board,
            )
            continue

        location = _extract_location_name(job.get("location"))
        departments = _extract_departments(job)
        job_url = _text(
            job.get("absolute_url")
            or job.get("job_url")
            or job.get("url")
        )
        apply_url = _text(
            job.get("apply_url")
            or job.get("applyUrl")
            or job_url
        )
        content = job.get("content")
        if isinstance(content, str):
            description = html.unescape(content)
        else:
            description = _text(content)
        is_remote = _is_remote_job(job, location)
        company = (
            _text(company_name)
            or _text(job.get("company_name"))
            or default_company
        )
        updated_at = _text(job.get("updated_at"))
        published_at = _text(
            job.get("first_published") or job.get("published_at")
        )

        candidates.append({
            "external_id": raw_id,
            "id": raw_id,
            "title": title,
            "company": company,
            "location": location,
            "primary_location": location,
            "description": description,
            "skills": "",
            "department": ", ".join(departments),
            "departments": departments,
            "employment_type": _extract_employment_type(job),
            "job_url": job_url,
            "url": job_url,
            "apply_url": apply_url,
            "workplace_type": "remote" if is_remote else "",
            "is_remote": is_remote,
            "updated_at": updated_at,
            "published_at": published_at,
            "first_published": _text(job.get("first_published")),
            "source": SOURCE_NAME,
        })

    logger.info(
        "Greenhouse fetch completed | provider=%s | company=%s | board_id=%s | "
        "fetched=%d | skipped=%d",
        PROVIDER, default_company, board, len(candidates), skipped,
    )
    return candidates
