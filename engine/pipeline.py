"""Unified job ingestion pipeline for existing sources and verified ATS boards."""

from dataclasses import dataclass, field
import logging
import time

from config import MINIMUM_MATCH_SCORE
from database import db as database
from engine import job_matcher
from engine.deduplication import DuplicateTracker
from engine.job_normalization import normalize_source_job
from engine.location_eligibility import evaluate_location
from sources import ashby, greenhouse, lever, remotive, youth4work

logger = logging.getLogger(__name__)

SOURCE_MODULES = (
    ("Youth4work", youth4work),
    ("Remotive", remotive),
)

ATS_PROVIDERS = {
    "greenhouse": ("Greenhouse", greenhouse),
    "lever": ("Lever", lever),
    "ashby": ("Ashby", ashby),
}

REQUEST_DELAY = 1.0


@dataclass
class IngestionSummary:
    dry_run: bool = False
    fetched_by_source: dict = field(default_factory=dict)
    source_errors: dict = field(default_factory=dict)
    company_fetches: list = field(default_factory=list)
    skipped_duplicate_boards: int = 0
    normalized_jobs: int = 0
    invalid_jobs: int = 0
    location_rejected: int = 0
    location_review_required: int = 0
    low_match_rejected: int = 0
    duplicate_candidates: int = 0
    accepted_candidates: int = 0
    new_jobs_saved: int = 0
    existing_jobs_updated: int = 0
    would_insert: int = 0
    would_update: int = 0
    accepted_jobs: list = field(default_factory=list)


def _record_source_error(summary, source_name, error, message=None):
    detail = f"{type(error).__name__}: {error}" if error is not None else message
    summary.source_errors[source_name] = detail
    logger.error(
        "[Pipeline] Source failure | source=%s | %s",
        source_name, detail,
    )


def _safe_update_company_status(company_id, success, error=None):
    if company_id is None:
        return
    try:
        database.update_company_fetch_status(
            company_id,
            success=success,
            error=error,
        )
    except Exception as update_error:  # noqa: BLE001 - metadata must not stop ingestion
        logger.error(
            "[Pipeline] Company status update failed | company_id=%s | %s: %s",
            company_id, type(update_error).__name__, update_error,
        )


def _process_fetched_jobs(source_name, fetched_jobs, summary, tracker, dry_run):
    for raw_job in fetched_jobs:
        try:
            job = normalize_source_job(raw_job, source_name)
        except (TypeError, ValueError) as error:
            summary.invalid_jobs += 1
            logger.warning(
                "[Pipeline] Invalid job skipped | source=%s | %s",
                source_name, error,
            )
            continue

        summary.normalized_jobs += 1

        location_result = evaluate_location(
            job.get("location"),
            is_remote=job.get("is_remote", False),
        )
        if not location_result.eligible:
            summary.location_rejected += 1
            if location_result.review_required:
                summary.location_review_required += 1
                logger.warning(
                    "[Pipeline] Location needs review | source=%s | "
                    "external_id=%s | location=%r | reason=%s",
                    job["source"], job["external_id"],
                    location_result.location, location_result.reason,
                )
            else:
                logger.info(
                    "[Pipeline] Location rejected | source=%s | "
                    "external_id=%s | location=%r | reason=%s",
                    job["source"], job["external_id"],
                    location_result.location, location_result.reason,
                )
            continue

        score = job_matcher.calculate_match_score(
            job.get("title", ""),
            job.get("description", ""),
            job.get("skills", ""),
        )
        category = job_matcher.get_match_category(score)
        job["match_score"] = score
        job["match_category"] = category

        if score < MINIMUM_MATCH_SCORE:
            summary.low_match_rejected += 1
            logger.info(
                "[Pipeline] Low-match rejected | source=%s | "
                "external_id=%s | score=%d",
                job["source"], job["external_id"], score,
            )
            continue

        action = tracker.classify(job)
        if action == "duplicate":
            summary.duplicate_candidates += 1
            logger.info(
                "[Pipeline] Duplicate candidate skipped | source=%s | "
                "external_id=%s",
                job["source"], job["external_id"],
            )
            continue

        accepted_record = dict(job)

        if dry_run:
            summary.accepted_candidates += 1
            if action == "update":
                summary.would_update += 1
                accepted_record["planned_action"] = "update"
            else:
                summary.would_insert += 1
                accepted_record["planned_action"] = "insert"
            summary.accepted_jobs.append(accepted_record)
            continue

        save_result = database.save_job_with_status(job)
        if save_result == "inserted":
            summary.accepted_candidates += 1
            summary.new_jobs_saved += 1
            accepted_record["planned_action"] = "inserted"
        elif save_result == "updated":
            summary.accepted_candidates += 1
            summary.existing_jobs_updated += 1
            accepted_record["planned_action"] = "updated"
        else:
            summary.invalid_jobs += 1
            logger.warning(
                "[Pipeline] Job not saved | source=%s | external_id=%s | "
                "result=%s",
                job["source"], job["external_id"], save_result,
            )
            continue
        summary.accepted_jobs.append(accepted_record)


