"""Normalize source-specific job payloads into the common JobHunt shape."""

SOURCE_NAMES = {
    "youth4work": "Youth4work",
    "remotive": "Remotive",
    "greenhouse": "Greenhouse",
    "lever": "Lever",
    "ashby": "Ashby",
}

SOURCE_PREFIXES = {
    "Youth4work": "youth4work",
    "Remotive": "remotive",
    "Greenhouse": "greenhouse",
    "Lever": "lever",
    "Ashby": "ashby",
}

COMMON_JOB_FIELDS = (
    "external_id",
    "title",
    "company",
    "location",
    "description",
    "skills",
    "job_url",
    "apply_url",
    "source",
    "experience_required",
    "employment_type",
    "salary",
    "salary_min",
    "salary_max",
    "is_remote",
)


def _text(value, preserve_whitespace=False):
    if value is None:
        return ""
    text = str(value)
    return text if preserve_whitespace else text.strip()


def _normalize_skills(value):
    if isinstance(value, (list, tuple, set)):
        return ", ".join(
            _text(item)
            for item in value
            if _text(item)
        )
    return _text(value)


def _to_float(value):
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_bool(value, default=False):
    if value is None:
        return bool(default)
    if isinstance(value, str):
        return value.strip().casefold() in {"1", "true", "yes", "y"}
    return bool(value)


def canonical_source_name(source):
    key = _text(source).casefold()
    if key in SOURCE_NAMES:
        return SOURCE_NAMES[key]
    if source in SOURCE_PREFIXES:
        return source
    raise ValueError(f"Unsupported job source: {source!r}")


def build_external_id(source_name, raw_id):
    """Build a source-prefixed external ID without doubling the prefix."""
    source_name = canonical_source_name(source_name)
    prefix = SOURCE_PREFIXES[source_name]
    raw_text = _text(raw_id)
    if not raw_text:
        return ""

    existing_prefix = f"{prefix}_"
    if raw_text.casefold().startswith(existing_prefix.casefold()):
        return existing_prefix + raw_text[len(existing_prefix):]
    return existing_prefix + raw_text


def _ats_is_remote(job):
    if "is_remote" in job and job.get("is_remote") is not None:
        return _to_bool(job.get("is_remote"), default=False)
    workplace = _text(
        job.get("workplace_type") or job.get("workplaceType")
    ).casefold()
    if workplace:
        return workplace in {"remote", "telecommute", "work from home"}
    return False


def _ats_salary(job):
    salary = job.get("salary")
    if salary in (None, ""):
        compensation = job.get("compensation")
        if isinstance(compensation, dict):
            salary = (
                compensation.get("compensationTierSummary")
                or compensation.get("scrapeableCompensationSalarySummary")
                or compensation.get("summary")
                or ""
            )
        elif compensation not in (None, ""):
            salary = compensation
    return salary


def normalize_source_job(job, source):
    """Normalize a source job into the common format.

    Supports Youth4work, Remotive, Greenhouse, Lever and Ashby. Raises
    ``ValueError`` for malformed input or a missing source job ID. The
    location text is preserved exactly as supplied by the source.
    """
    if not isinstance(job, dict):
        raise ValueError(
            f"Malformed job payload from {source!r}: expected dict, "
            f"got {type(job).__name__}"
        )

    source_name = canonical_source_name(source)
    raw_id = job.get("external_id")
    if raw_id is None or _text(raw_id) == "":
        raw_id = job.get("id")
    external_id = build_external_id(source_name, raw_id)
    if not external_id:
        raise ValueError(
            f"Job from {source_name} is missing a usable external ID"
        )
    apply_url = job.get("apply_url") or job.get("applyUrl") or ""

    if source_name == "Youth4work":
        company = job.get("company") or job.get("company_name")
        location = job.get("location")
        if location is None:
            location = job.get("city")
        skills = job.get("skills")
        if skills in (None, "", []):
            skills = job.get("tags")
        job_url = (
            job.get("job_url")
            or job.get("url")
            or job.get("applyUrl")
            or ""
        )
        experience_required = (
            job.get("experience_required")
            or job.get("experienceYears")
            or ""
        )
        employment_type = (
            job.get("employment_type")
            or job.get("type")
            or ""
        )
        salary = job.get("salary")
        is_remote = _to_bool(job.get("is_remote"), default=False)
    elif source_name == "Remotive":
        company = job.get("company") or job.get("company_name")
        location = job.get("location")
        if location is None:
            location = job.get("candidate_required_location")
        skills = job.get("skills")
        if skills in (None, "", []):
            skills = job.get("tags")
        job_url = job.get("job_url") or job.get("url") or ""
        experience_required = (
            job.get("experience_required")
            or job.get("experienceYears")
            or ""
        )
        employment_type = (
            job.get("employment_type")
            or job.get("job_type")
            or job.get("type")
            or ""
        )
        salary = job.get("salary")
        is_remote = _to_bool(job.get("is_remote"), default=True)
    else:
        company = (
            job.get("company")
            or job.get("company_name")
            or ""
        )
        location = job.get("location")
        if location is None:
            location = job.get("primary_location")
        skills = job.get("skills")
        if skills in (None, "", []):
            skills = job.get("tags")
        job_url = (
            job.get("job_url")
            or job.get("hosted_url")
            or job.get("url")
            or ""
        )
        experience_required = (
            job.get("experience_required")
            or job.get("experienceYears")
            or ""
        )
        employment_type = (
            job.get("employment_type")
            or job.get("employmentType")
            or job.get("type")
            or ""
        )
        salary = _ats_salary(job)
        is_remote = _ats_is_remote(job)

    return {
        "external_id": external_id,
        "title": _text(job.get("title")),
        "company": _text(company),
        "location": _text(location, preserve_whitespace=True),
        "description": _text(job.get("description"), preserve_whitespace=True),
        "skills": _normalize_skills(skills),
        "job_url": _text(job_url),
        "apply_url": _text(apply_url),
        "source": source_name,
        "experience_required": _text(experience_required),
        "employment_type": _text(employment_type),
        "salary": _text(salary),
        "salary_min": _to_float(job.get("salary_min")),
        "salary_max": _to_float(job.get("salary_max")),
        "is_remote": is_remote,
    }
