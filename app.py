
from config import MINIMUM_MATCH_SCORE
from database.db import initialize_database, save_job
from logging_config import configure_logging
from sources.youth4work import fetch_jobs
from engine.job_matcher import (
    calculate_match_score,
    get_match_category
)


def main():

    configure_logging()
    initialize_database()

    print("\n================================")
    print("       MAYANK AI JOB HUNTER")
    print("================================\n")

    jobs = fetch_jobs()

    print(f"\nFetched jobs: {len(jobs)}\n")

    saved_count = 0

    for index, job in enumerate(jobs, 1):

        title = job.get("title", "")
        description = job.get("description", "")
        skills = job.get("skills", "")

        score = calculate_match_score(
            title,
            description,
            skills,
        )

        category = get_match_category(score)

        job["match_score"] = score
        job["match_category"] = category

        # Ignore jobs below the configured relevance threshold
        if score < MINIMUM_MATCH_SCORE:
            continue

        if save_job(job):
            saved_count += 1

        print(f"{index}. {title}")
        print(f"Company: {job.get('company', 'Unknown')}")
        print(f"Location: {job.get('location', 'Unknown')}")
        print(f"Skills: {skills}")
        print(
    f"Experience: "
    f"{job.get('experience_required') or 'Not disclosed'}")
        print(f"Salary: {job.get('salary') or 'Not disclosed'}")
        print(f"Match: {score}/100 - {category}")
        print(f"Source: {job.get('source', 'Unknown')}")
        print(f"Apply: {job.get('url') or job.get('job_url')}")
        print("-" * 60)

    print("\n================================")
    print(f"Fetched: {len(jobs)}")
    print(f"Saved/Updated: {saved_count}")
    print("Job Hunter completed.")
    print("================================")


if __name__ == "__main__":
    main()