def _fetch_ats_companies(summary, tracker, dry_run):
    try:
        companies = database.list_companies(active_only=True, read_only=True)
    except Exception as error:  # noqa: BLE001 - existing sources must still run
        _record_source_error(summary, "Company registry", error)
        return

    if not isinstance(companies, (list, tuple)):
        _record_source_error(
            summary,
            "Company registry",
            None,
            message=(
                "Invalid company list type: "
                f"{type(companies).__name__}, expected list"
            ),
        )
        return

    companies_to_fetch = []
    seen_boards = set()
    for company in companies:
        if not isinstance(company, dict):
            _record_source_error(
                summary,
                "Company registry",
                None,
                message=f"Invalid company entry type: {type(company).__name__}",
            )
            continue
        if not bool(company.get("active", 1)):
            continue

        provider_key = str(company.get("provider") or "").strip().casefold()
        board_id = str(company.get("board_id") or "").strip()
        company_name = str(
            company.get("name") or board_id or "unknown"
        ).strip()

        if provider_key not in ATS_PROVIDERS or not board_id:
            message = (
                f"Invalid registry company | company={company_name} | "
                f"provider={provider_key or 'missing'} | "
                f"board_id={board_id or 'missing'}"
            )
            _record_source_error(
                summary,
                f"Company registry:{company_name}",
                None,
                message=message,
            )
            continue

        dedupe_key = (provider_key, board_id.casefold())
        if dedupe_key in seen_boards:
            summary.skipped_duplicate_boards += 1
            logger.warning(
                "[Pipeline] Duplicate board entry skipped in run | provider=%s | "
                "company=%s | board_id=%s",
                provider_key, company_name, board_id,
            )
            continue
        seen_boards.add(dedupe_key)
        companies_to_fetch.append({
            "id": company.get("id"),
            "name": company_name,
            "provider": provider_key,
            "board_id": board_id,
        })

    for index, company in enumerate(companies_to_fetch):
        provider_key = company["provider"]
        provider_name, provider_module = ATS_PROVIDERS[provider_key]
        company_name = company["name"]
        board_id = company["board_id"]
        company_id = company["id"]
        summary.fetched_by_source.setdefault(provider_name, 0)

        if index > 0:
            time.sleep(REQUEST_DELAY)

        error_label = f"{provider_name}:{company_name} ({board_id})"
        try:
            fetched_jobs = provider_module.fetch_jobs(
                board_id, company_name=company_name
            )
        except Exception as error:  # noqa: BLE001 - isolate one company board
            detail = f"{type(error).__name__}: {error}"
            _record_source_error(summary, error_label, error)
            summary.company_fetches.append({
                "company": company_name,
                "provider": provider_key,
                "board_id": board_id,
                "fetched": 0,
                "status": "error",
                "error": detail,
            })
            if not dry_run:
                _safe_update_company_status(company_id, False, detail)
            continue

        if not isinstance(fetched_jobs, (list, tuple)):
            detail = (
                "Invalid fetch result type: "
                f"{type(fetched_jobs).__name__}, expected list"
            )
            _record_source_error(summary, error_label, None, message=detail)
            summary.company_fetches.append({
                "company": company_name,
                "provider": provider_key,
                "board_id": board_id,
                "fetched": 0,
                "status": "error",
                "error": detail,
            })
            if not dry_run:
                _safe_update_company_status(company_id, False, detail)
            continue

        if not dry_run:
            _safe_update_company_status(company_id, True, None)

        fetched_count = len(fetched_jobs)
        summary.fetched_by_source[provider_name] = (
            summary.fetched_by_source.get(provider_name, 0) + fetched_count
        )
        summary.company_fetches.append({
            "company": company_name,
            "provider": provider_key,
            "board_id": board_id,
            "fetched": fetched_count,
            "status": "ok",
            "error": None,
        })
        logger.info(
            "[Pipeline] Company board fetched | provider=%s | company=%s | "
            "board_id=%s | jobs=%d",
            provider_key, company_name, board_id, fetched_count,
        )
        _process_fetched_jobs(
            provider_name, fetched_jobs, summary, tracker, dry_run
        )


