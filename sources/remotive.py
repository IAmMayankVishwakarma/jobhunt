import requests
from bs4 import BeautifulSoup

API_URL = "https://remotive.com/api/remote-jobs"

SEARCH_TERMS = [
    "PHP",
    "Laravel",
    "PHP Developer",
    "Laravel Developer",
    "Backend Developer"
]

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

    headers = {
        "User-Agent": "MayankAIJobHunter/1.0"
    }

    collected = {}

    for term in SEARCH_TERMS:

        try:

            response = requests.get(
                API_URL,
                params={"search": term},
                headers=headers,
                timeout=30
            )

            response.raise_for_status()

            jobs = response.json().get("jobs", [])

            print(f"[{term}] Found: {len(jobs)}")

            for job in jobs:

                job_id = str(job.get("id") or job.get("url"))

                if not job_id:
                    continue

                score = calculate_score(job)

                if score < 30:
                    continue

                if not location_eligible(job):
                    continue

                job["match_score"] = score

                collected[job_id] = job

        except requests.RequestException as error:

            print(f"Error searching {term}: {error}")

    results = list(collected.values())

    results.sort(
        key=lambda item: item["match_score"],
        reverse=True
    )

    return results