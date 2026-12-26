"""Conservative duplicate detection for ingested jobs."""

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


TRACKING_QUERY_PARAMS = frozenset({
    "fbclid",
    "gclid",
    "mc_cid",
    "mc_eid",
})


def _is_tracking_param(name):
    lowered = str(name or "").casefold()
    return lowered.startswith("utm_") or lowered in TRACKING_QUERY_PARAMS


def normalize_job_url(url):
    """Return a canonical comparison key for an application URL.

    Only safe normalizations are applied: trim whitespace, lowercase the
    scheme/host, remove a leading ``www.``, drop default ports, remove
    fragments and tracking query parameters, sort remaining query parameters,
    and remove trailing path slashes. Non-HTTP(S) URLs return an empty key so
    they cannot cause false duplicate matches.
    """
    text = str(url or "").strip()
    if not text:
        return ""

    try:
        parts = urlsplit(text)
        scheme = parts.scheme.casefold()
        hostname = parts.hostname
        port = parts.port
    except ValueError:
        return ""

    if scheme not in {"http", "https"} or not hostname:
        return ""

    host = hostname.casefold()
    if host.startswith("www."):
        host = host[4:]

    default_port = 443 if scheme == "https" else 80
    host_text = host if port in (None, default_port) else f"{host}:{port}"

    path = parts.path.rstrip("/")
    query_items = [
        (key, value)
        for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not _is_tracking_param(key)
    ]
    query_items.sort()
    query = urlencode(query_items, doseq=True)

    return urlunsplit((scheme, host_text, path, query, ""))


def normalize_identity_text(value):
    """Normalize company/title/location text for conservative comparison."""
    return " ".join(str(value or "").strip().casefold().split())


def _job_keys(job):
    url_key = normalize_job_url(job.get("job_url") or job.get("url"))

    company = normalize_identity_text(job.get("company"))
    title = normalize_identity_text(job.get("title"))
    location = normalize_identity_text(job.get("location"))
    triple_key = (company, title, location) if company and title and location else None

    return url_key, triple_key


class DuplicateTracker:
    """Classify candidates as new, update, or duplicate.

    - Same source-prefixed external ID already in the database is an update.
    - Same external ID accepted earlier in this run is a duplicate.
    - Matching normalized application URL is a duplicate.
    - Matching non-empty (company, title, location) triple is a duplicate.
    - A matching title alone is never treated as a duplicate.
    """

    def __init__(self, existing_jobs=None):
        self.existing_external_ids = {}
        self.processed_external_ids = set()
        self.url_index = {}
        self.triple_index = {}

        for row in existing_jobs or []:
            self._index_existing(row)

    def _index_existing(self, row):
        data = dict(row)
        external_id = str(data.get("external_id") or "").strip()
        if external_id:
            self.existing_external_ids[external_id] = data

        label = external_id or str(data.get("id") or "")
        url_key, triple_key = _job_keys(data)
        if url_key and url_key not in self.url_index:
            self.url_index[url_key] = label
        if triple_key and triple_key not in self.triple_index:
            self.triple_index[triple_key] = label

    def classify(self, job):
        external_id = str(job.get("external_id") or "").strip()
        if external_id and external_id in self.processed_external_ids:
            return "duplicate"

        if external_id and external_id in self.existing_external_ids:
            self.processed_external_ids.add(external_id)
            return "update"

        url_key, triple_key = _job_keys(job)
        if url_key and url_key in self.url_index:
            return "duplicate"
        if triple_key and triple_key in self.triple_index:
            return "duplicate"

        if external_id:
            self.processed_external_ids.add(external_id)

        label = external_id
        if url_key:
            self.url_index[url_key] = label
        if triple_key:
            self.triple_index[triple_key] = label
        return "new"
