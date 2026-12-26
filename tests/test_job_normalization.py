import unittest

from engine.job_normalization import (
    COMMON_JOB_FIELDS,
    build_external_id,
    normalize_source_job,
)


class JobNormalizationTests(unittest.TestCase):

    def test_youth4work_job_normalizes_to_common_fields(self):
        raw = {
            "external_id": "youth4work_101",
            "title": "PHP Developer",
            "company": "Acme",
            "location": " Pune ",
            "description": "PHP role\n\nBuild APIs",
            "skills": "PHP, Laravel, MySQL",
            "url": "https://example.test/apply/101",
            "source": "Youth4work",
            "experience_required": "2-4 years",
            "employment_type": "full-time",
            "salary": "5 LPA",
            "salary_min": "500000",
            "salary_max": 800000,
            "is_remote": False,
        }

        job = normalize_source_job(raw, "Youth4work")

        self.assertEqual(tuple(job.keys()), COMMON_JOB_FIELDS)
        self.assertEqual(job["external_id"], "youth4work_101")
        self.assertEqual(job["title"], "PHP Developer")
        self.assertEqual(job["company"], "Acme")
        self.assertEqual(job["location"], " Pune ")
        self.assertEqual(job["description"], "PHP role\n\nBuild APIs")
        self.assertEqual(job["skills"], "PHP, Laravel, MySQL")
        self.assertEqual(job["job_url"], "https://example.test/apply/101")
        self.assertEqual(job["source"], "Youth4work")
        self.assertEqual(job["experience_required"], "2-4 years")
        self.assertEqual(job["employment_type"], "full-time")
        self.assertEqual(job["salary"], "5 LPA")
        self.assertEqual(job["salary_min"], 500000.0)
        self.assertEqual(job["salary_max"], 800000.0)
        self.assertFalse(job["is_remote"])

    def test_remotive_job_normalizes_to_common_fields(self):
        raw = {
            "id": 501,
            "title": "Laravel Developer",
            "company_name": "RemoteCo",
            "candidate_required_location": "India",
            "description": "<p>Build Laravel APIs</p>",
            "tags": ["Laravel", "PHP"],
            "url": "https://remotive.test/job/501",
            "job_type": "full_time",
            "salary": "$80k",
            "category": "Software Development",
        }

        job = normalize_source_job(raw, "Remotive")

        self.assertEqual(tuple(job.keys()), COMMON_JOB_FIELDS)
        self.assertEqual(job["external_id"], "remotive_501")
        self.assertEqual(job["title"], "Laravel Developer")
        self.assertEqual(job["company"], "RemoteCo")
        self.assertEqual(job["location"], "India")
        self.assertEqual(job["description"], "<p>Build Laravel APIs</p>")
        self.assertEqual(job["skills"], "Laravel, PHP")
        self.assertEqual(job["job_url"], "https://remotive.test/job/501")
        self.assertEqual(job["source"], "Remotive")
        self.assertEqual(job["experience_required"], "")
        self.assertEqual(job["employment_type"], "full_time")
        self.assertEqual(job["salary"], "$80k")
        self.assertIsNone(job["salary_min"])
        self.assertIsNone(job["salary_max"])
        self.assertTrue(job["is_remote"])

    def test_external_ids_are_source_prefixed_without_double_prefixes(self):
        self.assertEqual(build_external_id("Youth4work", "123"), "youth4work_123")
        self.assertEqual(build_external_id("Remotive", "123"), "remotive_123")
        self.assertEqual(
            build_external_id("Youth4work", "youth4work_123"),
            "youth4work_123",
        )
        self.assertEqual(
            build_external_id("Remotive", "remotive_123"),
            "remotive_123",
        )

        youth = normalize_source_job({"id": 123, "title": "PHP Developer"}, "Youth4work")
        remotive = normalize_source_job({"id": 123, "title": "PHP Developer"}, "Remotive")
        self.assertNotEqual(youth["external_id"], remotive["external_id"])

    def test_malformed_or_idless_jobs_raise_value_error(self):
        with self.assertRaises(ValueError):
            normalize_source_job("not-a-dict", "Remotive")
        with self.assertRaises(ValueError):
            normalize_source_job({"title": "No ID"}, "Remotive")
        with self.assertRaises(ValueError):
            normalize_source_job({"id": 1}, "UnknownSource")


if __name__ == "__main__":
    unittest.main()
