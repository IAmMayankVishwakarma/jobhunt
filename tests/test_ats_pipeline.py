import os
import sqlite3
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import call, patch

from database import db
from engine import pipeline


class AtsPipelineTests(unittest.TestCase):

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.db_path = os.path.join(self.tempdir.name, "jobs.db")
        path_patcher = patch.object(db, "DATABASE_PATH", self.db_path)
        path_patcher.start()
        self.addCleanup(path_patcher.stop)

    def _company(self, company_id, name, provider, board_id):
        return {
            "id": company_id,
            "name": name,
            "provider": provider,
            "board_id": board_id,
            "active": 1,
        }

    def _raw(
        self,
        external_id,
        *,
        title="Laravel Developer",
        company="Acme",
        location="Pune",
        description="Build Laravel APIs with PHP and MySQL",
        skills="PHP, Laravel, MySQL",
        job_url="https://example.test/jobs/1",
        is_remote=False,
        **overrides,
    ):
        raw = {
            "external_id": external_id,
            "title": title,
            "company": company,
            "location": location,
            "description": description,
            "skills": skills,
            "job_url": job_url,
            "employment_type": "full-time",
            "salary": "5 LPA",
            "salary_min": None,
            "salary_max": None,
            "is_remote": is_remote,
        }
        raw.update(overrides)
        return raw

    def _youth_raw(self):
        return {
            "external_id": "youth4work_101",
            "title": "PHP Developer",
            "company": "YouthCo",
            "location": "Nagpur",
            "description": "Build PHP apps",
            "skills": "PHP, MySQL",
            "url": "https://youth.test/jobs/101",
            "source": "Youth4work",
            "experience_required": "2-4 years",
            "employment_type": "full-time",
            "salary": "5 LPA",
            "salary_min": 500000,
            "salary_max": 800000,
            "is_remote": False,
        }

    def _remotive_raw(self):
        return {
            "id": 501,
            "title": "Laravel Developer",
            "company_name": "RemoteCo",
            "candidate_required_location": "India",
            "description": "<p>Build Laravel and PHP APIs</p>",
            "tags": ["Laravel", "PHP"],
            "url": "https://remotive.test/job/501",
            "job_type": "full_time",
            "salary": "$80k",
        }

    def _fetch_patch(self, module, behavior):
        if behavior is None:
            return patch.object(module, "fetch_jobs", return_value=[])
        if isinstance(behavior, BaseException):
            return patch.object(module, "fetch_jobs", side_effect=behavior)
        if callable(behavior):
            return patch.object(module, "fetch_jobs", side_effect=behavior)
        return patch.object(module, "fetch_jobs", return_value=behavior)

    def _run(
        self,
        companies,
        *,
        youth_jobs=None,
        remotive_jobs=None,
        greenhouse_jobs=None,
        lever_jobs=None,
        ashby_jobs=None,
        dry_run=False,
    ):
        with ExitStack() as stack:
            stack.enter_context(patch.object(
                pipeline.youth4work,
                "fetch_jobs",
                return_value=list(youth_jobs or []),
            ))
            stack.enter_context(patch.object(
                pipeline.remotive,
                "fetch_jobs",
                return_value=list(remotive_jobs or []),
            ))
            stack.enter_context(self._fetch_patch(
                pipeline.greenhouse, greenhouse_jobs
            ))
            stack.enter_context(self._fetch_patch(
                pipeline.lever, lever_jobs
            ))
            stack.enter_context(self._fetch_patch(
                pipeline.ashby, ashby_jobs
            ))
            stack.enter_context(patch.object(
                pipeline.database,
                "list_companies",
                return_value=list(companies),
            ))
            stack.enter_context(patch.object(pipeline.time, "sleep"))
            return pipeline.run_ingestion(dry_run=dry_run)

    def _companies(self):
        db.initialize_database()
        return db.list_companies()

    def _db_rows(self):
        conn = db.get_connection()
        try:
            return [
                dict(row)
                for row in conn.execute(
                    "SELECT * FROM jobs ORDER BY external_id"
                ).fetchall()
            ]
        finally:
            conn.close()

    def test_all_three_ats_providers_integrate_and_save_common_fields(self):
        companies = self._companies()
        gh_job = self._raw(
            "101",
            company="Groww",
            location="Pune",
            job_url="https://job-boards.eu.greenhouse.io/groww/jobs/101",
            apply_url="https://job-boards.eu.greenhouse.io/groww/jobs/101/apply",
            department="Engineering",
        )
        lv_job = self._raw(
            "meesho_201",
            title="PHP Developer",
            company="Meesho",
            location="Pune; India",
            job_url="https://jobs.lever.co/meesho/201",
            apply_url="https://jobs.lever.co/meesho/201/apply",
            salary="INR 8L - 12L",
            source_extra="ignored",
        )
        ash_job = self._raw(
            "supabase_301",
            title="React Developer",
            company="Supabase",
            location="Remote, India; Pune, India",
            description="Build React and Node.js APIs",
            skills="React, Node.js, REST API",
            job_url="https://jobs.ashbyhq.com/supabase/301",
            apply_url="https://jobs.ashbyhq.com/supabase/301/apply",
            salary="INR 10L - 20L",
            salary_min=1000000,
            salary_max=2000000,
            is_remote=True,
        )

        summary = self._run(
            companies,
            greenhouse_jobs=[gh_job],
            lever_jobs=[lv_job],
            ashby_jobs=[ash_job],
        )

        self.assertEqual(
            summary.fetched_by_source,
            {
                "Youth4work": 0,
                "Remotive": 0,
                "Greenhouse": 1,
                "Lever": 1,
                "Ashby": 1,
            },
        )
        self.assertEqual(summary.normalized_jobs, 3)
        self.assertEqual(summary.accepted_candidates, 3)
        self.assertEqual(summary.new_jobs_saved, 3)
        self.assertEqual(summary.existing_jobs_updated, 0)
        self.assertEqual(summary.source_errors, {})
        self.assertEqual(len(summary.company_fetches), 3)
        self.assertTrue(
            all(item["status"] == "ok" for item in summary.company_fetches)
        )

        rows = {row["external_id"]: row for row in self._db_rows()}
        self.assertEqual(
            set(rows),
            {
                "greenhouse_101",
                "lever_meesho_201",
                "ashby_supabase_301",
            },
        )
        gh_row = rows["greenhouse_101"]
        self.assertEqual(gh_row["source"], "Greenhouse")
        self.assertEqual(gh_row["company"], "Groww")
        self.assertEqual(gh_row["location"], "Pune")
        self.assertEqual(gh_row["employment_type"], "full-time")
        self.assertEqual(
            gh_row["job_url"],
            "https://job-boards.eu.greenhouse.io/groww/jobs/101",
        )
        self.assertEqual(
            gh_row["apply_url"],
            "https://job-boards.eu.greenhouse.io/groww/jobs/101/apply",
        )
        self.assertEqual(gh_row["is_remote"], 0)

        lv_row = rows["lever_meesho_201"]
        self.assertEqual(lv_row["source"], "Lever")
        self.assertEqual(lv_row["company"], "Meesho")
        self.assertEqual(
            lv_row["apply_url"],
            "https://jobs.lever.co/meesho/201/apply",
        )
        self.assertEqual(lv_row["salary"], "INR 8L - 12L")
        self.assertEqual(lv_row["is_remote"], 0)

        ash_row = rows["ashby_supabase_301"]
        self.assertEqual(ash_row["source"], "Ashby")
        self.assertEqual(ash_row["company"], "Supabase")
        self.assertEqual(
            ash_row["apply_url"],
            "https://jobs.ashbyhq.com/supabase/301/apply",
        )
        self.assertEqual(ash_row["salary"], "INR 10L - 20L")
        self.assertEqual(ash_row["salary_min"], 1000000.0)
        self.assertEqual(ash_row["salary_max"], 2000000.0)
        self.assertEqual(ash_row["is_remote"], 1)
        self.assertGreaterEqual(ash_row["match_score"], 70)

        registry_rows = db.list_companies()
        for company in registry_rows:
            self.assertIsNotNone(company["last_checked_at"])
            self.assertIsNotNone(company["last_success_at"])
            self.assertIsNone(company["last_error"])

    def test_one_company_failure_does_not_prevent_other_companies(self):
        companies = [
            self._company(1, "Groww", "greenhouse", "groww"),
            self._company(2, "Elastic", "greenhouse", "elastic"),
            self._company(3, "Meesho", "lever", "meesho"),
        ]
        gh_job = self._raw(
            "202",
            title="PHP Developer",
            company="Elastic",
            location="Pune",
            job_url="https://boards.greenhouse.test/elastic/202",
        )
        lv_job = self._raw(
            "meesho_203",
            title="Node.js Developer",
            company="Meesho",
            location="Hyderabad",
            skills="Node.js, JavaScript, REST API",
            job_url="https://jobs.lever.co/meesho/203",
        )

        def greenhouse_fetch(board_id, company_name=""):
            if board_id == "groww":
                raise RuntimeError("greenhouse board down")
            return [gh_job]

        summary = self._run(
            companies,
            greenhouse_jobs=greenhouse_fetch,
            lever_jobs=[lv_job],
        )

        self.assertEqual(summary.new_jobs_saved, 2)
        self.assertEqual(summary.normalized_jobs, 2)
        self.assertIn("Greenhouse:Groww (groww)", summary.source_errors)
        self.assertIn(
            "RuntimeError: greenhouse board down",
            summary.source_errors["Greenhouse:Groww (groww)"],
        )
        self.assertNotIn("Greenhouse:Elastic (elastic)", summary.source_errors)
        self.assertNotIn("Lever:Meesho (meesho)", summary.source_errors)
        statuses = {
            (item["provider"], item["board_id"]): item["status"]
            for item in summary.company_fetches
        }
        self.assertEqual(statuses[("greenhouse", "groww")], "error")
        self.assertEqual(statuses[("greenhouse", "elastic")], "ok")
        self.assertEqual(statuses[("lever", "meesho")], "ok")

        rows = self._db_rows()
        self.assertEqual(
            {row["external_id"] for row in rows},
            {"greenhouse_202", "lever_meesho_203"},
        )
        companies_by_board = {
            company["board_id"]: company for company in db.list_companies()
        }
        self.assertEqual(
            companies_by_board["groww"]["last_error"],
            "RuntimeError: greenhouse board down",
        )
        self.assertIsNotNone(companies_by_board["groww"]["last_checked_at"])
        self.assertIsNone(companies_by_board["groww"]["last_success_at"])
        self.assertIsNone(companies_by_board["meesho"]["last_error"])

    def test_ats_failure_does_not_prevent_youth4work_or_remotive(self):
        companies = [
            self._company(1, "Groww", "greenhouse", "groww"),
            self._company(2, "Meesho", "lever", "meesho"),
            self._company(3, "Supabase", "ashby", "supabase"),
        ]
        summary = self._run(
            companies,
            youth_jobs=[self._youth_raw()],
            remotive_jobs=[self._remotive_raw()],
            greenhouse_jobs=RuntimeError("greenhouse unavailable"),
            lever_jobs=RuntimeError("lever unavailable"),
            ashby_jobs=RuntimeError("ashby unavailable"),
        )

        self.assertEqual(summary.new_jobs_saved, 2)
        self.assertEqual(
            {row["source"] for row in self._db_rows()},
            {"Youth4work", "Remotive"},
        )
        self.assertEqual(len(summary.source_errors), 3)
        self.assertTrue(
            all("unavailable" in error
                for error in summary.source_errors.values())
        )
        report = pipeline.format_ingestion_summary(summary)
        self.assertIn("Source errors:", report)
        self.assertIn("Greenhouse:Groww (groww)", report)
        self.assertIn("failed - RuntimeError: ashby unavailable", report)

    def test_registry_failure_does_not_stop_existing_sources(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(
                pipeline.youth4work,
                "fetch_jobs",
                return_value=[self._youth_raw()],
            ))
            stack.enter_context(patch.object(
                pipeline.remotive,
                "fetch_jobs",
                return_value=[],
            ))
            stack.enter_context(patch.object(
                pipeline.database,
                "list_companies",
                side_effect=RuntimeError("registry unavailable"),
            ))
            summary = pipeline.run_ingestion()

        self.assertEqual(summary.new_jobs_saved, 1)
        self.assertEqual(
            summary.source_errors["Company registry"],
            "RuntimeError: registry unavailable",
        )
        self.assertEqual(len(self._db_rows()), 1)

    def test_no_repeated_board_fetch_in_one_run(self):
        companies = [
            self._company(1, "Groww", "greenhouse", "groww"),
            self._company(2, "Groww Duplicate", "greenhouse", "GROWW"),
        ]
        with ExitStack() as stack:
            stack.enter_context(patch.object(
                pipeline.youth4work, "fetch_jobs", return_value=[]
            ))
            stack.enter_context(patch.object(
                pipeline.remotive, "fetch_jobs", return_value=[]
            ))
            gh_mock = stack.enter_context(patch.object(
                pipeline.greenhouse, "fetch_jobs", return_value=[]
            ))
            lever_mock = stack.enter_context(patch.object(
                pipeline.lever, "fetch_jobs", return_value=[]
            ))
            ashby_mock = stack.enter_context(patch.object(
                pipeline.ashby, "fetch_jobs", return_value=[]
            ))
            stack.enter_context(patch.object(
                pipeline.database,
                "list_companies",
                return_value=companies,
            ))
            stack.enter_context(patch.object(pipeline.time, "sleep"))
            summary = pipeline.run_ingestion()

        gh_mock.assert_called_once_with("groww", company_name="Groww")
        lever_mock.assert_not_called()
        ashby_mock.assert_not_called()
        self.assertEqual(summary.skipped_duplicate_boards, 1)
        self.assertEqual(summary.fetched_by_source["Greenhouse"], 0)

    def test_ats_uses_common_matcher_inputs_and_threshold_70(self):
        companies = [self._company(1, "Groww", "greenhouse", "groww")]
        raw_jobs = [
            self._raw(
                "301",
                title="Laravel Developer",
                description="Build APIs",
                skills="PHP, Laravel, MySQL",
                job_url="https://example.test/301",
            ),
            self._raw(
                "302",
                title="PHP Developer",
                description="Build APIs",
                skills="PHP, MySQL",
                job_url="https://example.test/302",
            ),
        ]

        with patch.object(
            pipeline.job_matcher,
            "calculate_match_score",
            side_effect=[70, 69],
        ) as score_mock:
            summary = self._run(companies, greenhouse_jobs=raw_jobs)

        self.assertEqual(
            score_mock.call_args_list,
            [
                call(
                    "Laravel Developer",
                    "Build APIs",
                    "PHP, Laravel, MySQL",
                ),
                call("PHP Developer", "Build APIs", "PHP, MySQL"),
            ],
        )
        self.assertEqual(summary.accepted_candidates, 1)
        self.assertEqual(summary.low_match_rejected, 1)
        rows = self._db_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["external_id"], "greenhouse_301")
        self.assertEqual(rows[0]["match_score"], 70)
        self.assertEqual(rows[0]["match_category"], "Good Match")

    def test_ats_location_eligibility_applies_existing_rules(self):
        companies = [self._company(1, "Groww", "greenhouse", "groww")]
        raw_jobs = [
            self._raw(
                "401",
                company="Groww",
                location="Pune",
                job_url="https://example.test/401",
            ),
            self._raw(
                "402",
                company="Groww",
                location="Remote - India",
                is_remote=True,
                job_url="https://example.test/402",
            ),
            self._raw(
                "403",
                company="Groww",
                location="Bengaluru, India",
                job_url="https://example.test/403",
            ),
            self._raw(
                "404",
                company="Groww",
                location="Worldwide",
                is_remote=True,
                job_url="https://example.test/404",
            ),
            self._raw(
                "405",
                company="Groww",
                location="Remote",
                is_remote=True,
                job_url="https://example.test/405",
            ),
        ]
        summary = self._run(companies, greenhouse_jobs=raw_jobs)

        self.assertEqual(summary.location_rejected, 3)
        self.assertEqual(summary.location_review_required, 2)
        self.assertEqual(summary.accepted_candidates, 2)
        self.assertEqual(
            {row["external_id"] for row in self._db_rows()},
            {"greenhouse_401", "greenhouse_402"},
        )

    def test_cross_source_duplicate_url_with_remotive_is_skipped(self):
        companies = [self._company(1, "Groww", "greenhouse", "groww")]
        gh_job = self._raw(
            "501",
            company="Groww",
            location="Pune",
            job_url="https://www.example.test/jobs/501/?utm_source=ats#apply",
        )
        remotive_job = self._remotive_raw()
        remotive_job["id"] = 905
        remotive_job["url"] = "https://example.test/jobs/501"

        summary = self._run(
            companies,
            remotive_jobs=[remotive_job],
            greenhouse_jobs=[gh_job],
        )

        self.assertEqual(summary.new_jobs_saved, 1)
        self.assertEqual(summary.duplicate_candidates, 1)
        rows = self._db_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["external_id"], "remotive_905")

    def test_repeated_run_updates_ats_job_instead_of_inserting(self):
        companies = self._company(1, "Groww", "greenhouse", "groww")
        original = self._raw(
            "601",
            company="Groww",
            title="Laravel Developer",
            job_url="https://example.test/jobs/601",
            apply_url="https://example.test/apply/601-v1",
        )
        first = self._run([companies], greenhouse_jobs=[original])
        self.assertEqual(first.new_jobs_saved, 1)
        self.assertEqual(first.existing_jobs_updated, 0)
        self.assertEqual(
            self._db_rows()[0]["apply_url"],
            "https://example.test/apply/601-v1",
        )

        conn = db.get_connection()
        try:
            conn.execute(
                "UPDATE jobs SET status = 'applied' WHERE external_id = ?",
                ("greenhouse_601",),
            )
            conn.commit()
        finally:
            conn.close()

        updated = self._raw(
            "601",
            company="Groww",
            title="Senior Laravel Developer",
            job_url="https://example.test/jobs/601",
            apply_url="https://example.test/apply/601-v2",
        )
        second = self._run([companies], greenhouse_jobs=[updated])

        self.assertEqual(second.new_jobs_saved, 0)
        self.assertEqual(second.existing_jobs_updated, 1)
        self.assertEqual(second.accepted_candidates, 1)
        rows = self._db_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Senior Laravel Developer")
        self.assertEqual(
            rows[0]["apply_url"],
            "https://example.test/apply/601-v2",
        )
        self.assertEqual(rows[0]["status"], "applied")

    def test_dry_run_does_not_write_jobs_or_registry_metadata(self):
        companies = self._companies()
        existing = self._raw(
            "existing",
            company="Groww",
            title="Old Laravel Developer",
            job_url="https://example.test/existing",
        )
        db.save_job_with_status({
            **existing,
            "external_id": "greenhouse_existing",
            "source": "Greenhouse",
            "match_score": 80,
            "match_category": "Strong Match",
        })
        new_job = self._raw(
            "new",
            company="Groww",
            title="New Laravel Developer",
            job_url="https://example.test/new",
        )
        before_bytes = Path(self.db_path).read_bytes()
        before_mtime = Path(self.db_path).stat().st_mtime_ns

        with patch.object(
            pipeline.youth4work, "fetch_jobs", return_value=[]
        ), patch.object(
            pipeline.remotive, "fetch_jobs", return_value=[]
        ), patch.object(
            pipeline.lever, "fetch_jobs", return_value=[]
        ), patch.object(
            pipeline.ashby, "fetch_jobs", return_value=[]
        ), patch.object(
            pipeline.greenhouse,
            "fetch_jobs",
            return_value=[existing, new_job],
        ), patch.object(
            pipeline.database,
            "list_companies",
            return_value=companies,
        ), patch.object(
            pipeline.time, "sleep"
        ), patch.object(
            pipeline.database,
            "initialize_database",
            side_effect=AssertionError("dry-run must not initialize database"),
        ), patch.object(
            pipeline.database,
            "save_job_with_status",
            side_effect=AssertionError("dry-run must not save jobs"),
        ), patch.object(
            pipeline.database,
            "update_company_fetch_status",
            side_effect=AssertionError("dry-run must not update company status"),
        ):
            summary = pipeline.run_ingestion(dry_run=True)

        self.assertEqual(summary.normalized_jobs, 2)
        self.assertEqual(summary.accepted_candidates, 2)
        self.assertEqual(summary.would_update, 1)
        self.assertEqual(summary.would_insert, 1)
        self.assertEqual(summary.new_jobs_saved, 0)
        self.assertEqual(summary.existing_jobs_updated, 0)
        actions = {
            job["external_id"]: job["planned_action"]
            for job in summary.accepted_jobs
        }
        self.assertEqual(
            actions,
            {
                "greenhouse_existing": "update",
                "greenhouse_new": "insert",
            },
        )
        report = pipeline.format_ingestion_summary(summary)
        self.assertIn("Would insert: 1", report)
        self.assertIn("Would update: 1", report)
        self.assertIn("Company boards:", report)
        self.assertIn("Groww (greenhouse:groww): 2 fetched", report)

        after_bytes = Path(self.db_path).read_bytes()
        after_mtime = Path(self.db_path).stat().st_mtime_ns
        self.assertEqual(before_bytes, after_bytes)
        self.assertEqual(before_mtime, after_mtime)
        registry = db.list_companies()
        for company in registry:
            self.assertIsNone(company["last_checked_at"])
            self.assertIsNone(company["last_success_at"])
            self.assertIsNone(company["last_error"])
        rows = self._db_rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Old Laravel Developer")

    def test_dry_run_before_registry_migration_uses_seeds_without_writing(self):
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
        conn.commit()
        conn.close()
        before_bytes = Path(self.db_path).read_bytes()
        before_mtime = Path(self.db_path).stat().st_mtime_ns

        calls_seen = {}

        def make_fetch(provider):
            def fetch(board_id, company_name=""):
                calls_seen[provider] = (board_id, company_name)
                return []
            return fetch

        with patch.object(
            pipeline.youth4work, "fetch_jobs", return_value=[]
        ), patch.object(
            pipeline.remotive, "fetch_jobs", return_value=[]
        ), patch.object(
            pipeline.greenhouse, "fetch_jobs", side_effect=make_fetch("greenhouse")
        ), patch.object(
            pipeline.lever, "fetch_jobs", side_effect=make_fetch("lever")
        ), patch.object(
            pipeline.ashby, "fetch_jobs", side_effect=make_fetch("ashby")
        ), patch.object(
            pipeline.time, "sleep"
        ), patch.object(
            pipeline.database,
            "initialize_database",
            side_effect=AssertionError("dry-run must not migrate database"),
        ), patch.object(
            pipeline.database,
            "update_company_fetch_status",
            side_effect=AssertionError("dry-run must not update registry"),
        ):
            summary = pipeline.run_ingestion(dry_run=True)

        self.assertEqual(
            calls_seen,
            {
                "greenhouse": ("groww", "Groww"),
                "lever": ("meesho", "Meesho"),
                "ashby": ("supabase", "Supabase"),
            },
        )
        self.assertEqual(summary.fetched_by_source["Greenhouse"], 0)
        self.assertEqual(summary.fetched_by_source["Lever"], 0)
        self.assertEqual(summary.fetched_by_source["Ashby"], 0)
        after_bytes = Path(self.db_path).read_bytes()
        after_mtime = Path(self.db_path).stat().st_mtime_ns
        self.assertEqual(before_bytes, after_bytes)
        self.assertEqual(before_mtime, after_mtime)

        conn = sqlite3.connect(self.db_path)
        try:
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
        finally:
            conn.close()
        self.assertNotIn("companies", tables)
        self.assertIn("jobs", tables)


if __name__ == "__main__":
    unittest.main()
