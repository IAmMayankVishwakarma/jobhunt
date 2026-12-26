import unittest

from engine.deduplication import (
    DuplicateTracker,
    normalize_identity_text,
    normalize_job_url,
)


class DeduplicationTests(unittest.TestCase):

    def test_url_normalization_removes_safe_variants(self):
        variants = [
            "https://Example.com/jobs/1/",
            "https://www.example.com/jobs/1#apply",
            "https://example.com:443/jobs/1?utm_source=newsletter&b=2&a=1",
            "https://example.com/jobs/1?a=1&b=2&fbclid=abc",
        ]
        self.assertEqual(
            normalize_job_url(variants[0]),
            "https://example.com/jobs/1",
        )
        self.assertEqual(
            normalize_job_url(variants[1]),
            "https://example.com/jobs/1",
        )
        self.assertEqual(
            normalize_job_url(variants[2]),
            "https://example.com/jobs/1?a=1&b=2",
        )
        self.assertEqual(
            normalize_job_url(variants[3]),
            "https://example.com/jobs/1?a=1&b=2",
        )
        self.assertNotEqual(
            normalize_job_url("https://example.com/jobs/1"),
            normalize_job_url("https://example.com/jobs/2"),
        )
        self.assertEqual(normalize_job_url("not a url"), "")
        self.assertEqual(normalize_job_url("https://example.com:bad/jobs/1"), "")
        self.assertEqual(normalize_job_url(None), "")

    def test_existing_external_id_is_update_and_repeat_in_run_is_duplicate(self):
        existing = [{
            "id": 1,
            "external_id": "youth4work_101",
            "title": "PHP Developer",
            "company": "Acme",
            "location": "Nagpur",
            "job_url": "https://example.test/1",
        }]
        tracker = DuplicateTracker(existing)
        job = {
            "external_id": "youth4work_101",
            "title": "PHP Developer",
            "company": "Acme",
            "location": "Nagpur",
            "job_url": "https://example.test/1",
        }
        self.assertEqual(tracker.classify(job), "update")
        self.assertEqual(tracker.classify(dict(job)), "duplicate")

    def test_duplicate_by_normalized_url_across_sources(self):
        existing = [{
            "id": 1,
            "external_id": "youth4work_101",
            "title": "PHP Developer",
            "company": "Acme",
            "location": "Pune",
            "job_url": "https://www.example.test/jobs/101/",
        }]
        tracker = DuplicateTracker(existing)

        candidate = {
            "external_id": "remotive_501",
            "title": "Different title",
            "company": "Different company",
            "location": "India",
            "job_url": "https://example.test/jobs/101?utm_campaign=x#apply",
        }
        self.assertEqual(tracker.classify(candidate), "duplicate")

    def test_duplicate_by_conservative_company_title_location(self):
        existing = [{
            "id": 1,
            "external_id": "youth4work_101",
            "title": "Laravel Developer",
            "company": "Acme  Pvt Ltd",
            "location": "Pune, India",
            "job_url": "https://source-a.test/job/1",
        }]
        tracker = DuplicateTracker(existing)

        candidate = {
            "external_id": "remotive_501",
            "title": "  laravel   developer ",
            "company": "acme pvt ltd",
            "location": "PUNE, INDIA",
            "job_url": "https://source-b.test/job/999",
        }
        self.assertEqual(tracker.classify(candidate), "duplicate")

    def test_matching_title_alone_is_not_a_duplicate(self):
        existing = [{
            "id": 1,
            "external_id": "youth4work_101",
            "title": "PHP Developer",
            "company": "Acme",
            "location": "Nagpur",
            "job_url": "https://source-a.test/job/1",
        }]
        tracker = DuplicateTracker(existing)

        candidate = {
            "external_id": "remotive_501",
            "title": "PHP Developer",
            "company": "Other Co",
            "location": "India",
            "job_url": "https://source-b.test/job/2",
        }
        self.assertEqual(tracker.classify(candidate), "new")

    def test_incomplete_triple_is_not_used_for_duplicate_matching(self):
        tracker = DuplicateTracker([])
        first = {
            "external_id": "remotive_1",
            "title": "PHP Developer",
            "company": "Acme",
            "location": "",
            "job_url": "https://source.test/1",
        }
        second = {
            "external_id": "remotive_2",
            "title": "PHP Developer",
            "company": "Acme",
            "location": "",
            "job_url": "https://source.test/2",
        }
        self.assertEqual(tracker.classify(first), "new")
        self.assertEqual(tracker.classify(second), "new")
        self.assertEqual(normalize_identity_text("  Acme  Pvt "), "acme pvt")


if __name__ == "__main__":
    unittest.main()
