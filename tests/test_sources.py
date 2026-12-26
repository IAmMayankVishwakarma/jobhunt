import unittest
from unittest.mock import call, patch

import requests

from sources import remotive, youth4work


class FakeResponse:
    def __init__(self, status_code=200, json_data=None, headers=None, json_error=None):
        self.status_code = status_code
        self._json_data = json_data
        self.headers = headers or {}
        self._json_error = json_error

    def json(self):
        if self._json_error is not None:
            raise self._json_error
        return self._json_data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(
                f"{self.status_code} Error", response=self
            )


class FakeSession:
    def __init__(self, *outcomes):
        self.outcomes = list(outcomes)
        self.calls = []
        self.headers = {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def post(self, url, **kwargs):
        self.calls.append({"method": "post", "url": url, "kwargs": kwargs})
        if not self.outcomes:
            raise AssertionError("No fake outcome left for request")
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome


class Youth4workReliabilityTests(unittest.TestCase):

    def setUp(self):
        logging_patcher = patch("sources.youth4work.configure_logging")
        logging_patcher.start()
        self.addCleanup(logging_patcher.stop)

        sleep_patcher = patch("sources.youth4work.time.sleep")
        self.sleep = sleep_patcher.start()
        self.addCleanup(sleep_patcher.stop)

    def test_search_failure_does_not_terminate_all_searches(self):
        search_data = {
            "results": [
                {
                    "id": 101,
                    "title": "PHP Developer",
                    "city": "Pune",
                    "company": "Acme",
                    "skills": ["PHP", "MySQL"],
                    "url": "https://example.test/job/101",
                }
            ],
            "hasMore": False,
        }
        detail_data = {
            "title": "PHP Developer",
            "company": "Acme",
            "city": "Pune",
            "description": "Build PHP apps",
            "summary": "PHP role",
            "skills": ["PHP", "Laravel"],
            "experienceYears": "2-4",
            "type": "full-time",
            "salary": "5 LPA",
            "salary_min": 500000,
            "salary_max": 800000,
            "applyUrl": "https://example.test/apply/101",
        }
        session = FakeSession(
            FakeResponse(503),
            FakeResponse(503),
            FakeResponse(503),
            FakeResponse(200, json_data=search_data),
            FakeResponse(200, json_data=detail_data),
        )

        with patch.multiple(
            youth4work,
            CITIES=["Pune"],
            QUERIES=["PHP", "Laravel"],
            MAX_PAGES=1,
        ), patch(
            "sources.youth4work.requests.Session", return_value=session
        ):
            with self.assertLogs(level="WARNING") as logs:
                results = youth4work.fetch_jobs()

        self.assertEqual(len(results), 1)
        job = results[0]
        self.assertEqual(job["external_id"], "youth4work_101")
        self.assertEqual(job["title"], "PHP Developer")
        self.assertEqual(job["company"], "Acme")
        self.assertEqual(job["location"], "Pune")
        self.assertEqual(job["skills"], "PHP, Laravel")
        self.assertEqual(job["description"], "PHP role\n\nBuild PHP apps")
        self.assertEqual(job["url"], "https://example.test/apply/101")
        self.assertEqual(job["source"], "Youth4work")
        self.assertFalse(job["is_remote"])

        search_calls = [
            item for item in session.calls
            if item["url"].endswith("/search_jobs")
        ]
        detail_calls = [
            item for item in session.calls
            if item["url"].endswith("/get_job")
        ]
        self.assertEqual(len(search_calls), 4)
        self.assertEqual(len(detail_calls), 1)

        for item in session.calls:
            self.assertEqual(item["kwargs"]["timeout"], 30)

        self.assertEqual(
            search_calls[0]["kwargs"]["json"],
            {
                "query": "PHP",
                "city": "Pune",
                "type": "full-time",
                "page": 1,
            },
        )
        self.assertEqual(
            search_calls[3]["kwargs"]["json"],
            {
                "query": "Laravel",
                "city": "Pune",
                "type": "full-time",
                "page": 1,
            },
        )
        self.assertEqual(detail_calls[0]["kwargs"]["json"], {"job_id": 101})

        output = "\n".join(logs.output)
        self.assertIn("Search failure", output)
        self.assertIn("query=PHP", output)

        # Retries and rate-limit sleeps must never drop below REQUEST_DELAY.
        self.assertGreaterEqual(self.sleep.call_count, 3)
        for sleep_call in self.sleep.call_args_list:
            self.assertGreaterEqual(sleep_call.args[0], youth4work.REQUEST_DELAY)

    def test_detail_failure_does_not_terminate_all_jobs(self):
        search_data = {
            "results": [
                {"id": 1, "city": "Pune"},
                {"id": 2, "city": "Pune"},
            ],
            "hasMore": False,
        }
        detail_success = {
            "title": "Laravel Developer",
            "company": "Beta",
            "city": "Pune",
            "description": "Build APIs",
            "summary": "Laravel role",
            "skills": ["Laravel", "PHP"],
            "experienceYears": "1-3",
            "type": "full-time",
            "salary": "6 LPA",
            "salary_min": 600000,
            "salary_max": 900000,
            "applyUrl": "https://example.test/apply/2",
        }
        session = FakeSession(
            FakeResponse(200, json_data=search_data),
            FakeResponse(404),
            FakeResponse(200, json_data=detail_success),
        )

        with patch.multiple(
            youth4work,
            CITIES=["Pune"],
            QUERIES=["PHP"],
            MAX_PAGES=1,
        ), patch(
            "sources.youth4work.requests.Session", return_value=session
        ):
            with self.assertLogs(level="WARNING") as logs:
                results = youth4work.fetch_jobs()

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["external_id"], "youth4work_2")
        self.assertEqual(results[0]["title"], "Laravel Developer")
        self.assertEqual(len(session.calls), 3)

        output = "\n".join(logs.output)
        self.assertIn("Detail failure", output)
        self.assertIn("job_id=1", output)

    def test_invalid_json_search_failure_continues_to_next_query(self):
        session = FakeSession(
            FakeResponse(200, json_error=ValueError("invalid json")),
            FakeResponse(200, json_data={"results": [], "hasMore": False}),
        )

        with patch.multiple(
            youth4work,
            CITIES=["Pune"],
            QUERIES=["PHP", "Laravel"],
            MAX_PAGES=1,
        ), patch(
            "sources.youth4work.requests.Session", return_value=session
        ):
            with self.assertLogs(level="WARNING") as logs:
                results = youth4work.fetch_jobs()

        self.assertEqual(results, [])
        self.assertEqual(len(session.calls), 2)
        self.assertEqual(
            session.calls[1]["kwargs"]["json"]["query"], "Laravel"
        )

        output = "\n".join(logs.output)
        self.assertIn("Invalid JSON response", output)
        self.assertIn("Search failure", output)

    def test_unexpected_search_structure_is_handled_safely(self):
        session = FakeSession(
            FakeResponse(200, json_data={"results": "not-a-list"}),
            FakeResponse(200, json_data={"unexpected": []}),
            FakeResponse(200, json_data={"results": [], "hasMore": False}),
        )

        with patch.multiple(
            youth4work,
            CITIES=["Pune"],
            QUERIES=["PHP", "Laravel", "React"],
            MAX_PAGES=1,
        ), patch(
            "sources.youth4work.requests.Session", return_value=session
        ):
            with self.assertLogs(level="WARNING") as logs:
                results = youth4work.fetch_jobs()

        self.assertEqual(results, [])
        self.assertEqual(len(session.calls), 3)

        output = "\n".join(logs.output)
        self.assertIn("Unexpected 'results' type", output)
        self.assertIn("Missing 'results' field", output)

    def test_retry_after_above_limit_is_not_retried_early(self):
        session = FakeSession(
            FakeResponse(429, headers={"Retry-After": "120"}),
            FakeResponse(200, json_data={"results": [], "hasMore": False}),
        )

        with patch.multiple(
            youth4work,
            CITIES=["Nagpur"],
            QUERIES=["PHP", "Laravel"],
            MAX_PAGES=1,
        ), patch(
            "sources.youth4work.requests.Session", return_value=session
        ):
            with self.assertLogs(level="WARNING") as logs:
                results = youth4work.fetch_jobs()

        self.assertEqual(results, [])
        # One attempt for PHP (deferred, no retry) and one for Laravel.
        self.assertEqual(len(session.calls), 2)
        self.assertEqual(
            session.calls[0]["kwargs"]["json"],
            {
                "query": "PHP",
                "city": "Nagpur",
                "type": "full-time",
                "page": 1,
            },
        )
        self.assertEqual(
            session.calls[1]["kwargs"]["json"]["query"], "Laravel"
        )

        # Only the per-request rate-limit spacing; no early retry sleep.
        self.assertEqual(
            self.sleep.call_args_list,
            [call(youth4work.REQUEST_DELAY), call(youth4work.REQUEST_DELAY)],
        )

        output = "\n".join(logs.output)
        self.assertIn("retry deferred", output)
        self.assertIn("Search failure", output)
        self.assertIn("query=PHP", output)


