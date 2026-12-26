import unittest
from unittest.mock import Mock, call, patch

import requests

from sources.http_client import (
    parse_retry_after,
    request_json,
    request_with_retries,
)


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

    def _request(self, method, url, **kwargs):
        self.calls.append(
            {"method": method, "url": url, "kwargs": kwargs}
        )
        if not self.outcomes:
            raise AssertionError("No fake outcome left for request")
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    def get(self, url, **kwargs):
        return self._request("GET", url, **kwargs)

    def post(self, url, **kwargs):
        return self._request("POST", url, **kwargs)


class HttpClientTests(unittest.TestCase):

    def test_successful_request_returns_json(self):
        session = FakeSession(FakeResponse(200, {"jobs": [1, 2]}))
        sleep = Mock()

        data = request_json(
            "GET",
            "https://example.test/jobs",
            session=session,
            sleep=sleep,
            timeout=12,
        )

        self.assertEqual(data, {"jobs": [1, 2]})
        self.assertEqual(len(session.calls), 1)
        self.assertEqual(session.calls[0]["method"], "GET")
        self.assertEqual(session.calls[0]["kwargs"]["timeout"], 12)
        sleep.assert_not_called()

    def test_timeout_then_success_retries(self):
        session = FakeSession(
            requests.Timeout("timed out"),
            FakeResponse(200, {"ok": True}),
        )
        sleep = Mock()

        data = request_json(
            "GET",
            "https://example.test/jobs",
            session=session,
            sleep=sleep,
            max_attempts=3,
        )

        self.assertEqual(data, {"ok": True})
        self.assertEqual(len(session.calls), 2)
        sleep.assert_called_once_with(1.0)

    def test_connection_error_then_success_retries(self):
        session = FakeSession(
            requests.ConnectionError("connection reset"),
            FakeResponse(200, {"ok": True}),
        )
        sleep = Mock()

        data = request_json(
            "GET",
            "https://example.test/jobs",
            session=session,
            sleep=sleep,
            max_attempts=3,
        )

        self.assertEqual(data, {"ok": True})
        self.assertEqual(len(session.calls), 2)
        sleep.assert_called_once_with(1.0)

    def test_http_429_then_success_retries(self):
        session = FakeSession(
            FakeResponse(429),
            FakeResponse(200, {"ok": True}),
        )
        sleep = Mock()

        data = request_json(
            "GET",
            "https://example.test/jobs",
            session=session,
            sleep=sleep,
            max_attempts=3,
        )

        self.assertEqual(data, {"ok": True})
        self.assertEqual(len(session.calls), 2)
        sleep.assert_called_once_with(1.0)

    def test_http_503_then_success_retries(self):
        session = FakeSession(
            FakeResponse(503),
            FakeResponse(200, {"ok": True}),
        )
        sleep = Mock()

        data = request_json(
            "GET",
            "https://example.test/jobs",
            session=session,
            sleep=sleep,
            max_attempts=3,
        )

        self.assertEqual(data, {"ok": True})
        self.assertEqual(len(session.calls), 2)
        sleep.assert_called_once_with(1.0)

    def test_permanent_client_errors_are_not_retried(self):
        for status in (400, 401, 403, 404):
            with self.subTest(status=status):
                session = FakeSession(FakeResponse(status))
                sleep = Mock()

                with self.assertLogs("sources.http_client", level="ERROR"):
                    with self.assertRaises(requests.HTTPError):
                        request_json(
                            "GET",
                            "https://example.test/jobs",
                            session=session,
                            sleep=sleep,
                            max_attempts=3,
                        )

                self.assertEqual(len(session.calls), 1)
                sleep.assert_not_called()

    def test_max_retries_exhausted_raises(self):
        session = FakeSession(
            FakeResponse(503),
            FakeResponse(503),
            FakeResponse(503),
        )
        sleep = Mock()

        with self.assertLogs("sources.http_client", level="WARNING") as logs:
            with self.assertRaises(requests.HTTPError):
                request_json(
                    "GET",
                    "https://example.test/jobs",
                    session=session,
                    sleep=sleep,
                    max_attempts=3,
                )

        self.assertEqual(len(session.calls), 3)
        self.assertEqual(sleep.call_args_list, [call(1.0), call(2.0)])
        self.assertTrue(
            any("failed after 3 attempt" in line for line in logs.output)
        )

    def test_connection_errors_exhausted_raises(self):
        session = FakeSession(
            requests.Timeout("t1"),
            requests.ConnectionError("c2"),
            requests.Timeout("t3"),
        )
        sleep = Mock()

        with self.assertLogs("sources.http_client", level="WARNING"):
            with self.assertRaises(requests.Timeout):
                request_json(
                    "GET",
                    "https://example.test/jobs",
                    session=session,
                    sleep=sleep,
                    max_attempts=3,
                )

        self.assertEqual(len(session.calls), 3)
        self.assertEqual(sleep.call_args_list, [call(1.0), call(2.0)])

    def test_retry_after_header_is_respected(self):
        session = FakeSession(
            FakeResponse(429, headers={"Retry-After": "4"}),
            FakeResponse(200, {"ok": True}),
        )
        sleep = Mock()

        data = request_json(
            "GET",
            "https://example.test/jobs",
            session=session,
            sleep=sleep,
            max_attempts=3,
        )

        self.assertEqual(data, {"ok": True})
        sleep.assert_called_once_with(4.0)

    def test_retry_after_below_max_backoff_is_respected(self):
        session = FakeSession(
            FakeResponse(429, headers={"Retry-After": "4"}),
            FakeResponse(200, {"ok": True}),
        )
        sleep = Mock()

        data = request_json(
            "GET",
            "https://example.test/jobs",
            session=session,
            sleep=sleep,
            max_attempts=3,
            max_backoff=10.0,
        )

        self.assertEqual(data, {"ok": True})
        self.assertEqual(len(session.calls), 2)
        sleep.assert_called_once_with(4.0)

    def test_retry_after_equal_to_max_backoff_is_respected(self):
        session = FakeSession(
            FakeResponse(429, headers={"Retry-After": "10"}),
            FakeResponse(200, {"ok": True}),
        )
        sleep = Mock()

        data = request_json(
            "GET",
            "https://example.test/jobs",
            session=session,
            sleep=sleep,
            max_attempts=3,
            max_backoff=10.0,
        )

        self.assertEqual(data, {"ok": True})
        self.assertEqual(len(session.calls), 2)
        sleep.assert_called_once_with(10.0)

    def test_retry_after_above_max_backoff_defers_retry(self):
        session = FakeSession(
            FakeResponse(429, headers={"Retry-After": "120"}),
            FakeResponse(200, {"ok": True}),
        )
        sleep = Mock()

        with self.assertLogs("sources.http_client", level="ERROR") as logs:
            with self.assertRaises(requests.HTTPError) as raised:
                request_json(
                    "GET",
                    "https://example.test/jobs",
                    session=session,
                    sleep=sleep,
                    max_attempts=3,
                    max_backoff=10.0,
                )

        # Must not retry early (or at all) when the server requested a delay
        # larger than the configured limit.
        self.assertEqual(len(session.calls), 1)
        sleep.assert_not_called()

        message = str(raised.exception)
        self.assertIn("Retry-After", message)
        self.assertIn("exceeds", message)
        self.assertIn("max_backoff", message)

        output = "\n".join(logs.output)
        self.assertIn("retry deferred", output)
        self.assertIn("exceeds max_backoff", output)
        self.assertIn("120.00", output)

    def test_retry_after_above_max_backoff_for_503_defers_retry(self):
        session = FakeSession(
            FakeResponse(503, headers={"Retry-After": "11"}),
            FakeResponse(200, {"ok": True}),
        )
        sleep = Mock()

        with self.assertLogs("sources.http_client", level="ERROR"):
            with self.assertRaises(requests.HTTPError):
                request_json(
                    "GET",
                    "https://example.test/jobs",
                    session=session,
                    sleep=sleep,
                    max_attempts=3,
                    max_backoff=10.0,
                )

        self.assertEqual(len(session.calls), 1)
        sleep.assert_not_called()

    def test_retry_after_http_date_above_max_backoff_defers_retry(self):
        session = FakeSession(
            FakeResponse(
                503,
                headers={"Retry-After": "Wed, 21 Oct 2099 07:28:00 GMT"},
            ),
            FakeResponse(200, {"ok": True}),
        )
        sleep = Mock()

        with self.assertLogs("sources.http_client", level="ERROR") as logs:
            with self.assertRaises(requests.HTTPError):
                request_json(
                    "GET",
                    "https://example.test/jobs",
                    session=session,
                    sleep=sleep,
                    max_attempts=3,
                    max_backoff=10.0,
                )

        self.assertEqual(len(session.calls), 1)
        sleep.assert_not_called()
        self.assertIn(
            "retry deferred", "\n".join(logs.output)
        )

    def test_exponential_backoff_remains_bounded_without_retry_after(self):
        session = FakeSession(
            FakeResponse(503),
            FakeResponse(503),
            FakeResponse(200, {"ok": True}),
        )
        sleep = Mock()

        data = request_json(
            "GET",
            "https://example.test/jobs",
            session=session,
            sleep=sleep,
            max_attempts=3,
            backoff_base=8.0,
            max_backoff=10.0,
        )

        self.assertEqual(data, {"ok": True})
        self.assertEqual(len(session.calls), 3)
        self.assertEqual(sleep.call_args_list, [call(8.0), call(10.0)])

    def test_retry_after_parser_handles_seconds_and_invalid_values(self):
        self.assertEqual(parse_retry_after("2"), 2.0)
        self.assertEqual(parse_retry_after("0"), 0.0)
        self.assertIsNone(parse_retry_after(None))
        self.assertIsNone(parse_retry_after(""))
        self.assertIsNone(parse_retry_after("not-a-date"))
        self.assertGreater(
            parse_retry_after("Wed, 21 Oct 2099 07:28:00 GMT"), 10.0
        )
        self.assertEqual(
            parse_retry_after("Wed, 21 Oct 2015 07:28:00 GMT"), 0.0
        )

    def test_invalid_json_raises_and_logs(self):
        session = FakeSession(
            FakeResponse(200, json_error=ValueError("bad json"))
        )
        sleep = Mock()

        with self.assertLogs("sources.http_client", level="ERROR") as logs:
            with self.assertRaises(ValueError):
                request_json(
                    "GET",
                    "https://example.test/jobs",
                    session=session,
                    sleep=sleep,
                )

        self.assertEqual(len(session.calls), 1)
        sleep.assert_not_called()
        self.assertTrue(
            any("Invalid JSON response" in line for line in logs.output)
        )

    def test_unexpected_json_type_raises_and_logs(self):
        session = FakeSession(FakeResponse(200, json_data=["not", "a", "dict"]))

        with self.assertLogs("sources.http_client", level="ERROR") as logs:
            with self.assertRaises(ValueError):
                request_json(
                    "GET",
                    "https://example.test/jobs",
                    session=session,
                    expected_type=dict,
                )

        self.assertTrue(
            any("Unexpected JSON response type" in line for line in logs.output)
        )

    def test_post_request_preserves_json_payload_and_timeout(self):
        session = FakeSession(FakeResponse(200, {"ok": True}))

        with patch("sources.http_client.time.sleep") as sleep_mock:
            data = request_json(
                "POST",
                "https://example.test/api",
                session=session,
                json={"query": "PHP"},
                timeout=30,
            )

        self.assertEqual(data, {"ok": True})
        self.assertEqual(session.calls[0]["method"], "POST")
        self.assertEqual(session.calls[0]["kwargs"]["json"], {"query": "PHP"})
        self.assertEqual(session.calls[0]["kwargs"]["timeout"], 30)
        sleep_mock.assert_not_called()

    def test_invalid_max_attempts_is_rejected(self):
        with self.assertRaises(ValueError):
            request_with_retries(
                "GET",
                "https://example.test",
                session=FakeSession(),
                max_attempts=0,
            )


if __name__ == "__main__":
    unittest.main()
