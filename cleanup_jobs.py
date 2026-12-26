
from database.db import get_connection
from engine.job_matcher import calculate_match_score, get_match_category

def main():
    conn = get_connection()

    try:
        jobs = conn.execute("""
            SELECT id, title, description, skills
            FROM jobs
        """).fetchall()

        updated = 0

        for job in jobs:
            full_text = (
                f"{job['description'] or ''} "
                f"{job['skills'] or ''}"
            )

            score = calculate_match_score(
                job["title"] or "",
                full_text
            )

            category = get_match_category(score)

            conn.execute("""
                UPDATE jobs
                SET match_score = ?,
                    match_category = ?
                WHERE id = ?
            """, (score, category, job["id"]))

            updated += 1

        conn.commit()

        print(f"Recalculated jobs: {updated}")

        results = conn.execute("""
            SELECT title, company, location,
                   match_score, match_category
            FROM jobs
            ORDER BY match_score DESC
        """).fetchall()

        print("\nUPDATED JOBS:")
        for row in results:
            print(dict(row))

        relevant = sum(1 for row in results if row["match_score"] >= 40)
        print(f"\nRelevant jobs (40+): {relevant}")

    finally:
        conn.close()

if __name__ == "__main__":
    main()

