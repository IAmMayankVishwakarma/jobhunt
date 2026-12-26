"""Lever public Postings API connector.

Verified public endpoint:
    https://api.lever.co/v0/postings/{site}?mode=json

The public JSON mode supports ``limit`` and ``skip`` pagination. Only public
postings are returned by this endpoint; defensive filters also exclude any
payload explicitly marked internal, confidential, draft, closed or archived.
"""

from datetime import datetime, timezone
import logging
import re
import time
from urllib.parse import quote

from sources.http_client import request_json

logger = logging.getLogger(__name__)

PROVIDER = "lever"
SOURCE_NAME = "Lever"
BASE_URL = "https://api.lever.co/v0/postings/{board_id}"
REQUEST_TIMEOUT = 30
PAGE_SIZE = 50
MAX_PAGES = 20
REQUEST_DELAY = 1.0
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


def _first_number(mapping, keys):
    for key in keys:
        if key in mapping:
            number = _to_number(mapping.get(key))
            if number is not None:
                return number
    return None


def _format_number(number):
    if number is None:
        return ""
    text = f"{number:f}".rstrip("0").rstrip(".")
    return text or "0"


def _extract_salary(job):
    salary_range = job.get("salaryRange")
    if salary_range is None:
        salary_range = job.get("salary_range")

    salary = ""
    salary_min = None
    salary_max = None

    if isinstance(salary_range, dict):
        salary_min = _first_number(
            salary_range, ("min", "minimum", "salaryMin", "minValue")
        )
        salary_max = _first_number(
            salary_range, ("max", "maximum", "salaryMax", "maxValue")
        )
        if salary_min is None:
            salary_min = _to_number(job.get("salary_min"))
        if salary_max is None:
            salary_max = _to_number(job.get("salary_max"))

        interval = _text(salary_range.get("interval"))
        currency = _text(
            salary_range.get("currency")
            or salary_range.get("currencyCode")
            or job.get("currency")
        )
        summary = _text(
            salary_range.get("summary")
            or salary_range.get("text")
            or salary_range.get("description")
        )
        if not summary:
            bounds = [
                value for value in (
                    _format_number(salary_min),
                    _format_number(salary_max),
                )
                if value
            ]
            range_text = " - ".join(bounds)
            summary = " ".join(
                part for part in (currency, range_text, interval) if part
            )
        salary = summary
    elif salary_range:
        salary = _text(salary_range)
        salary_min = _to_number(job.get("salary_min"))
        salary_max = _to_number(job.get("salary_max"))
    else:
        salary = _text(
            job.get("salary")
            or job.get("salary_text")
            or job.get("compensation")
        )
        salary_min = _to_number(job.get("salary_min"))
        salary_max = _to_number(job.get("salary_max"))

    return salary, salary_min, salary_max


def _is_public_posting(job):
    if any(
        _is_truthy(job.get(key))
        for key in (
            "isInternal",
            "internal",
            "confidential",
            "isConfidential",
            "isArchived",
            "archived",
        )
    ):
        return False
    for key in ("isPublished", "published", "isListed"):
        if key in job and job.get(key) is False:
            return False

    state = _text(
        job.get("state") or job.get("status") or job.get("visibility")
    ).casefold()
    if state in _NON_PUBLIC_STATES:
        return False
    return True


def _extract_location(categories):
    if not isinstance(categories, dict):
        return "", "", []

    primary = _text(categories.get("location"))
    raw_all = categories.get("allLocations")
    all_locations = []
    if isinstance(raw_all, list):
        for item in raw_all:
            location = _text(item)
            if location and location not in all_locations:
                all_locations.append(location)
    elif raw_all:
        location = _text(raw_all)
        if location:
            all_locations.append(location)

    parts = []
    for location in [primary] + all_locations:
        if location and location not in parts:
            parts.append(location)
    return "; ".join(parts), primary, all_locations


def _infer_remote(job, location):
    workplace = _text(
        job.get("workplaceType") or job.get("workplace_type")
    ).casefold()
    if workplace in {"remote", "telecommute", "work from home"}:
        return True, workplace
    if workplace:
        return False, workplace
    if job.get("is_remote") is not None:
        return _is_truthy(job.get("is_remote")), ""
    return bool(_REMOTE_PATTERN.search(location or "")), ""


def _timestamp_to_iso(value):
    if value is None or value == "":
        return ""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return datetime.fromtimestamp(
                value / 1000.0, tz=timezone.utc
            ).isoformat(timespec="seconds")
        except (OverflowError, OSError, ValueError):
            return ""
    return _text(value)


