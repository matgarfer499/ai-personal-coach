"""Polite HTTP for the catalogue sync: paced per host, bounded in size, clear when a source fails.

Chain sites get the app name and version with no contact: the client's email is for Open Food
Facts only (`off.user_agent()`, which OFF requests send). Prices are never requested.
"""

from __future__ import annotations

import gzip
import http.client
import io
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib

from coach import __version__, off

# convention: seconds to wait for one answer before giving up (as off.OFF_TIMEOUT_S).
TIMEOUT_S = off.OFF_TIMEOUT_S
# convention: the largest answer read, before or after gunzip (the biggest seen on 2026-12-07 was
# Mercadona's sitemap at about 1 MB); a bigger one is refused, never truncated.
MAX_BYTES = 20_000_000
# convention: waits before retrying a busy (503) answer; then the sync stops with an error.
RETRY_WAITS_S = (30, 60)


class SourceError(ValueError):
    """A source is down, blocks automated reads, or answered something unusable."""


class _SameHostRedirects(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only to the same host over https: a redirect elsewhere would skip the
    sitemap's host check and carry the User-Agent (OFF's holds the contact email). A refused
    redirect surfaces as its HTTP 3xx error."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if new.scheme != "https" or new.hostname != old.hostname:
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_SameHostRedirects())


class Client:
    def __init__(self, opener=_OPENER.open, sleep=time.sleep, clock=time.monotonic):
        self._open, self._sleep, self._clock = opener, sleep, clock
        self._last: dict[str, float] = {}

    def get(
        self, url: str, wait: float = 0, off: bool = False, max_bytes: int | None = None
    ) -> bytes | None:
        """The answer's bytes (gunzipped for a .gz URL), or None when the page does not exist.

        `wait`: the least seconds since the last request to the same host. `off`: an Open Food
        Facts request, which sends the contact email. `max_bytes`: a lower cap than MAX_BYTES."""
        cap = min(max_bytes or MAX_BYTES, MAX_BYTES)
        host = urllib.parse.urlsplit(url).hostname or ""
        agent = _off_agent() if off else f"{_APP}/{__version__}"
        for retry in (*RETRY_WAITS_S, None):
            self._pace(host, wait)
            request = urllib.request.Request(url, headers={"User-Agent": agent})
            try:
                with self._open(request, timeout=TIMEOUT_S) as response:
                    body = _capped(response.read(cap + 1), url, cap)
                return _capped(_gunzip(body, url), url, cap) if url.endswith(".gz") else body
            except urllib.error.HTTPError as err:
                if err.code == 404:
                    return None
                if err.code == 503 and retry is not None:
                    self._sleep(retry)
                    continue
                if err.code == 503:
                    raise SourceError(
                        f"{host} is busy or rate-limited (HTTP 503): try later"
                    ) from None
                raise SourceError(
                    f"{host} answered HTTP {err.code}"
                    + (": it refuses automated reads; stopped" if err.code in (403, 429) else "")
                ) from None
            except http.client.HTTPException as err:
                raise SourceError(f"could not read {host}'s answer: {err!r}") from None
            except OSError as err:  # URLError, timeouts, a connection reset while reading
                raise SourceError(f"could not reach {host}: {err}") from None
        raise AssertionError("unreachable")

    def _pace(self, host: str, wait: float) -> None:
        last = self._last.get(host)
        if last is not None and wait:
            left = last + wait - self._clock()
            if left > 0:
                self._sleep(left)
        self._last[host] = self._clock()


_APP = off.APP_NAME


def _off_agent() -> str:
    return off.user_agent()


def _capped(body: bytes, url: str, cap: int | None = None) -> bytes:
    cap = cap or MAX_BYTES
    if len(body) > cap:
        raise SourceError(f"{url}: answer too large (over {cap} bytes)")
    return body


def _gunzip(body: bytes, url: str) -> bytes:
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(body)) as handle:
            return handle.read(MAX_BYTES + 1)
    except (OSError, EOFError, zlib.error) as err:
        raise SourceError(f"{url}: not a gzip file ({err})") from None
