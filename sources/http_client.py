from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import logging
import time

import requests

logger = logging.getLogger(__name__)

DEFAULT_TIMEOUT = 30
DEFAULT_MAX_ATTEMPTS = 3
DEFAULT_BACKOFF_BASE = 1.0
DEFAULT_MAX_BACKOFF = 10.0
DEFAULT_MIN_RETRY_DELAY = 0.0

RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})


def calculate_backoff(attempt, backoff_base=DEFAULT_BACKOFF_BASE, max_backoff=DEFAULT_MAX_BACKOFF):
    """Return a bounded exponential delay for a failed 1-based attempt."""
    delay = backoff_base * (2 ** max(attempt - 1, 0))
    return min(delay, max_backoff)


def parse_retry_after(value):
    """Parse Retry-After seconds or HTTP-date into a delay in seconds."""
    if value is None:
        return None

    text = str(value).strip()
    if not text:
        return None

    try:
        seconds = float(text)
    except ValueError:
        try:
            retry_at = parsedate_to_datetime(text)
        except (TypeError, ValueError, OverflowError):
            return None

        if retry_at is None:
            return None

        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=timezone.utc)

        seconds = (retry_at - datetime.now(timezone.utc)).total_seconds()

    return max(seconds, 0.0)


def _raise_for_status(response, method, url):
    response.raise_for_status()
    # Some mocked or custom responses do not raise above; keep behavior explicit.
    raise requests.HTTPError(
        f"HTTP {getattr(response, 'status_code', '?')} error for {method} {url}",
        response=response,
    )


def request_with_retries(
    method,
    url,
    *,
    session=None,
    max_attempts=DEFAULT_MAX_ATTEMPTS,
    timeout=DEFAULT_TIMEOUT,
    backoff_base=DEFAULT_BACKOFF_BASE,
    max_backoff=DEFAULT_MAX_BACKOFF,
    min_retry_delay=DEFAULT_MIN_RETRY_DELAY,
    sleep=None,
    **request_kwargs,
):
    """Send an HTTP request with bounded exponential backoff retries.

    Returns the successful ``requests.Response`` or raises the final
    ``requests.RequestException`` / ``requests.HTTPError``.
    """
    if max_attempts < 1:
        raise ValueError("max_attempts must be at least 1")
    if backoff_base < 0 or max_backoff < 0 or min_retry_delay < 0:
        raise ValueError("retry delays must not be negative")

    sleep_fn = time.sleep if sleep is None else sleep
    client = session if session is not None else requests
    method_upper = str(method).upper()
    request_fn = getattr(client, method_upper.lower())

    for attempt in range(1, max_attempts + 1):
        try:
            response = request_fn(url, timeout=timeout, **request_kwargs)
        except (requests.ConnectionError, requests.Timeout) as error:
            if attempt >= max_attempts:
                logger.error(
                    "HTTP %s %s failed after %d attempt(s): %s",
                    method_upper, url, attempt, error,
                )
                raise

            delay = calculate_backoff(attempt, backoff_base, max_backoff)
            delay = min(max(delay, min_retry_delay), max_backoff)
            logger.warning(
                "HTTP %s %s attempt %d/%d failed (%s); retrying in %.2fs",
                method_upper, url, attempt, max_attempts, error, delay,
            )
            sleep_fn(delay)
            continue
        except requests.RequestException as error:
            logger.error(
                "HTTP %s %s failed without retry: %s",
                method_upper, url, error,
            )
            raise

        status = getattr(response, "status_code", None)

        if isinstance(status, int) and 200 <= status < 300:
            return response

        if status in RETRYABLE_STATUS_CODES:
            if attempt >= max_attempts:
                logger.error(
                    "HTTP %s %s failed after %d attempt(s) with status %s",
                    method_upper, url, attempt, status,
                )
                _raise_for_status(response, method_upper, url)

            headers = getattr(response, "headers", None) or {}
            retry_after = parse_retry_after(headers.get("Retry-After"))

            if retry_after is not None:
                if retry_after > max_backoff:
                    logger.error(
                        "HTTP %s %s returned status %s with Retry-After %.2fs, "
                        "which exceeds max_backoff %.2fs; retry deferred and "
                        "request aborted instead of retrying early",
                        method_upper, url, status, retry_after, max_backoff,
                    )
                    raise requests.HTTPError(
                        f"HTTP {status} Retry-After of {retry_after:.2f}s "
                        f"exceeds configured max_backoff of {max_backoff:.2f}s; "
                        f"retry deferred for {method_upper} {url}",
                        response=response,
                    )

                delay = max(retry_after, min_retry_delay)
                retry_source = "Retry-After"
            else:
                delay = max(
                    calculate_backoff(attempt, backoff_base, max_backoff),
                    min_retry_delay,
                )
                retry_source = "exponential backoff"

            delay = min(delay, max_backoff)
            logger.warning(
                "HTTP %s %s attempt %d/%d returned status %s; retrying in %.2fs (%s)",
                method_upper, url, attempt, max_attempts, status, delay, retry_source,
            )
            sleep_fn(delay)
            continue

        logger.error(
            "HTTP %s %s returned non-retryable status %s",
            method_upper, url, status,
        )
        _raise_for_status(response, method_upper, url)


def request_json(
    method,
    url,
    *,
    expected_type=None,
    **kwargs,
):
    """Send a request with retries and parse/validate its JSON response."""
    response = request_with_retries(method, url, **kwargs)

    try:
        data = response.json()
    except ValueError as error:
        logger.error(
            "Invalid JSON response from %s %s: %s",
            str(method).upper(), url, error,
        )
        raise

    if expected_type is not None and not isinstance(data, expected_type):
        expected_name = getattr(expected_type, "__name__", str(expected_type))
        logger.error(
            "Unexpected JSON response type from %s %s: expected %s, got %s",
            str(method).upper(), url, expected_name, type(data).__name__,
        )
        raise ValueError(
            f"Unexpected JSON response type: expected {expected_name}, "
            f"got {type(data).__name__}"
        )

    return data
