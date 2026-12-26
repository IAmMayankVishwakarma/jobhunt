import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import app
from engine.pipeline import IngestionSummary


class AppEntryPointTests(unittest.TestCase):

    def _summary(self, dry_run):
        summary = IngestionSummary(dry_run=dry_run)
        summary.fetched_by_source = {"Youth4work": 1, "Remotive": 1}
        summary.normalized_jobs = 2
        summary.accepted_candidates = 1
        summary.new_jobs_saved = 0 if dry_run else 1
        summary.would_insert = 1 if dry_run else 0
        summary.accepted_jobs = [{
            "title": "Laravel Developer",
            "company": "RemoteCo",
            "location": "India",
            "skills": "Laravel, PHP",
            "experience_required": "2-4 years",
            "salary": "$80k",
            "match_score": 100,
            "match_category": "Strong Match",
            "source": "Remotive",
            "planned_action": "insert" if dry_run else "inserted",
            "job_url": "https://remotive.test/job/1",
        }]
        return summary

    def test_main_runs_unified_pipeline_with_dry_run_flag(self):
        with patch.object(app, "configure_logging"), patch.object(
            app,
            "run_ingestion",
            return_value=self._summary(True),
        ) as run_mock:
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = app.main(["--dry-run"])

        self.assertEqual(exit_code, 0)
        run_mock.assert_called_once_with(dry_run=True)
        output = buffer.getvalue()
        self.assertIn("DRY RUN: no database writes will be made.", output)
        self.assertIn("Laravel Developer", output)
        self.assertIn("DRY RUN (no database writes)", output)
        self.assertIn("Database writes: none (dry run)", output)

    def test_main_defaults_to_normal_pipeline_mode(self):
        with patch.object(app, "configure_logging"), patch.object(
            app,
            "run_ingestion",
            return_value=self._summary(False),
        ) as run_mock:
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = app.main([])

        self.assertEqual(exit_code, 0)
        run_mock.assert_called_once_with(dry_run=False)
        self.assertIn("New jobs saved: 1", buffer.getvalue())

    def test_main_rejects_unknown_option(self):
        with patch.object(app, "configure_logging"):
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = app.main(["--unknown"])

        self.assertEqual(exit_code, 2)
        self.assertIn("Usage: python app.py [--dry-run]", buffer.getvalue())


if __name__ == "__main__":
    unittest.main()
