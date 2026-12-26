
import requests
import json

API_URL = "https://mcp.youth4work.com/api/v1/public/tools"

headers = {"Content-Type": "application/json"}

cities = ["Nagpur", "Pune", "Hyderabad"]
queries = ["Developer", "Backend", "PHP", "Software"]

for city in cities:
    for query in queries:
        try:
            response = requests.post(
                f"{API_URL}/search_jobs",
                json={
                    "query": query,
                    "city": city,
                    "type": "full-time",
                    "page": 1
                },
                headers=headers,
                timeout=30
            )

            response.raise_for_status()
            data = response.json()

            jobs = data.get("results", [])

            print(
                f"{city:12} | {query:10} | "
                f"Results: {len(jobs)} | "
                f"hasMore: {data.get('hasMore')}"
            )

            if jobs:
                print("\nFIRST JOB:")
                print(json.dumps(jobs[0], indent=2))
                print("-" * 60)

        except requests.RequestException as error:
            print(f"ERROR: {city} | {query} | {error}")

print("\nSearch test completed.")