class RemotiveReliabilityTests(unittest.TestCase):

    def setUp(self):
        logging_patcher = patch("sources.remotive.configure_logging")
        logging_patcher.start()
        self.addCleanup(logging_patcher.stop)

        sleep_patcher = patch("sources.http_client.time.sleep")
        self.sleep = sleep_patcher.start()
        self.addCleanup(sleep_patcher.stop)

    def _valid_job(self):
        return {
            "id": 501,
            "title": "Laravel Developer",
            "description": "<p>Laravel PHP MySQL REST API</p>",
            "tags": ["Laravel", "PHP"],
            "url": "https://remotive.test/job/501",
            "candidate_required_location": "India",
        }

    def test_failure_for_one_term_does_not_terminate_other_terms(self):
        responses = [
            FakeResponse(503),
            FakeResponse(503),
            FakeResponse(503),
            FakeResponse(200, json_data={"jobs": [self._valid_job()]}),
        ]

        with patch.object(
            remotive, "SEARCH_TERMS", ["PHP", "Laravel"]
        ), patch(
            "sources.remotive.requests.get", side_effect=responses
        ) as get_mock:
            with self.assertLogs(level="WARNING") as logs:
                results = remotive.fetch_jobs()

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], 501)
        self.assertEqual(results[0]["title"], "Laravel Developer")
        self.assertNotIn("match_score", results[0])

        self.assertEqual(get_mock.call_count, 4)
        self.assertEqual(
            get_mock.call_args_list[0].kwargs["params"], {"search": "PHP"}
        )
        self.assertEqual(
            get_mock.call_args_list[3].kwargs["params"], {"search": "Laravel"}
        )
        for get_call in get_mock.call_args_list:
            self.assertEqual(
                get_call.kwargs["headers"],
                {"User-Agent": "MayankAIJobHunter/1.0"},
            )
            self.assertEqual(get_call.kwargs["timeout"], 30)

        self.assertEqual(self.sleep.call_args_list, [call(1.0), call(2.0)])
        output = "\n".join(logs.output)
        self.assertIn("Search failure", output)
        self.assertIn("PHP", output)

    def test_invalid_json_and_unexpected_structure_continue_to_next_term(self):
        responses = [
            FakeResponse(200, json_error=ValueError("invalid json")),
            FakeResponse(200, json_data={"unexpected": []}),
            FakeResponse(200, json_data={"jobs": "not-a-list"}),
            FakeResponse(200, json_data={"jobs": [self._valid_job()]}),
        ]

        with patch.object(
            remotive, "SEARCH_TERMS", ["PHP", "Laravel", "Node.js", "React"]
        ), patch(
            "sources.remotive.requests.get", side_effect=responses
        ) as get_mock:
            with self.assertLogs(level="WARNING") as logs:
                results = remotive.fetch_jobs()

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], 501)
        self.assertEqual(get_mock.call_count, 4)

        output = "\n".join(logs.output)
        self.assertIn("Invalid JSON response", output)
        self.assertIn("Search failure", output)
        self.assertIn("Missing 'jobs' field", output)
        self.assertIn("Unexpected 'jobs' structure", output)

    def test_retry_after_beyond_limit_does_not_retry_early_and_continues(self):
        responses = [
            FakeResponse(429, headers={"Retry-After": "120"}),
            FakeResponse(200, json_data={"jobs": [self._valid_job()]}),
        ]

        with patch.object(
            remotive, "SEARCH_TERMS", ["PHP", "Laravel"]
        ), patch(
            "sources.remotive.requests.get", side_effect=responses
        ) as get_mock:
            with self.assertLogs(level="WARNING") as logs:
                results = remotive.fetch_jobs()

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], 501)

        # The deferred 429 is not retried; the next search term proceeds.
        self.assertEqual(get_mock.call_count, 2)
        self.assertEqual(
            get_mock.call_args_list[0].kwargs["params"], {"search": "PHP"}
        )
        self.assertEqual(
            get_mock.call_args_list[1].kwargs["params"], {"search": "Laravel"}
        )
        self.sleep.assert_not_called()

        output = "\n".join(logs.output)
        self.assertIn("retry deferred", output)
        self.assertIn("Search failure", output)
        self.assertIn("PHP", output)

    def test_fetch_jobs_returns_candidates_without_scoring_or_location_filtering(self):
        react_worldwide = {
            "id": 601,
            "title": "React Developer",
            "description": "<p>React frontend role</p>",
            "tags": ["React", "JavaScript"],
            "url": "https://remotive.test/job/601",
            "candidate_required_location": "Worldwide",
        }
        laravel_missing_location = {
            "id": 602,
            "title": "Laravel Developer",
            "description": "<p>Laravel backend role</p>",
            "tags": ["Laravel", "PHP"],
            "url": "https://remotive.test/job/602",
        }
        india_job = self._valid_job()
        response = FakeResponse(
            200,
            json_data={
                "jobs": [
                    react_worldwide,
                    laravel_missing_location,
                    india_job,
                ]
            },
        )

        with patch.object(
            remotive, "SEARCH_TERMS", ["PHP"]
        ), patch(
            "sources.remotive.requests.get", return_value=response
        ) as get_mock:
            results = remotive.fetch_jobs()

        # The source returns raw candidates for pipeline scoring/location checks.
        self.assertEqual(
            [job["id"] for job in results],
            [601, 602, 501],
        )
        self.assertEqual(get_mock.call_count, 1)
        for job in results:
            self.assertNotIn("match_score", job)
            self.assertNotIn("match_category", job)


if __name__ == "__main__":
    unittest.main()
