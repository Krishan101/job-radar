"""Resolve go.vansh.nyc short links by reading the redirect target (the target site is not contacted)."""
import urllib.error
import urllib.request


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_opener = urllib.request.build_opener(_NoRedirect)


def resolve_short_link(url, timeout=10, opener=_opener):
    """Return the redirect target, or None if it can't be resolved."""
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "job-radar"})
    try:
        opener.open(req, timeout=timeout)
        return None  # no redirect
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308):
            target = e.headers.get("Location", "")
            return target if target.startswith(("http://", "https://")) else None
        return None
    except (urllib.error.URLError, TimeoutError, ConnectionError, ValueError):
        return None