def fetch_jobs(board_id, company_name=""):
    """Fetch raw Lever candidates for one verified board/site."""
    board = _text(board_id)
    if not board:
        raise ValueError("Lever board_id is required")

    url = BASE_URL.format(board_id=quote(board, safe=""))
    company = _text(company_name) or board
    candidates = []
    seen_ids = set()
    skipped = 0

    for page_index in range(MAX_PAGES):
        if page_index > 0:
            time.sleep(REQUEST_DELAY)

        params = {
            "mode": "json",
            "limit": PAGE_SIZE,
            "skip": page_index * PAGE_SIZE,
        }
        try:
            data = request_json(
                "GET",
                url,
                expected_type=list,
                timeout=REQUEST_TIMEOUT,
                headers=HEADERS,
                params=params,
            )
        except Exception:
            logger.error(
                "Lever fetch failed | provider=%s | company=%s | board_id=%s | "
                "skip=%d",
                PROVIDER, company, board, params["skip"],
            )
            raise

        if not isinstance(data, list):
            logger.error(
                "Unexpected Lever response | provider=%s | company=%s | "
                "board_id=%s | type=%s",
                PROVIDER, company, board, type(data).__name__,
            )
            raise ValueError("Unexpected Lever response: expected list")

        if not data:
            break

        new_count = 0
        for job in data:
            if not isinstance(job, dict):
                skipped += 1
                logger.warning(
                    "Malformed Lever posting skipped | provider=%s | company=%s | "
                    "board_id=%s | entry_type=%s",
                    PROVIDER, company, board, type(job).__name__,
                )
                continue
            if not _is_public_posting(job):
                skipped += 1
                continue

            raw_id = _text(job.get("id"))
            title = _text(job.get("text") or job.get("title"))
            if not raw_id or not title:
                skipped += 1
                logger.warning(
                    "Lever posting missing required id/title skipped | "
                    "provider=%s | company=%s | board_id=%s",
                    PROVIDER, company, board,
                )
                continue
            if raw_id in seen_ids:
                continue

            seen_ids.add(raw_id)
            new_count += 1

            categories = job.get("categories")
            if not isinstance(categories, dict):
                categories = {}
            location, primary_location, all_locations = _extract_location(
                categories
            )
            is_remote, workplace_type = _infer_remote(job, location)
            salary, salary_min, salary_max = _extract_salary(job)
            hosted_url = _text(
                job.get("hostedUrl")
                or job.get("jobUrl")
                or job.get("url")
            )
            apply_url = _text(
                job.get("applyUrl")
                or job.get("apply_url")
                or hosted_url
            )
            description = _text(
                job.get("descriptionPlain")
                or job.get("description")
                or ""
            )

            candidates.append({
                "external_id": f"{board}_{raw_id}",
                "id": raw_id,
                "board_id": board,
                "title": title,
                "company": _text(company_name) or _text(job.get("company")) or company,
                "location": location,
                "primary_location": primary_location,
                "all_locations": all_locations,
                "description": description,
                "skills": "",
                "department": _text(categories.get("department")),
                "team": _text(categories.get("team")),
                "categories": categories,
                "employment_type": _text(
                    categories.get("commitment")
                    or job.get("employmentType")
                    or job.get("employment_type")
                ),
                "workplace_type": workplace_type,
                "is_remote": is_remote,
                "country": _text(job.get("country")),
                "salary": salary,
                "salary_min": salary_min,
                "salary_max": salary_max,
                "job_url": hosted_url,
                "hosted_url": hosted_url,
                "url": hosted_url,
                "apply_url": apply_url,
                "created_at": job.get("createdAt"),
                "published_at": _timestamp_to_iso(job.get("createdAt")),
                "source": SOURCE_NAME,
            })

        if len(data) < PAGE_SIZE:
            break
        if new_count == 0:
            logger.warning(
                "Lever pagination stopped on duplicate page | provider=%s | "
                "company=%s | board_id=%s | skip=%d",
                PROVIDER, company, board, params["skip"],
            )
            break
    else:
        logger.warning(
            "Lever pagination reached max pages | provider=%s | company=%s | "
            "board_id=%s | max_pages=%d",
            PROVIDER, company, board, MAX_PAGES,
        )

    logger.info(
        "Lever fetch completed | provider=%s | company=%s | board_id=%s | "
        "fetched=%d | skipped=%d",
        PROVIDER, company, board, len(candidates), skipped,
    )
    return candidates
