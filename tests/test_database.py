import os
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from database import db


class DatabaseInterfaceTests(unittest.TestCase):

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.db_path = os.path.join(self.tempdir.name, "jobs.db")
        path_patcher = patch.object(db, "DATABASE_PATH", self.db_path)
        path_patcher.start()
        self.addCleanup(path_patcher.stop)

    def _sample_job(self, external_id="youth4work_101"):
        return {
            "external_id": external_id,
            "title": "PHP Developer",
            "company": "Acme",
            "location": "Nagpur",
            "description": "Build PHP apps",
            "skills": "PHP, MySQL",
            "job_url": "https://example.test/jobs/101",
            "source": "Youth4work",
            "experience_required": "2-4 years",
            "employment_type": "full-time",
            "salary": "5 LPA",
            "salary_min": 500000,
            "salary_max": 800000,
            "is_remote": False,
            "match_score": 80,
            "match_category": "Strong Match",
        }

    def test_save_job_with_status_distinguishes_insert_and_update(self):
        db.initialize_database()

        self.assertEqual(db.save_job_with_status(self._sample_job()), "inserted")

        conn = db.get_connection()
        try:
            conn.execute(
                "UPDATE jobs SET status = 'applied' WHERE external_id = ?",
                ("youth4work_101",),
            )
            conn.commit()
        finally:
            conn.close()

        updated = self._sample_job()
        updated["title"] = "Senior PHP Developer"
        updated["match_score"] = 90
        updated["match_category"] = "Strong Match"
        self.assertEqual(db.save_job_with_status(updated), "updated")

        existing = db.fetch_existing_jobs()
        self.assertEqual(len(existing), 1)
        self.assertEqual(existing[0]["title"], "Senior PHP Developer")
        self.assertEqual(existing[0]["status"], "applied")

        self.assertTrue(db.save_job(updated))
        self.assertFalse(db.save_job({"title": "No identity"}))

    def test_fetch_existing_jobs_is_read_only_and_does_not_create_database(self):
        missing_path = os.path.join(self.tempdir.name, "missing.db")
        with patch.object(db, "DATABASE_PATH", missing_path):
            self.assertEqual(db.fetch_existing_jobs(), [])
            self.assertFalse(os.path.exists(missing_path))

        db.initialize_database()
        db.save_job_with_status(self._sample_job())

        before_bytes = Path(self.db_path).read_bytes()
        before_mtime = Path(self.db_path).stat().st_mtime_ns
        rows = db.fetch_existing_jobs()
        after_bytes = Path(self.db_path).read_bytes()
        after_mtime = Path(self.db_path).stat().st_mtime_ns

        self.assertEqual(len(rows), 1)
        self.assertEqual(before_bytes, after_bytes)
        self.assertEqual(before_mtime, after_mtime)

    def test_existing_database_migration_and_status_are_preserved(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                external_id TEXT UNIQUE,
                title TEXT,
                company TEXT,
                location TEXT,
                description TEXT,
                job_url TEXT,
                source TEXT,
                match_score INTEGER DEFAULT 0,
                status TEXT DEFAULT 'discovered',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            INSERT INTO jobs (
                external_id, title, company, location, description,
                job_url, source, match_score, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "youth4work_1", "Old title", "Acme", "Nagpur", "Old desc",
            "https://old.test/1", "Youth4work", 70, "applied",
        ))
        conn.commit()
        conn.close()

        db.initialize_database()

        conn = db.get_connection()
        try:
            columns = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(jobs)").fetchall()
            }
        finally:
            conn.close()

        for required in [
            "skills", "experience_required", "employment_type", "salary",
            "salary_min", "salary_max", "is_remote", "match_category",
        ]:
            self.assertIn(required, columns)

        updated = self._sample_job("youth4work_1")
        updated["title"] = "Updated title"
        self.assertEqual(db.save_job_with_status(updated), "updated")

        rows = db.fetch_existing_jobs()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["title"], "Updated title")
        self.assertEqual(row["status"], "applied")
        self.assertEqual(row["location"], "Nagpur")

        second = self._sample_job("youth4work_2")
        self.assertEqual(db.save_job_with_status(second), "inserted")
        self.assertEqual(len(db.fetch_existing_jobs()), 2)


if __name__ == "__main__":
    unittest.main()
