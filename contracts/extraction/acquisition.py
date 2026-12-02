"""Trusted adapter boundary for public captures and authorized evidence files."""

from dataclasses import dataclass
from html.parser import HTMLParser
import ipaddress
from urllib.parse import urlsplit

from ..research.execution import utc_now
from ..research.validation import normalize_url, timestamp
from .contract import VERSION, Rejected, decode, evidence_id, locator, observation_id, require, sha, validate_type


class AcquisitionIssue(Exception):
    """Adapter failure with a controlled disposition. Only transient failures are retried."""

    def __init__(self, code, *, observed_bytes=None):
        self.code = code if code in {
            "transient", "unavailable", "access-blocked", "authentication-required", "identity-mismatch",
            "source-restricted", "observed-byte-limit", "invalid-capture",
        } else "unavailable"
        self.observed_bytes = (observed_bytes if type(observed_bytes) is int
                               and 0 <= observed_bytes < 2**63 else None)
        super().__init__(self.code)


@dataclass(frozen=True)
class PublicRoute:
    tool: str
    fetch: object
    allowed_urls: frozenset
    retention_basis_by_url: dict
    verified_bounded_dispatch: bool = False
    zero_incremental_cost: bool = False

    def authorize(self, url, peer_address=None):
        normalized = normalize_url(url)
        host = urlsplit(normalized).hostname.rstrip(".")
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
        if (normalized not in self.allowed_urls or "." not in host and address is None
                or host.endswith((".localhost", ".local", ".internal", ".onion"))
                or address is not None and (not address.is_global or address.is_multicast)):
            raise AcquisitionIssue("identity-mismatch")
        if peer_address is not None:
            try:
                peer = ipaddress.ip_address(peer_address)
            except ValueError:
                raise AcquisitionIssue("identity-mismatch") from None
            if not peer.is_global or peer.is_multicast:
                raise AcquisitionIssue("identity-mismatch")
        return normalized


@dataclass(frozen=True)
class PublicCapture:
    """Trusted adapter result. A tool text view needs no original HTTP bytes."""

    url: str
    redirects: tuple
    coverage: str
    representation: str
    transformation: str
    text: str
    original_bytes: bytes = None
    original_layer: str = None
    discovery_byte_layer: str = None
    publisher: dict = None
    entity_charset: str = "utf-8"
    native_trace: dict = None


