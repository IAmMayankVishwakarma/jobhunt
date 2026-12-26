import unittest
from unittest.mock import call, patch

import requests

from sources import ashby, greenhouse, lever


class FakeResponse:
    def __init__(self, status_code=200, json_data=None, headers=None):
        self.status_code = status_code
        self._json_data = json_data
        self.headers = headers or {}

    def json(self):
        return self._json_data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(
                f"{self.status_code} Error", response=self
            )


class GreenhouseConnectorTests(unittest.TestCase):

    def _payload(self):
        return {
            "jobs": [
                {
                    "id": 101,
                    "title": "Laravel Developer",
                    "company_name": "Groww",
                    "location": {"name": "Pune, India"},
                    "content": "&lt;p&gt;Build Laravel APIs with MySQL&lt;/p&gt;",
                    "absolute_url": (
                        "https://job-boards.eu.greenhouse.io/groww/jobs/101"
                    ),
                    "first_published": "2026-12-01T00:00:00Z",
                    "updated_at": "2026-12-02T00:00:00Z",
                    "departments": [{"name": "Engineering"}],
                    "metadata": [
                        {"name": "Employment Type", "value": "Full-time"}
                    ],
                    "status": "open",
                }
            ]
        }

    def test_greenhouse_success_extracts_common_fields_and_urls(self):
        with patch(
            "sources.http_client.requests.get",
            return_value=FakeResponse(json_data=self._payload()),
        ) as get_mock:
            jobs = greenhouse.fetch_jobs("groww", company_name="Groww")

        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertEqual(job["external_id"], "101")
        self.assertEqual(job["title"], "Laravel Developer")
        self.assertEqual(job["company"], "Groww")
        self.assertEqual(job["location"], "Pune, India")
        self.assertEqual(
            job["description"],
            "<p>Build Laravel APIs with MySQL</p>",
        )
        self.assertEqual(job["department"], "Engineering")
        self.assertEqual(job["employment_type"], "Full-time")
        self.assertEqual(
            job["job_url"],
            "https://job-boards.eu.greenhouse.io/groww/jobs/101",
        )
        self.assertEqual(job["apply_url"], job["job_url"])
        self.assertEqual(job["updated_at"], "2026-12-02T00:00:00Z")
        self.assertEqual(job["published_at"], "2026-12-01T00:00:00Z")
        self.assertFalse(job["is_remote"])

        self.assertEqual(
            get_mock.call_args.args[0],
            "https://boards-api.greenhouse.io/v1/boards/groww/jobs"
            "?content=true",
        )
        self.assertEqual(get_mock.call_args.kwargs["timeout"], 30)

    def test_greenhouse_empty_jobs_returns_empty_list(self):
        with patch(
            "sources.http_client.requests.get",
            return_value=FakeResponse(json_data={"jobs": []}),
        ):
            jobs = greenhouse.fetch_jobs("groww", company_name="Groww")
        self.assertEqual(jobs, [])

    def test_greenhouse_malformed_payload_raises_value_error(self):
        with patch(
            "sources.http_client.requests.get",
            return_value=FakeResponse(json_data={"unexpected": []}),
        ):
            with self.assertRaises(ValueError):
                greenhouse.fetch_jobs("groww", company_name="Groww")

        with patch(
            "sources.http_client.requests.get",
            return_value=FakeResponse(json_data={"jobs": "not-a-list"}),
        ):
            with self.assertRaises(ValueError):
                greenhouse.fetch_jobs("groww", company_name="Groww")

    def test_greenhouse_malformed_entries_are_skipped(self):
        payload = {
            "jobs": [
                None,
                {"id": 7},
                {"title": "Missing ID"},
                {"id": 8, "title": "Valid PHP Developer", "location": "Pune"},
            ]
        }
        with patch(
            "sources.http_client.requests.get",
            return_value=FakeResponse(json_data=payload),
        ):
            with self.assertLogs("sources.greenhouse", level="WARNING"):
                jobs = greenhouse.fetch_jobs("groww", company_name="Groww")

        self.assertEqual([job["external_id"] for job in jobs], ["8"])

    def test_greenhouse_http_error_propagates_without_fake_jobs(self):
        with patch(
            "sources.http_client.requests.get",
            return_value=FakeResponse(404),
        ):
            with self.assertRaises(requests.HTTPError):
                greenhouse.fetch_jobs("groww", company_name="Groww")


