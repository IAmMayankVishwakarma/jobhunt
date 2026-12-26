import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import call, patch

from database import db
from engine import pipeline


class PipelineTests(unittest.TestCase):

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.db_path = os.path.join(self.tempdir.name, "jobs.db")
        path_patcher = patch.object(db, "DATABASE_PATH", self.db_path)
        path_patcher.start()
        self.addCleanup(path_patcher.stop)

    def _youth_raw(self, **overrides):
        job = {
            "external_id": "youth4work_101",
            "title": "PHP Developer",
            "company": "Acme",
            "location": "Nagpur",
            "description": "Build PHP applications with MySQL.",
            "skills": "PHP, MySQL",
            "url": "https://example.test/apply/101",
            "source": "Youth4work",
            "experience_required": "2-4 years",
            "employment_type": "full-time",
            "salary": "5 LPA",
            "salary_min": 500000,
            "salary_max": 800000,
            "is_remote": False,
        }
        job.update(overrides)
        return job

    def _remotive_raw(self, **overrides):
        job = {
            "id": 501,
            "title": "Laravel Developer",
            "company_name": "RemoteCo",
            "candidate_required_location": "India",
            "description": "<p>Build Laravel and PHP APIs with MySQL</p>",
            "tags": ["Laravel", "PHP"],
            "url": "https://remotive.test/job/501",
            "job_type": "full_time",
            "salary": "$80k",
        }
        job.update(overrides)
        return job

    def _run_pipeline(self, youth_jobs=None, remotive_jobs=None, dry_run=False):
        with patch.object(
            pipeline.youth4work,
            "fetch_jobs",
            return_value=list(youth_jobs or []),
        ), patch.object(
            pipeline.remotive,
            "fetch_jobs",
            return_value=list(remotive_jobs or []),
        ), patch.object(
            pipeline.database,
            "list_companies",
            return_value=[],
        ):
            return pipeline.run_ingestion(dry_run=dry_run)

    def test_both_sources_are_integrated_normalized_and_saved(self):
        summary = self._run_pipeline(
            youth_jobs=[self._youth_raw()],
            remotive_jobs=[self._remotive_raw()],
        )

        self.assertEqual(
            summary.fetched_by_source,
            {"Youth4work": 1, "Remotive": 1},
        )
        self.assertEqual(summary.normalized_jobs, 2)
        self.assertEqual(summary.location_rejected, 0)
        self.assertEqual(summary.low_match_rejected, 0)
        self.assertEqual(summary.duplicate_candidates, 0)
        self.assertEqual(summary.accepted_candidates, 2)
        self.assertEqual(summary.new_jobs_saved, 2)
        self.assertEqual(summary.existing_jobs_updated, 0)
        self.assertEqual(summary.source_errors, {})

        conn = db.get_connection()
        try:
            rows = [
                dict(row)
                for row in conn.execute(
                    "SELECT * FROM jobs ORDER BY external_id"
                ).fetchall()
            ]
        finally:
            conn.close()

        self.assertEqual(len(rows), 2)
        by_id = {row["external_id"]: row for row in rows}
        self.assertIn("remotive_501", by_id)
        self.assertIn("youth4work_101", by_id)

        remotive_row = by_id["remotive_501"]
        self.assertEqual(remotive_row["source"], "Remotive")
        self.assertEqual(remotive_row["company"], "RemoteCo")
        self.assertEqual(remotive_row["location"], "India")
        self.assertEqual(
            remotive_row["description"],
            "<p>Build Laravel and PHP APIs with MySQL</p>",
        )
        self.assertEqual(remotive_row["skills"], "Laravel, PHP")
        self.assertEqual(
            remotive_row["job_url"],
            "https://remotive.test/job/501",
        )
        self.assertEqual(remotive_row["employment_type"], "full_time")
        self.assertEqual(remotive_row["salary"], "$80k")
        self.assertEqual(remotive_row["is_remote"], 1)
        self.assertEqual(remotive_row["match_score"], 100)
        self.assertEqual(remotive_row["match_category"], "Strong Match")

        youth_row = by_id["youth4work_101"]
        self.assertEqual(youth_row["source"], "Youth4work")
        self.assertEqual(youth_row["company"], "Acme")
        self.assertEqual(youth_row["location"], "Nagpur")
        self.assertEqual(youth_row["skills"], "PHP, MySQL")
        self.assertEqual(youth_row["is_remote"], 0)
        self.assertEqual(youth_row["match_score"], 80)
        self.assertEqual(youth_row["match_category"], "Strong Match")

    def test_remotive_location_validation_rejects_worldwide_and_missing(self):
        remotive_jobs = [
            self._remotive_raw(id=601, candidate_required_location="India"),
            self._remotive_raw(id=602, candidate_required_location="Worldwide"),
            self._remotive_raw(id=603, candidate_required_location=""),
        ]
        remotive_jobs[2].pop("candidate_required_location")

        summary = self._run_pipeline(remotive_jobs=remotive_jobs)

        self.assertEqual(summary.fetched_by_source["Remotive"], 3)
        self.assertEqual(summary.normalized_jobs, 3)
        self.assertEqual(summary.location_rejected, 2)
        self.assertEqual(summary.location_review_required, 1)
        self.assertEqual(summary.accepted_candidates, 1)
        self.assertEqual(summary.new_jobs_saved, 1)

        rows = db.fetch_existing_jobs()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["external_id"], "remotive_601")
        self.assertEqual(rows[0]["location"], "India")

    def test_remotive_jobs_use_common_matcher_inputs_and_threshold(self):
        remotive_jobs = [
            self._remotive_raw(
                id=701,
                title="React Developer",
                description="<p>Need ReactJS, NodeJS and REST API</p>",
                tags=["ReactJS", "JavaScript"],
                url="https://remotive.test/job/701",
            ),
            self._remotive_raw(
                id=702,
                title="Office Assistant",
                description="<p>Administrative support</p>",
                tags=["Administration"],
                url="https://remotive.test/job/702",
            ),
        ]

        with patch.object(
            pipeline.job_matcher,
            "calculate_match_score",
            side_effect=[75, 20],
        ) as score_mock:
            summary = self._run_pipeline(remotive_jobs=remotive_jobs)

        self.assertEqual(
            score_mock.call_args_list,
            [
                call(
                    "React Developer",
                    "<p>Need ReactJS, NodeJS and REST API</p>",
                    "ReactJS, JavaScript",
                ),
                call(
                    "Office Assistant",
                    "<p>Administrative support</p>",
                    "Administration",
                ),
            ],
        )
        self.assertEqual(summary.low_match_rejected, 1)
        self.assertEqual(summary.new_jobs_saved, 1)

        conn = db.get_connection()
        try:
            rows = [
                dict(row)
                for row in conn.execute("SELECT * FROM jobs").fetchall()
            ]
        finally:
            conn.close()

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["external_id"], "remotive_701")
        self.assertEqual(rows[0]["match_score"], 75)
        self.assertEqual(rows[0]["match_category"], "Good Match")

    def test_duplicate_url_and_repeated_runs_update_instead_of_inserting(self):
        youth = self._youth_raw(
            external_id="youth4work_201",
            title="Laravel Developer",
            company="Acme",
            location="Pune",
            skills="PHP, Laravel",
            url="https://www.example.test/jobs/201/",
        )
        remotive = self._remotive_raw(
            id=202,
            title="Laravel Developer",
            tags=["Laravel", "PHP"],
            url="https://example.test/jobs/201?utm_source=feed#apply",
        )

        first = self._run_pipeline(
            youth_jobs=[youth],
            remotive_jobs=[remotive],
        )
        self.assertEqual(first.new_jobs_saved, 1)
        self.assertEqual(first.existing_jobs_updated, 0)
        self.assertEqual(first.duplicate_candidates, 1)
        self.assertEqual(len(db.fetch_existing_jobs()), 1)

        second = self._run_pipeline(
            youth_jobs=[youth],
            remotive_jobs=[remotive],
        )
        self.assertEqual(second.new_jobs_saved, 0)
        self.assertEqual(second.existing_jobs_updated, 1)
        self.assertEqual(second.duplicate_candidates, 1)
        self.assertEqual(second.accepted_candidates, 1)
        self.assertEqual(len(db.fetch_existing_jobs()), 1)

    def test_dry_run_reports_candidates_without_initializing_or_writing(self):
        db.initialize_database()
        existing = self._youth_raw(
            external_id="youth4work_301",
            title="Old PHP Developer",
        )
        db.save_job_with_status({
            "external_id": existing["external_id"],
            "title": existing["title"],
            "company": existing["company"],
            "location": existing["location"],
            "description": existing["description"],
            "skills": existing["skills"],
            "job_url": existing["url"],
            "source": existing["source"],
            "experience_required": existing["experience_required"],
            "employment_type": existing["employment_type"],
            "salary": existing["salary"],
            "salary_min": existing["salary_min"],
            "salary_max": existing["salary_max"],
            "is_remote": existing["is_remote"],
            "match_score": 80,
            "match_category": "Strong Match",
        })
        conn = db.get_connection()
        try:
            conn.execute(
                "UPDATE jobs SET status = 'applied' WHERE external_id = ?",
                ("youth4work_301",),
            )
            conn.commit()
        finally:
            conn.close()

        before_bytes = Path(self.db_path).read_bytes()
        before_mtime = Path(self.db_path).stat().st_mtime_ns

        updated_youth = self._youth_raw(
            external_id="youth4work_301",
            title="Updated PHP Developer",
        )
        new_remotive = self._remotive_raw(id=302)

        with patch.object(
            pipeline.database,
            "initialize_database",
            side_effect=AssertionError("dry run must not initialize database"),
        ), patch.object(
            pipeline.database,
            "save_job_with_status",
            side_effect=AssertionError("dry run must not write jobs"),
        ), patch.object(
            pipeline.database,
            "update_company_fetch_status",
            side_effect=AssertionError("dry run must not update company status"),
        ):
            summary = self._run_pipeline(
                youth_jobs=[updated_youth],
                remotive_jobs=[new_remotive],
                dry_run=True,
            )

        self.assertTrue(summary.dry_run)
        self.assertEqual(summary.accepted_candidates, 2)
        self.assertEqual(summary.would_update, 1)
        self.assertEqual(summary.would_insert, 1)
        self.assertEqual(summary.new_jobs_saved, 0)
        self.assertEqual(summary.existing_jobs_updated, 0)
        self.assertEqual(summary.source_errors, {})

        actions = {
            job["external_id"]: job["planned_action"]
            for job in summary.accepted_jobs
        }
        self.assertEqual(
            actions,
            {
                "youth4work_301": "update",
                "remotive_302": "insert",
            },
        )

        report = pipeline.format_ingestion_summary(summary)
        self.assertIn("DRY RUN (no database writes)", report)
        self.assertIn("Would insert: 1", report)
        self.assertIn("Would update: 1", report)
        self.assertIn("Database writes: none (dry run)", report)
        self.assertIn("New jobs saved: 0", report)
        self.assertIn("Existing jobs updated: 0", report)

        after_bytes = Path(self.db_path).read_bytes()
        after_mtime = Path(self.db_path).stat().st_mtime_ns
        self.assertEqual(before_bytes, after_bytes)
        self.assertEqual(before_mtime, after_mtime)

        rows = db.fetch_existing_jobs()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "Old PHP Developer")
        self.assertEqual(rows[0]["status"], "applied")

    def test_youth4work_failure_does_not_prevent_remotive(self):
        with patch.object(
            pipeline.youth4work,
            "fetch_jobs",
            side_effect=RuntimeError("youth4work down"),
        ), patch.object(
            pipeline.remotive,
            "fetch_jobs",
            return_value=[self._remotive_raw()],
        ), patch.object(
            pipeline.database,
            "list_companies",
            return_value=[],
        ):
            summary = pipeline.run_ingestion()

        self.assertEqual(
            summary.source_errors,
            {"Youth4work": "RuntimeError: youth4work down"},
        )
        self.assertEqual(summary.fetched_by_source["Youth4work"], 0)
        self.assertEqual(summary.fetched_by_source["Remotive"], 1)
        self.assertEqual(summary.new_jobs_saved, 1)
        rows = db.fetch_existing_jobs()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source"], "Remotive")

    def test_remotive_failure_does_not_prevent_youth4work(self):
        with patch.object(
            pipeline.youth4work,
            "fetch_jobs",
            return_value=[self._youth_raw()],
        ), patch.object(
            pipeline.remotive,
            "fetch_jobs",
            side_effect=RuntimeError("remotive down"),
        ), patch.object(
            pipeline.database,
            "list_companies",
            return_value=[],
        ):
            summary = pipeline.run_ingestion()

        self.assertEqual(
            summary.source_errors,
            {"Remotive": "RuntimeError: remotive down"},
        )
        self.assertEqual(summary.fetched_by_source["Youth4work"], 1)
        self.assertEqual(summary.fetched_by_source["Remotive"], 0)
        self.assertEqual(summary.new_jobs_saved, 1)
        rows = db.fetch_existing_jobs()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source"], "Youth4work")

        report = pipeline.format_ingestion_summary(summary)
        self.assertIn("Source errors:", report)
        self.assertIn("Remotive: RuntimeError: remotive down", report)


if __name__ == "__main__":
    unittest.main()
