import requests
import json

url = "https://remotive.com/api/remote-jobs"

response = requests.get(
    url,
    params={"search": "PHP"},
    timeout=30
)

print("HTTP STATUS:", response.status_code)

response.raise_for_status()

data = response.json()
jobs = data.get("jobs", [])

print("\nTOTAL JOBS:", len(jobs))

for index, job in enumerate(jobs[:5], start=1):

    print(f"\n========== JOB {index} ==========")

    print("ID:", job.get("id"))
    print("TITLE:", job.get("title"))
    print("COMPANY:", job.get("company_name"))
    print("LOCATION:", repr(job.get("candidate_required_location")))
    print("TAGS:", job.get("tags"))

    description = job.get("description") or ""
    print("DESCRIPTION:", description[:500])

    print("URL:", job.get("url"))