class _VisibleHTML(HTMLParser):
    suppressed = {"head", "script", "style", "template", "noscript"}
    blocks = {"article", "aside", "br", "div", "h1", "h2", "h3", "h4", "h5", "h6",
              "li", "main", "p", "section", "table", "td", "th", "tr", "ul", "ol", "pre"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.hidden = []

    def handle_starttag(self, tag, attrs):
        if tag in self.suppressed:
            self.hidden.append(tag)
        elif not self.hidden and tag in self.blocks:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden[-1]:
                self.hidden.pop()
        elif tag in self.blocks:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def representation_from_entity(data, media_type, charset="utf-8", *, maximum=2000000):
    """Decode approved textual entities. HTML projection is always a derived view."""
    require(isinstance(data, bytes) and len(data) <= maximum, "E_OBSERVED_LIMIT")
    require(media_type in ("text/plain", "text/html") and charset.lower() in
            {"utf-8", "us-ascii", "iso-8859-1", "windows-1252"}, "E_MEDIA")
    text = data.decode(charset, errors="strict")
    if media_type == "text/plain":
        return text, "plain-text", "none"
    parser = _VisibleHTML()
    parser.feed(text)
    parser.close()
    return "".join(parser.parts), "html-text", "html-visible-text-v1"


def authorized_capture(data, ref, expected_source, byte_limit):
    require(sha(data) == ref["sha256"], "E_CAPTURE_DIGEST")
    capture = decode(data, byte_limit * 6 + 16384)
    validate_type(capture, "capture")
    require(capture["source_id"] == expected_source, "E_CAPTURE_SOURCE")
    return capture


def observed_capture_bytes(result):
    """Measure returned layers before interpreting their identity or validity."""
    if not isinstance(result, PublicCapture):
        return None, False
    raw = result.original_bytes
    original = 0 if raw is None else len(raw) if isinstance(raw, bytes) else None
    representation = None
    if isinstance(result.text, str):
        try:
            representation = len(result.text.encode("utf-8"))
        except UnicodeError:
            pass
    if representation is None and not original:
        return None, False
    return (representation or 0) + (original or 0), representation is not None and original is not None


def observed_file_bytes(data, maximum):
    # A valid envelope uses the existing representation-byte budget. Charge the
    # bytes read from an opaque malformed envelope when its layer is unavailable.
    try:
        result = decode(data, maximum)
        if isinstance(result, dict) and isinstance(result.get("text"), str):
            return len(result["text"].encode("utf-8"))
    except Rejected:
        pass
    return len(data)


def bind_capture(selection, item, row, method, result, remaining, run_started,
                 *, public=None, recovered_at=None):
    """Bind the byte layers and exact Unicode representation before model dispatch."""
    if method == "public-fetch":
        require(isinstance(result, PublicCapture), "E_CAPTURE")
        for url in (*result.redirects, result.url):
            public.authorize(url)
        text = result.text
        require(isinstance(text, str), "E_CAPTURE")
        raw = result.original_bytes
        if raw is not None:
            require(isinstance(raw, bytes) and len(raw) > 0, "E_CAPTURE")
        record = {
            "origin": {"url": normalize_url(result.url),
                       "redirects": [normalize_url(url) for url in result.redirects]},
            "capture_tool": public.tool, "captured_at": utc_now(), "recovered_at": None,
            "coverage": result.coverage, "representation": result.representation,
            "transformation": result.transformation,
            "versions": {"original": None, "publisher": result.publisher},
            "discovery_byte_layer": result.discovery_byte_layer,
            "evidence_ref": None,
            "retention_basis": public.retention_basis_by_url.get(normalize_url(result.url)),
        }
        if raw is not None:
            require(len(raw) <= remaining, "E_OBSERVED_LIMIT")
            media = {"plain-text": "text/plain", "html-text": "text/html"}.get(result.representation)
            if result.original_layer == "http-entity" and media:
                require(representation_from_entity(raw, media, result.entity_charset, maximum=remaining)
                        == (text, result.representation, result.transformation), "E_REPRESENTATION")
            record["versions"]["original"] = {
                "layer": result.original_layer, "sha256": sha(raw), "bytes": len(raw),
            }
        else:
            require(result.original_layer is None and result.discovery_byte_layer is None, "E_CAPTURE")
    else:
        raw = None
        text = result["text"]
        record = {key: result[key] for key in (
            "origin", "capture_tool", "captured_at", "coverage", "representation",
            "transformation", "retention_basis",
        )}
        record.update(recovered_at=recovered_at, versions={"original": None, "publisher": result["publisher"]},
                      discovery_byte_layer=None, evidence_ref=item["evidence_ref"])
    encoded = text.encode("utf-8")
    require(text.strip(), "E_CAPTURE")
    require(len(encoded) + (len(raw) if raw is not None else 0) <= remaining, "E_OBSERVED_LIMIT")
    record.update(selection=selection, method=method, representation_sha256=sha(encoded),
                  code_points=len(text), representation_bytes=len(encoded))
    record["id"] = observation_id(record)
    validate_type(record, "observation")
    validate_observation(record, item, row, run_started)
    return record, text


def validate_observation(observation, item, row, started_at, completed_at=None):
    require(observation["id"] == observation_id(observation), "E_OBSERVATION")
    normalized_origin = normalize_url(observation["origin"]["url"])
    require(normalized_origin == normalize_url(row["verified_url"]), "E_IDENTITY")
    for origin in observation["origin"]["redirects"]:
        normalize_url(origin)
    original = observation["versions"]["original"]
    require(observation["discovery_byte_layer"] is None or
            original is not None and original["layer"] == observation["discovery_byte_layer"], "E_VERSION")
    representation = observation["representation"]
    expected = {"plain-text": {"none"}, "html-text": {"html-visible-text-v1"},
                "tool-text": {"tool-reported", "unknown"}, "tool-excerpt": {"tool-reported", "unknown"}}
    require(observation["transformation"] in expected[representation], "E_OBSERVATION")
    require(representation != "tool-excerpt" or observation["coverage"] != "full", "E_COVERAGE")
    require(observation["code_points"] <= observation["representation_bytes"] <=
            4 * observation["code_points"], "E_OBSERVATION")
    captured = timestamp(observation["captured_at"])
    recovered_at = observation["recovered_at"]
    if observation["method"] == "authorized-evidence":
        require(item.get("evidence_ref") == observation["evidence_ref"] and recovered_at is not None
                and original is None, "E_CAPTURE")
        recovered = timestamp(recovered_at)
        require(captured <= recovered and timestamp(started_at) <= recovered, "E_CHRONOLOGY")
    else:
        require(timestamp(started_at) <= captured and recovered_at is None and
                observation["evidence_ref"] is None, "E_CHRONOLOGY")
    if completed_at is not None:
        require(timestamp(recovered_at or observation["captured_at"]) <= timestamp(completed_at), "E_CHRONOLOGY")


def version_disposition(observation, discovery, pin):
    versions = observation["versions"]
    original = versions["original"]
    publisher = versions["publisher"]
    comparison = "unknown"
    if discovery and discovery["kind"] == "sha256" and observation["discovery_byte_layer"]:
        comparison = "match" if original["sha256"] == discovery["value"] else "changed"
    if discovery and discovery["kind"] == "publisher-version" and publisher:
        comparison = "match" if publisher["value"] == discovery["value"] else "changed"
    issue = None
    if pin:
        if pin["kind"] == "sha256":
            comparable = original is not None and original["layer"] == pin["layer"]
            matches = comparable and original["sha256"] == pin["value"]
        else:
            comparable = publisher is not None and publisher["authority"] == pin["authority"]
            matches = comparable and publisher["value"] == pin["value"]
        if not comparable or observation["coverage"] == "unknown":
            issue = "pin-unverifiable"
        elif not matches:
            issue = "pin-mismatch"
    return comparison, issue


def windows(text, excerpt_bytes, view_bytes):
    """Yield unchanged code-point slices. Keep adjacent context on both sides when it fits."""
    widths = bytes(len(char.encode("utf-8")) for char in text)
    # At most one quarter of a view per excerpt, leaving room for surrounding context.
    maximum = min(excerpt_bytes, max(1, view_bytes // 4))
    if any(width > maximum for width in widths):
        raise Rejected("E_VIEW_LIMIT")
    group = []
    used = 0
    segments = list(_segments(text, widths, maximum))
    first = 0
    for index, (start, end, size) in enumerate(segments):
        if group and (len(group) >= 12 or used + size > max(maximum, view_bytes // 2)):
            yield _surround(widths, segments, first, index, group, used, view_bytes)
            group, used = [], 0
            first = index
        group.append((start, end))
        used += size
    if group:
        yield _surround(widths, segments, first, len(segments), group, used, view_bytes)


def observation_view(observation, source_id, text, window):
    start, end, core, locations, _ = window
    locators = [locator(left, right) for left, right in locations]
    return {"observation_id": observation["id"], "source_id": source_id,
            "origin_url": observation["origin"]["url"], "versions": observation["versions"],
            "representation_sha256": observation["representation_sha256"],
            "context_start": start, "context_text": text[start:end], "core": core,
            "handles": [{"id": evidence_id(observation["id"], loc), "locator": loc} for loc in locators]}


def _segments(text, widths, maximum):
    start = size = 0
    for end, (char, width) in enumerate(zip(text, widths)):
        if size + width > maximum:
            yield start, end, size
            start, size = end, 0
        size += width
        boundary = char == "\n" or (char in ".!?" and end + 1 < len(text) and text[end + 1] in " \t")
        if boundary:
            yield start, end + 1, size
            start, size = end + 1, 0
    if size:
        yield start, len(text), size


def _surround(widths, segments, first, stop, group, used, limit):
    left, right = group[0][0], group[-1][1]
    pool = min((limit - used) // 2, 4000)
    remaining = pool
    while left > 0 and widths[left - 1] <= remaining:
        left -= 1
        remaining -= widths[left]
    remaining = pool
    while right < len(widths) and widths[right] <= remaining:
        remaining -= widths[right]
        right += 1
    core = locator(group[0][0], group[-1][1])
    neighbors = segments[max(0, first - 12):first] + segments[stop:stop + 12]
    handles = group + [(start, end) for start, end, _ in neighbors if left <= start < end <= right]
    adjacent = (first == 0 or segments[first - 1][0] >= left) and (
        stop == len(segments) or segments[stop][1] <= right)
    return left, right, core, handles, adjacent
