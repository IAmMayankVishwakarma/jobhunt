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
            "apply_url": "https://example.test/apply/101",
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

    def test_save_job_persists_and_updates_apply_url_without_resetting_status(self):
        db.initialize_database()

        job = self._sample_job("greenhouse_101")
        job["source"] = "Greenhouse"
        job["apply_url"] = "https://job-boards.eu.greenhouse.io/groww/jobs/101/apply-v1"
        self.assertEqual(db.save_job_with_status(job), "inserted")

        conn = db.get_connection()
        try:
            row = conn.execute(
                "SELECT apply_url, status FROM jobs WHERE external_id = ?",
                ("greenhouse_101",),
            ).fetchone()
            self.assertEqual(
                row["apply_url"],
                "https://job-boards.eu.greenhouse.io/groww/jobs/101/apply-v1",
            )
            self.assertEqual(row["status"], "discovered")
            conn.execute(
                "UPDATE jobs SET status = 'applied' WHERE external_id = ?",
                ("greenhouse_101",),
            )
            conn.commit()
        finally:
            conn.close()

        updated = dict(job)
        updated["title"] = "Senior Laravel Developer"
        updated["apply_url"] = (
            "https://job-boards.eu.greenhouse.io/groww/jobs/101/apply-v2"
        )
        self.assertEqual(db.save_job_with_status(updated), "updated")

        conn = db.get_connection()
        try:
            row = conn.execute(
                "SELECT title, apply_url, status FROM jobs WHERE external_id = ?",
                ("greenhouse_101",),
            ).fetchone()
            self.assertEqual(row["title"], "Senior Laravel Developer")
            self.assertEqual(
                row["apply_url"],
                "https://job-boards.eu.greenhouse.io/groww/jobs/101/apply-v2",
            )
            self.assertEqual(row["status"], "applied")
        finally:
            conn.close()

    def test_repeated_saves_preserve_apply_url_when_incoming_is_empty_or_missing(self):
        db.initialize_database()

        job = self._sample_job("greenhouse_202")
        job["apply_url"] = "https://boards.test/apply-v1"
        self.assertEqual(db.save_job_with_status(job), "inserted")

        conn = db.get_connection()
        try:
            row = conn.execute(
                "SELECT apply_url, status FROM jobs WHERE external_id = ?",
                ("greenhouse_202",),
            ).fetchone()
            self.assertEqual(row["apply_url"], "https://boards.test/apply-v1")
            self.assertEqual(row["status"], "discovered")
            conn.execute(
                "UPDATE jobs SET status = 'applied' WHERE external_id = ?",
                ("greenhouse_202",),
            )
            conn.commit()
        finally:
            conn.close()

        updated = dict(job)
        updated["apply_url"] = "https://boards.test/apply-v2"
        self.assertEqual(db.save_job_with_status(updated), "updated")

        empty = dict(updated)
        empty["apply_url"] = ""
        self.assertEqual(db.save_job_with_status(empty), "updated")

        missing = dict(updated)
        missing.pop("apply_url")
        self.assertEqual(db.save_job_with_status(missing), "updated")

        conn = db.get_connection()
        try:
            row = conn.execute(
                "SELECT apply_url, status FROM jobs WHERE external_id = ?",
                ("greenhouse_202",),
            ).fetchone()
            self.assertEqual(row["apply_url"], "https://boards.test/apply-v2")
            self.assertEqual(row["status"], "applied")
        finally:
            conn.close()

        new_job = self._sample_job("greenhouse_203")
        new_job.pop("apply_url")
        self.assertEqual(db.save_job_with_status(new_job), "inserted")

        conn = db.get_connection()
        try:
            row = conn.execute(
                "SELECT apply_url FROM jobs WHERE external_id = ?",
                ("greenhouse_203",),
            ).fetchone()
            self.assertEqual(row["apply_url"], "")
        finally:
            conn.close()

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
            "apply_url",
        ]:
            self.assertIn(required, columns)

        conn = db.get_connection()
        try:
            migrated = conn.execute(
                "SELECT apply_url, status FROM jobs WHERE external_id = ?",
                ("youth4work_1",),
            ).fetchone()
            self.assertEqual(migrated["apply_url"], "")
            self.assertEqual(migrated["status"], "applied")
        finally:
            conn.close()

        updated = self._sample_job("youth4work_1")
        updated["title"] = "Updated title"
        self.assertEqual(db.save_job_with_status(updated), "updated")

        rows = db.fetch_existing_jobs()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["title"], "Updated title")
        self.assertEqual(row["status"], "applied")
        self.assertEqual(row["location"], "Nagpur")
        conn = db.get_connection()
        try:
            migrated = conn.execute(
                "SELECT apply_url FROM jobs WHERE external_id = ?",
                ("youth4work_1",),
            ).fetchone()
            self.assertEqual(
                migrated["apply_url"], "https://example.test/apply/101"
            )
        finally:
            conn.close()

        second = self._sample_job("youth4work_2")
        self.assertEqual(db.save_job_with_status(second), "inserted")
        self.assertEqual(len(db.fetch_existing_jobs()), 2)

        companies = db.list_companies()
        self.assertEqual(len(companies), 3)
        self.assertEqual(
            {company["provider"] for company in companies},
            {"greenhouse", "lever", "ashby"},
        )
        self.assertEqual(rows[0]["title"], "Updated title")

    def test_company_registry_seeds_verified_boards_and_preserves_state(self):
        db.initialize_database()
        companies = db.list_companies()
        by_provider = {company["provider"]: company for company in companies}

        self.assertEqual(len(companies), 3)
        self.assertEqual(by_provider["greenhouse"]["board_id"], "groww")
        self.assertEqual(by_provider["lever"]["board_id"], "meesho")
        self.assertEqual(by_provider["ashby"]["board_id"], "supabase")
        expected_urls = {
            "greenhouse": "https://groww.in/careers",
            "lever": "https://www.meesho.io/jobs",
            "ashby": "https://supabase.com/careers",
        }
        for provider, company in by_provider.items():
            self.assertEqual(company["careers_url"], expected_urls[provider])
            self.assertTrue(company["active"])
            self.assertTrue(company["verification_url"])
            self.assertTrue(company["verification_evidence"])
            self.assertTrue(company["verified_at"])
            self.assertIsNone(company["last_error"])

        groww_id = by_provider["greenhouse"]["id"]
        self.assertTrue(db.disable_company(groww_id))
        db.initialize_database()

        self.assertEqual(len(db.list_companies()), 3)
        groww = next(
            company
            for company in db.list_companies()
            if company["provider"] == "greenhouse"
        )
        self.assertEqual(groww["active"], 0)

    def test_company_registry_add_update_disable_and_list(self):
        db.initialize_database()
        new_id = db.add_company(
            "Acme",
            "https://acme.test/careers",
            "Greenhouse",
            "acme",
            verification_url="https://boards.greenhouse.io/acme",
            verification_evidence="Official careers page linked to board.",
            verified_at="2026-12-26",
        )
        self.assertIsInstance(new_id, int)

        added = next(
            company
            for company in db.list_companies()
            if company["id"] == new_id
        )
        self.assertEqual(added["name"], "Acme")
        self.assertEqual(added["provider"], "greenhouse")
        self.assertEqual(added["board_id"], "acme")
        self.assertEqual(added["active"], 1)
        self.assertEqual(
            added["verification_evidence"],
            "Official careers page linked to board.",
        )

        self.assertTrue(db.update_company(
            new_id,
            name="Acme Corp",
            careers_url="https://acme.test/jobs",
            provider="lever",
            board_id="acme-lever",
        ))
        updated = next(
            company
            for company in db.list_companies()
            if company["id"] == new_id
        )
        self.assertEqual(updated["name"], "Acme Corp")
        self.assertEqual(updated["careers_url"], "https://acme.test/jobs")
        self.assertEqual(updated["provider"], "lever")
        self.assertEqual(updated["board_id"], "acme-lever")

        self.assertTrue(db.disable_company(new_id))
        active_ids = {
            company["id"] for company in db.list_companies(active_only=True)
        }
        all_ids = {company["id"] for company in db.list_companies()}
        self.assertNotIn(new_id, active_ids)
        self.assertIn(new_id, all_ids)
        self.assertFalse(db.disable_company(999999))

        with self.assertRaises(ValueError):
            db.add_company("Bad", "https://bad.test", "unknown", "board")
        with self.assertRaises(ValueError):
            db.add_company("", "https://bad.test", "lever", "board")
        with self.assertRaises(ValueError):
            db.update_company(new_id, unsupported_field="x")

    def test_company_fetch_status_tracks_checked_success_and_error_timestamps(self):
        db.initialize_database()
        groww = next(
            company
            for company in db.list_companies()
            if company["provider"] == "greenhouse"
        )
        company_id = groww["id"]

        self.assertTrue(db.update_company_fetch_status(
            company_id,
            success=False,
            error="HTTPError: HTTP 503",
            checked_at="2026-12-26T10:00:00+00:00",
        ))
        row = next(
            company
            for company in db.list_companies()
            if company["id"] == company_id
        )
        self.assertEqual(row["last_checked_at"], "2026-12-26T10:00:00+00:00")
        self.assertIsNone(row["last_success_at"])
        self.assertEqual(row["last_error"], "HTTPError: HTTP 503")

        self.assertTrue(db.update_company_fetch_status(
            company_id,
            success=True,
            checked_at="2026-12-26T11:00:00+00:00",
        ))
        row = next(
            company
            for company in db.list_companies()
            if company["id"] == company_id
        )
        self.assertEqual(row["last_checked_at"], "2026-12-26T11:00:00+00:00")
        self.assertEqual(row["last_success_at"], "2026-12-26T11:00:00+00:00")
        self.assertIsNone(row["last_error"])

        db.update_company_fetch_status(
            company_id,
            success=False,
            error="Timeout: request timed out",
            checked_at="2026-12-26T12:00:00+00:00",
        )
        row = next(
            company
            for company in db.list_companies()
            if company["id"] == company_id
        )
        self.assertEqual(row["last_checked_at"], "2026-12-26T12:00:00+00:00")
        self.assertEqual(row["last_success_at"], "2026-12-26T11:00:00+00:00")
        self.assertEqual(row["last_error"], "Timeout: request timed out")

    def test_list_companies_read_only_fallback_does_not_create_database(self):
        missing_path = os.path.join(self.tempdir.name, "missing-companies.db")
        with patch.object(db, "DATABASE_PATH", missing_path):
            companies = db.list_companies(active_only=True, read_only=True)
            all_rows = db.list_companies(read_only=True)

            self.assertEqual(len(companies), 3)
            self.assertEqual(
                {company["provider"] for company in companies},
                {"greenhouse", "lever", "ashby"},
            )
            self.assertTrue(all(company["active"] for company in companies))
            self.assertEqual(all_rows, [])
            self.assertFalse(os.path.exists(missing_path))

        db.initialize_database()
        before_bytes = Path(self.db_path).read_bytes()
        before_mtime = Path(self.db_path).stat().st_mtime_ns
        rows = db.list_companies(active_only=True, read_only=True)
        after_bytes = Path(self.db_path).read_bytes()
        after_mtime = Path(self.db_path).stat().st_mtime_ns

        self.assertEqual(len(rows), 3)
        self.assertEqual(before_bytes, after_bytes)
        self.assertEqual(before_mtime, after_mtime)


if __name__ == "__main__":
    unittest.main()
