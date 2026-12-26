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
        self.assertEqual(job["apply_url"], "")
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
        self.assertEqual(job["apply_url"], "")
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

    def test_ats_jobs_normalize_to_common_fields(self):
        greenhouse_raw = {
            "external_id": "101",
            "title": "Laravel Developer",
            "company": "Groww",
            "location": "Pune, India",
            "description": "<p>Build Laravel APIs</p>",
            "department": "Engineering",
            "employment_type": "Full-time",
            "job_url": "https://job-boards.eu.greenhouse.io/groww/jobs/101",
            "apply_url": "https://job-boards.eu.greenhouse.io/groww/jobs/101/apply",
            "is_remote": False,
        }
        job = normalize_source_job(greenhouse_raw, "Greenhouse")
        self.assertEqual(tuple(job.keys()), COMMON_JOB_FIELDS)
        self.assertEqual(job["external_id"], "greenhouse_101")
        self.assertEqual(job["source"], "Greenhouse")
        self.assertEqual(job["title"], "Laravel Developer")
        self.assertEqual(job["company"], "Groww")
        self.assertEqual(job["location"], "Pune, India")
        self.assertEqual(job["description"], "<p>Build Laravel APIs</p>")
        self.assertEqual(job["employment_type"], "Full-time")
        self.assertEqual(
            job["job_url"],
            "https://job-boards.eu.greenhouse.io/groww/jobs/101",
        )
        self.assertEqual(
            job["apply_url"],
            "https://job-boards.eu.greenhouse.io/groww/jobs/101/apply",
        )
        self.assertFalse(job["is_remote"])

        ashby_raw = {
            "external_id": "supabase_ashby-1",
            "title": "PHP Developer",
            "company": "Supabase",
            "location": "Remote, India; Pune, India",
            "description": "Build APIs",
            "employment_type": "FullTime",
            "job_url": "https://jobs.ashbyhq.com/supabase/ashby-1",
            "apply_url": "https://jobs.ashbyhq.com/supabase/ashby-1/apply",
            "salary": "INR 10L - 20L",
            "salary_min": 1000000,
            "salary_max": 2000000,
            "workplace_type": "Remote",
            "is_remote": True,
        }
        ashby_job = normalize_source_job(ashby_raw, "Ashby")
        self.assertEqual(tuple(ashby_job.keys()), COMMON_JOB_FIELDS)
        self.assertEqual(ashby_job["external_id"], "ashby_supabase_ashby-1")
        self.assertEqual(ashby_job["source"], "Ashby")
        self.assertEqual(
            ashby_job["apply_url"],
            "https://jobs.ashbyhq.com/supabase/ashby-1/apply",
        )
        self.assertEqual(ashby_job["salary"], "INR 10L - 20L")
        self.assertEqual(ashby_job["salary_min"], 1000000.0)
        self.assertEqual(ashby_job["salary_max"], 2000000.0)
        self.assertTrue(ashby_job["is_remote"])

        lever_raw = {
            "external_id": "meesho_job-1",
            "title": "PHP Developer",
            "company": "Meesho",
            "location": "Pune; India",
            "description": "Build APIs",
            "employment_type": "Full-time",
            "job_url": "https://jobs.lever.co/meesho/job-1",
            "apply_url": "https://jobs.lever.co/meesho/job-1/apply",
            "is_remote": False,
        }
        lever_job = normalize_source_job(lever_raw, "Lever")
        self.assertEqual(lever_job["external_id"], "lever_meesho_job-1")
        self.assertEqual(lever_job["source"], "Lever")
        self.assertEqual(lever_job["company"], "Meesho")
        self.assertEqual(
            lever_job["apply_url"],
            "https://jobs.lever.co/meesho/job-1/apply",
        )
        self.assertFalse(lever_job["is_remote"])

    def test_apply_url_is_not_fabricated_when_source_payload_omits_it(self):
        raw = {
            "external_id": "101",
            "id": "101",
            "title": "Laravel Developer",
            "company": "Groww",
            "location": "Pune",
            "description": "Build APIs",
            "job_url": "https://example.test/jobs/101",
        }
        for source in ("Greenhouse", "Lever", "Ashby"):
            job = normalize_source_job(dict(raw), source)
            self.assertEqual(job["apply_url"], "")
            self.assertEqual(job["job_url"], "https://example.test/jobs/101")

    def test_ats_external_ids_do_not_double_source_prefixes(self):
        self.assertEqual(
            build_external_id("Greenhouse", "greenhouse_101"),
            "greenhouse_101",
        )
        self.assertEqual(
            build_external_id("Lever", "lever_meesho_job-1"),
            "lever_meesho_job-1",
        )
        self.assertEqual(
            build_external_id("Ashby", "ashby_supabase_ashby-1"),
            "ashby_supabase_ashby-1",
        )


if __name__ == "__main__":
    unittest.main()
