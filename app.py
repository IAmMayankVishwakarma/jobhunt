import sys

from engine.pipeline import format_ingestion_summary, run_ingestion
from logging_config import configure_logging


def main(argv=None):
    configure_logging()

    args = list(sys.argv[1:] if argv is None else argv)
    unknown_args = [arg for arg in args if arg != "--dry-run"]
    if unknown_args:
        print(f"Unknown option(s): {' '.join(unknown_args)}")
        print("Usage: python app.py [--dry-run]")
        return 2

    dry_run = "--dry-run" in args

    print("\n================================")
    print("       MAYANK AI JOB HUNTER")
    print("================================")
    if dry_run:
        print("DRY RUN: no database writes will be made.")
    print()

    summary = run_ingestion(dry_run=dry_run)

    total_fetched = sum(summary.fetched_by_source.values())
    print(f"\nFetched jobs: {total_fetched}\n")

    for index, job in enumerate(summary.accepted_jobs, 1):
        print(f"{index}. {job.get('title', '')}")
        print(f"Company: {job.get('company', 'Unknown')}")
        print(f"Location: {job.get('location', 'Unknown')}")
        print(f"Skills: {job.get('skills', '')}")
        print(
            "Experience: "
            f"{job.get('experience_required') or 'Not disclosed'}"
        )
        print(f"Salary: {job.get('salary') or 'Not disclosed'}")
        print(
            f"Match: {job.get('match_score', 0)}/100 - "
            f"{job.get('match_category', 'Not Relevant')}"
        )
        print(f"Source: {job.get('source', 'Unknown')}")
        print(f"Action: {job.get('planned_action', 'accepted')}")
        print(f"Apply: {job.get('job_url') or ''}")
        print("-" * 60)

    print()
    print(format_ingestion_summary(summary))
    print("Job Hunter completed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
