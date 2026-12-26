from datetime import datetime
import sqlite3
from pathlib import Path

from config import DATABASE_PATH, MINIMUM_MATCH_SCORE
from database.db import get_connection
from engine.job_matcher import calculate_match_score, get_match_category


def create_database_backup():
    source_path = Path(DATABASE_PATH)
    backup_dir = source_path.parent / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backup_dir / f"{source_path.stem}_{timestamp}{source_path.suffix}"

    counter = 1
    while backup_path.exists():
        backup_path = backup_dir / (
            f"{source_path.stem}_{timestamp}_{counter}{source_path.suffix}"
        )
        counter += 1

    source = sqlite3.connect(source_path)
    target = sqlite3.connect(backup_path)

    try:
        source.backup(target)
    finally:
        target.close()
        source.close()

    return backup_path


def main():
    conn = get_connection()

    try:
        jobs = conn.execute("""
            SELECT id, title, description, skills,
                   match_score, match_category
            FROM jobs
        """).fetchall()

        changes = []

        for job in jobs:
            score = calculate_match_score(
                job["title"] or "",
                job["description"] or "",
                job["skills"] or ""
            )

            category = get_match_category(score)

            if (
                job["match_score"] != score
                or job["match_category"] != category
            ):
                changes.append({
                    "id": job["id"],
                    "title": job["title"],
                    "old_score": job["match_score"],
                    "new_score": score,
                    "old_category": job["match_category"],
                    "new_category": category,
                })

        print(f"Recalculated jobs: {len(jobs)}")

        if changes:
            backup_path = create_database_backup()
            print(f"[Backup] Created: {backup_path}")
            print("Pending score updates:")
            for change in changes:
                print(
                    f"  id={change['id']} | {change['title']} | "
                    f"{change['old_score']} ({change['old_category']}) -> "
                    f"{change['new_score']} ({change['new_category']})"
                )

            conn.executemany("""
                UPDATE jobs
                SET match_score = ?,
                    match_category = ?
                WHERE id = ?
            """, [
                (
                    change["new_score"],
                    change["new_category"],
                    change["id"],
                )
                for change in changes
            ])
            conn.commit()
            print(f"Rows updated: {len(changes)}")
        else:
            print("No score changes needed; database was not modified.")

        results = conn.execute("""
            SELECT title, company, location,
                   match_score, match_category
            FROM jobs
            ORDER BY match_score DESC, id ASC
        """).fetchall()

        print("\nUPDATED JOBS:")
        for row in results:
            print(dict(row))

        relevant = sum(
            1 for row in results
            if row["match_score"] >= MINIMUM_MATCH_SCORE
        )
        print(
            f"\nRelevant jobs (>= {MINIMUM_MATCH_SCORE}): {relevant}"
        )

    finally:
        conn.close()


if __name__ == "__main__":
    main()