def run_ingestion(dry_run=False):
    """Fetch, normalize, validate, match and persist jobs from all sources.

    In dry-run mode the database is only read (for duplicate detection and
    active company listing) and is never initialized or written. Company
    fetch metadata is not updated. One source/company failure is recorded and
    the remaining sources/companies still run.
    """
    if not dry_run:
        database.initialize_database()

    existing_jobs = database.fetch_existing_jobs()
    tracker = DuplicateTracker(existing_jobs)
    summary = IngestionSummary(dry_run=bool(dry_run))

    for source_name, _ in SOURCE_MODULES:
        summary.fetched_by_source[source_name] = 0

    for source_name, source_module in SOURCE_MODULES:
        try:
            fetched_jobs = source_module.fetch_jobs()
        except Exception as error:  # noqa: BLE001 - isolate one source failure
            _record_source_error(summary, source_name, error)
            continue

        if not isinstance(fetched_jobs, (list, tuple)):
            _record_source_error(
                summary,
                source_name,
                None,
                message=(
                    "Invalid fetch result type: "
                    f"{type(fetched_jobs).__name__}, expected list"
                ),
            )
            continue

        summary.fetched_by_source[source_name] = len(fetched_jobs)
        logger.info(
            "[Pipeline] Source fetched | source=%s | jobs=%d",
            source_name, len(fetched_jobs),
        )
        _process_fetched_jobs(
            source_name, fetched_jobs, summary, tracker, dry_run
        )

    _fetch_ats_companies(summary, tracker, dry_run)

    logger.info(
        "[Pipeline] Completed | dry_run=%s | fetched=%s | normalized=%d | "
        "location_rejected=%d | low_match_rejected=%d | "
        "duplicate_candidates=%d | new_jobs_saved=%d | "
        "existing_jobs_updated=%d | source_errors=%d | company_boards_fetched=%d",
        summary.dry_run,
        summary.fetched_by_source,
        summary.normalized_jobs,
        summary.location_rejected,
        summary.low_match_rejected,
        summary.duplicate_candidates,
        summary.new_jobs_saved,
        summary.existing_jobs_updated,
        len(summary.source_errors),
        len(summary.company_fetches),
    )
    return summary


def format_ingestion_summary(summary):
    """Return a clear multi-line report for the ingestion summary."""
    lines = ["================================"]
    lines.append("INGESTION SUMMARY")
    lines.append("================================")
    lines.append(
        f"Mode: {'DRY RUN (no database writes)' if summary.dry_run else 'LIVE SAVE'}"
    )
    lines.append("Fetched jobs per source:")
    known_sources = {source_name for source_name, _ in SOURCE_MODULES}
    for source_name, _ in SOURCE_MODULES:
        count = summary.fetched_by_source.get(source_name, 0)
        lines.append(f"  - {source_name}: {count}")
    for source_name, count in summary.fetched_by_source.items():
        if source_name in known_sources:
            continue
        lines.append(f"  - {source_name}: {count}")
    if summary.company_fetches:
        lines.append("Company boards:")
        for item in summary.company_fetches:
            label = (
                f"{item.get('company', '')} "
                f"({item.get('provider', '')}:{item.get('board_id', '')})"
            )
            if item.get("status") == "ok":
                lines.append(
                    f"  - {label}: {item.get('fetched', 0)} fetched"
                )
            else:
                lines.append(
                    f"  - {label}: failed - {item.get('error', '')}"
                )
    lines.append(f"Normalized jobs: {summary.normalized_jobs}")
    lines.append(
        f"Location rejected: {summary.location_rejected} "
        f"(ambiguous remote for review: {summary.location_review_required})"
    )
    lines.append(f"Low-match rejected: {summary.low_match_rejected}")
    lines.append(f"Duplicate candidates: {summary.duplicate_candidates}")
    lines.append(f"Accepted candidates: {summary.accepted_candidates}")
    lines.append(f"New jobs saved: {summary.new_jobs_saved}")
    lines.append(f"Existing jobs updated: {summary.existing_jobs_updated}")
    if summary.dry_run:
        lines.append(f"Would insert: {summary.would_insert}")
        lines.append(f"Would update: {summary.would_update}")
        lines.append("Database writes: none (dry run)")
    if summary.source_errors:
        lines.append("Source errors:")
        for source_name, error in summary.source_errors.items():
            lines.append(f"  - {source_name}: {error}")
    else:
        lines.append("Source errors: none")
    lines.append("================================")
    return "\n".join(lines)
