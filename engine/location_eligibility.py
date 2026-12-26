"""Consistent location validation for the unified ingestion pipeline.

Rules:
- On-site/hybrid jobs are eligible only when the location is one of the
  configured target cities (Nagpur, Pune, Hyderabad).
- Remote jobs are eligible only when the location explicitly mentions India.
- Missing locations are never eligible.
- Broad remote locations such as "Worldwide" are rejected and flagged for
  manual review instead of being treated as India-eligible automatically.

The original source location text is always returned unchanged.
"""

from dataclasses import dataclass
import re

from config import CITIES


REMOTE_AMBIGUOUS_MARKERS = (
    "worldwide",
    "anywhere",
    "everywhere",
    "all countries",
    "global",
    "international",
    "multiple locations",
    "various locations",
    "remote",
    "asia",
    "apac",
    "emea",
    "europe",
    "americas",
    "latam",
    "latin america",
    "middle east",
    "africa",
)

INDIA_MARKERS = (
    "india",
    "indian",
)


@dataclass(frozen=True)
class LocationValidationResult:
    eligible: bool
    reason: str
    review_required: bool
    location: str
    is_remote: bool
    matched_city: str = ""


def normalize_location_text(location):
    """Return a comparison-safe lowercase/collapsed copy of a location."""
    return " ".join(str(location or "").strip().casefold().split())


def _contains_phrase(text, phrase):
    pattern = (
        r"(?<![a-z0-9])"
        + re.escape(phrase.casefold())
        + r"(?![a-z0-9])"
    )
    return re.search(pattern, text) is not None


def match_target_city(location, target_cities=None):
    """Return the matching target city name, or an empty string."""
    normalized = normalize_location_text(location)
    if not normalized:
        return ""

    cities = CITIES if target_cities is None else target_cities
    for city in cities:
        city_text = str(city or "").strip()
        if city_text and _contains_phrase(normalized, city_text):
            return city_text
    return ""


def is_target_city_location(location, target_cities=None):
    """Return True when the location mentions a configured target city."""
    return bool(match_target_city(location, target_cities))


def is_india_eligible_location(location):
    """Return True only when the location explicitly mentions India."""
    normalized = normalize_location_text(location)
    if not normalized:
        return False
    return any(_contains_phrase(normalized, marker) for marker in INDIA_MARKERS)


def is_ambiguous_remote_location(location):
    """Return True for broad/global remote location phrases needing review."""
    normalized = normalize_location_text(location)
    if not normalized:
        return False
    return any(
        _contains_phrase(normalized, marker)
        for marker in REMOTE_AMBIGUOUS_MARKERS
    )


def evaluate_location(location, is_remote=False, target_cities=None):
    """Classify a job location and explain whether it is eligible."""
    original_location = "" if location is None else str(location)
    normalized = normalize_location_text(original_location)
    remote = bool(is_remote)

    if not normalized:
        return LocationValidationResult(
            eligible=False,
            reason="missing_location",
            review_required=False,
            location=original_location,
            is_remote=remote,
        )

    if remote:
        if is_india_eligible_location(normalized):
            return LocationValidationResult(
                eligible=True,
                reason="remote_india_eligible",
                review_required=False,
                location=original_location,
                is_remote=True,
            )

        if is_ambiguous_remote_location(normalized):
            return LocationValidationResult(
                eligible=False,
                reason="ambiguous_remote_location",
                review_required=True,
                location=original_location,
                is_remote=True,
            )

        return LocationValidationResult(
            eligible=False,
            reason="remote_not_india_eligible",
            review_required=False,
            location=original_location,
            is_remote=True,
        )

    matched_city = match_target_city(normalized, target_cities)
    if matched_city:
        return LocationValidationResult(
            eligible=True,
            reason="target_city",
            review_required=False,
            location=original_location,
            is_remote=False,
            matched_city=matched_city,
        )

    return LocationValidationResult(
        eligible=False,
        reason="outside_target_locations",
        review_required=False,
        location=original_location,
        is_remote=False,
    )


def is_location_eligible(location, is_remote=False, target_cities=None):
    """Boolean convenience wrapper around :func:`evaluate_location`."""
    return evaluate_location(
        location,
        is_remote=is_remote,
        target_cities=target_cities,
    ).eligible