class LeverConnectorTests(unittest.TestCase):

    def _job(self, job_id, **overrides):
        job = {
            "id": job_id,
            "text": "Laravel Developer",
            "description": "<p>HTML description</p>",
            "descriptionPlain": "Build Laravel APIs with PHP",
            "categories": {
                "location": "Pune",
                "allLocations": ["Pune", "India"],
                "commitment": "Full-time",
                "department": "Engineering",
                "team": "Backend",
            },
            "country": "IN",
            "workplaceType": "onsite",
            "hostedUrl": f"https://jobs.lever.co/meesho/{job_id}",
            "applyUrl": f"https://jobs.lever.co/meesho/{job_id}/apply",
            "createdAt": 1764000000000,
            "salaryRange": {
                "min": 800000,
                "max": 1200000,
                "currency": "INR",
                "interval": "yearly",
            },
        }
        job.update(overrides)
        return job

    def test_lever_pagination_and_field_extraction(self):
        page_one = [
            self._job("job-1"),
            self._job(
                "job-2",
                text="React Developer",
                workplaceType="remote",
                categories={
                    "location": "Remote - India",
                    "allLocations": ["Remote - India"],
                    "commitment": "Full-time",
                    "department": "Product",
                    "team": "Frontend",
                },
                salaryRange=None,
            ),
        ]
        page_two = [
            self._job(
                "job-3",
                text="Node.js Developer",
                workplaceType="hybrid",
                categories={
                    "location": "Hyderabad",
                    "allLocations": ["Hyderabad"],
                    "commitment": "Contract",
                    "department": "Engineering",
                    "team": "Platform",
                },
                salaryRange={"min": "100000", "max": "150000"},
            )
        ]
        responses = [
            FakeResponse(json_data=page_one),
            FakeResponse(json_data=page_two),
        ]

        with patch.object(lever, "PAGE_SIZE", 2), patch(
            "sources.http_client.requests.get",
            side_effect=responses,
        ) as get_mock, patch("sources.lever.time.sleep") as sleep_mock:
            jobs = lever.fetch_jobs("meesho", company_name="Meesho")

        self.assertEqual(len(jobs), 3)
        self.assertEqual(
            [job["external_id"] for job in jobs],
            ["meesho_job-1", "meesho_job-2", "meesho_job-3"],
        )
        first = jobs[0]
        self.assertEqual(first["title"], "Laravel Developer")
        self.assertEqual(first["company"], "Meesho")
        self.assertEqual(first["location"], "Pune; India")
        self.assertEqual(first["primary_location"], "Pune")
        self.assertEqual(first["all_locations"], ["Pune", "India"])
        self.assertEqual(first["description"], "Build Laravel APIs with PHP")
        self.assertEqual(first["department"], "Engineering")
        self.assertEqual(first["team"], "Backend")
        self.assertEqual(first["employment_type"], "Full-time")
        self.assertEqual(first["workplace_type"], "onsite")
        self.assertFalse(first["is_remote"])
        self.assertEqual(first["salary"], "INR 800000 - 1200000 yearly")
        self.assertEqual(first["salary_min"], 800000.0)
        self.assertEqual(first["salary_max"], 1200000.0)
        self.assertEqual(
            first["job_url"], "https://jobs.lever.co/meesho/job-1"
        )
        self.assertEqual(
            first["apply_url"],
            "https://jobs.lever.co/meesho/job-1/apply",
        )
        self.assertEqual(first["categories"]["department"], "Engineering")

        second = jobs[1]
        self.assertTrue(second["is_remote"])
        self.assertEqual(second["workplace_type"], "remote")
        self.assertEqual(second["location"], "Remote - India")

        third = jobs[2]
        self.assertEqual(third["workplace_type"], "hybrid")
        self.assertFalse(third["is_remote"])
        self.assertEqual(third["salary"], "100000 - 150000")
        self.assertEqual(third["employment_type"], "Contract")

        self.assertEqual(get_mock.call_count, 2)
        first_call, second_call = get_mock.call_args_list
        self.assertEqual(
            first_call.args[0],
            "https://api.lever.co/v0/postings/meesho",
        )
        self.assertEqual(
            first_call.kwargs["params"],
            {"mode": "json", "limit": 2, "skip": 0},
        )
        self.assertEqual(
            second_call.kwargs["params"],
            {"mode": "json", "limit": 2, "skip": 2},
        )
        for get_call in get_mock.call_args_list:
            self.assertEqual(get_call.kwargs["timeout"], 30)
        sleep_mock.assert_called_once_with(lever.REQUEST_DELAY)

    def test_lever_empty_response_returns_empty_list(self):
        with patch(
            "sources.http_client.requests.get",
            return_value=FakeResponse(json_data=[]),
        ) as get_mock:
            jobs = lever.fetch_jobs("meesho", company_name="Meesho")

        self.assertEqual(jobs, [])
        self.assertEqual(get_mock.call_count, 1)

    def test_lever_excludes_internal_draft_and_closed_postings(self):
        payload = [
            self._job("public"),
            self._job("internal", isInternal=True),
            self._job("draft", state="draft"),
            self._job("closed", status="closed"),
            self._job("confidential", confidential=True),
        ]
        with patch(
            "sources.http_client.requests.get",
            return_value=FakeResponse(json_data=payload),
        ):
            jobs = lever.fetch_jobs("meesho", company_name="Meesho")

        self.assertEqual([job["id"] for job in jobs], ["public"])

    def test_lever_http_error_propagates_with_context(self):
        with patch(
            "sources.http_client.requests.get",
            side_effect=requests.Timeout("timed out"),
        ) as get_mock, patch("sources.http_client.time.sleep"):
            with self.assertLogs("sources.lever", level="ERROR") as logs:
                with self.assertRaises(requests.Timeout):
                    lever.fetch_jobs("meesho", company_name="Meesho")

        self.assertEqual(get_mock.call_count, 3)
        output = "\n".join(logs.output)
        self.assertIn("provider=lever", output)
        self.assertIn("company=Meesho", output)
        self.assertIn("board_id=meesho", output)


class AshbyConnectorTests(unittest.TestCase):

    def _payload(self):
        return {
            "jobs": [
                {
                    "id": "ashby-1",
                    "title": "Laravel Developer",
                    "department": "Engineering",
                    "team": "Platform",
                    "employmentType": "FullTime",
                    "location": "Remote, India",
                    "secondaryLocations": [
                        {"location": "Pune, India"},
                        {"address": {"addressLocality": "Nagpur"}},
                    ],
                    "isListed": True,
                    "isRemote": True,
                    "workplaceType": "Remote",
                    "jobUrl": "https://jobs.ashbyhq.com/supabase/ashby-1",
                    "applyUrl": (
                        "https://jobs.ashbyhq.com/supabase/ashby-1/application"
                    ),
                    "descriptionPlain": "Build Laravel APIs with PHP",
                    "descriptionHtml": "<p>Build Laravel APIs with PHP</p>",
                    "publishedAt": "2026-12-01T10:00:00Z",
                    "updatedAt": "2026-12-02T10:00:00Z",
                    "compensation": {
                        "compensationTierSummary": "INR 10L - 20L",
                        "summaryComponents": [
                            {
                                "compensationType": "Salary",
                                "minValue": 1000000,
                                "maxValue": 2000000,
                            },
                            {
                                "compensationType": "Equity",
                                "minValue": None,
                                "maxValue": None,
                            },
                        ],
                    },
                },
                {
                    "id": "hidden-1",
                    "title": "Hidden Job",
                    "isListed": False,
                },
            ]
        }

    def test_ashby_success_extracts_locations_compensation_and_urls(self):
        with patch(
            "sources.http_client.requests.get",
            return_value=FakeResponse(json_data=self._payload()),
        ) as get_mock:
            jobs = ashby.fetch_jobs("supabase", company_name="Supabase")

        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertEqual(job["external_id"], "supabase_ashby-1")
        self.assertEqual(job["title"], "Laravel Developer")
        self.assertEqual(job["company"], "Supabase")
        self.assertEqual(
            job["location"],
            "Remote, India; Pune, India; Nagpur",
        )
        self.assertEqual(job["primary_location"], "Remote, India")
        self.assertEqual(
            job["secondary_locations"], ["Pune, India", "Nagpur"]
        )
        self.assertEqual(job["description"], "Build Laravel APIs with PHP")
        self.assertEqual(job["department"], "Engineering")
        self.assertEqual(job["team"], "Platform")
        self.assertEqual(job["employment_type"], "FullTime")
        self.assertEqual(job["workplace_type"], "Remote")
        self.assertTrue(job["is_remote"])
        self.assertEqual(job["salary"], "INR 10L - 20L")
        self.assertEqual(job["salary_min"], 1000000.0)
        self.assertEqual(job["salary_max"], 2000000.0)
        self.assertEqual(
            job["job_url"],
            "https://jobs.ashbyhq.com/supabase/ashby-1",
        )
        self.assertEqual(
            job["apply_url"],
            "https://jobs.ashbyhq.com/supabase/ashby-1/application",
        )
        self.assertEqual(job["published_at"], "2026-12-01T10:00:00Z")
        self.assertEqual(job["updated_at"], "2026-12-02T10:00:00Z")

        self.assertEqual(
            get_mock.call_args.args[0],
            "https://api.ashbyhq.com/posting-api/job-board/supabase"
            "?includeCompensation=true",
        )
        self.assertEqual(get_mock.call_args.kwargs["timeout"], 30)

    def test_ashby_empty_jobs_returns_empty_list(self):
        with patch(
            "sources.http_client.requests.get",
            return_value=FakeResponse(json_data={"jobs": []}),
        ):
            jobs = ashby.fetch_jobs("supabase", company_name="Supabase")
        self.assertEqual(jobs, [])

    def test_ashby_malformed_payload_raises_value_error(self):
        for payload in ({}, {"jobs": "not-a-list"}):
            with patch(
                "sources.http_client.requests.get",
                return_value=FakeResponse(json_data=payload),
            ):
                with self.assertRaises(ValueError):
                    ashby.fetch_jobs("supabase", company_name="Supabase")

    def test_ashby_malformed_entries_are_skipped(self):
        payload = {
            "jobs": [
                None,
                {"id": "no-title"},
                {"title": "No ID"},
                {"id": "valid", "title": "PHP Developer", "location": "Pune"},
            ]
        }
        with patch(
            "sources.http_client.requests.get",
            return_value=FakeResponse(json_data=payload),
        ):
            with self.assertLogs("sources.ashby", level="WARNING"):
                jobs = ashby.fetch_jobs("supabase", company_name="Supabase")

        self.assertEqual([job["id"] for job in jobs], ["valid"])

    def test_ashby_network_error_propagates_with_context(self):
        with patch(
            "sources.http_client.requests.get",
            side_effect=requests.ConnectionError("connection failed"),
        ) as get_mock, patch("sources.http_client.time.sleep"):
            with self.assertLogs("sources.ashby", level="ERROR") as logs:
                with self.assertRaises(requests.ConnectionError):
                    ashby.fetch_jobs("supabase", company_name="Supabase")

        self.assertEqual(get_mock.call_count, 3)
        output = "\n".join(logs.output)
        self.assertIn("provider=ashby", output)
        self.assertIn("board_id=supabase", output)


if __name__ == "__main__":
    unittest.main()
