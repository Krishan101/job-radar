"""TESTS.md F1-F8. HTTP is faked; no network."""
import io
import urllib.error

from job_radar import fetch as f


class Resp:
    def __init__(self, body=b"data", etag='"e1"'):
        self._body, self.headers = body, {"ETag": etag}

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass


def http_error(code):
    return urllib.error.HTTPError("u", code, "x", {}, io.BytesIO())


class Opener:
    """Plays back a list of outcomes (Resp or exception) and records requests."""
    def __init__(self, *outcomes):
        self.outcomes, self.requests = list(outcomes), []

    def __call__(self, req, timeout):
        self.requests.append((req, timeout))
        o = self.outcomes.pop(0)
        if isinstance(o, BaseException):
            raise o
        return o


U = "https://example.test/f"
sleeps = []
NOSLEEP = sleeps.append


def test_f1_ok_returns_body_and_etag():
    r = f.fetch(U, opener=Opener(Resp(b"hello", '"abc"')), sleep=NOSLEEP)
    assert (r.status, r.body, r.etag) == ("ok", b"hello", '"abc"')


def test_f2_sends_if_none_match_and_handles_304():
    op = Opener(http_error(304))
    r = f.fetch(U, etag='"abc"', opener=op, sleep=NOSLEEP)
    assert r.status == "unchanged" and r.etag == '"abc"'
    assert op.requests[0][0].get_header("If-none-match") == '"abc"'


def test_f3_404_is_error_without_retry():
    op = Opener(http_error(404))
    r = f.fetch(U, opener=op, sleep=NOSLEEP)
    assert r.status == "error" and r.error == "HTTP 404" and len(op.requests) == 1 and not r.temporary


def test_f4_retries_5xx_then_succeeds():
    waits = []
    r = f.fetch(U, opener=Opener(http_error(503), http_error(503), Resp()), sleep=waits.append)
    assert r.status == "ok" and waits == [2, 8]


def test_f5_429_three_times_fails():
    op = Opener(http_error(429), http_error(429), http_error(429))
    r = f.fetch(U, opener=op, sleep=NOSLEEP)
    assert r.status == "error" and r.error == "HTTP 429" and len(op.requests) == 3 and r.temporary


def test_f6_timeout_fails_after_retries():
    r = f.fetch(U, opener=Opener(TimeoutError(), TimeoutError(), TimeoutError()), sleep=NOSLEEP)
    assert r.status == "error" and "TimeoutError" in r.error and r.temporary


def test_f8_raw_url_and_timeouts():
    assert f.raw_url("SimplifyJobs/New-Grad-Positions", ".github/scripts/listings.json") == \
        "https://raw.githubusercontent.com/SimplifyJobs/New-Grad-Positions/HEAD/.github/scripts/listings.json"
    assert f.timeout_for("x.json") == 60 and f.timeout_for("README.md") == 30


CFG = {"sources": [
    {"id": "a", "repo": "o/a", "adapter": "jobright_md", "path": "README.md", "type": "internship"},
    {"id": "b", "repo": "o/b", "adapter": "speedyapply_md", "files": {"README.md": "internship", "NG.md": "full_time"}},
]}


def test_f3_one_source_failing_does_not_stop_others():
    def opener(req, timeout):
        if "/o/a/" in req.full_url:
            raise RuntimeError("boom")  # unexpected error type, still isolated
        return Resp()
    res = f.fetch_all(CFG, {}, opener=opener, sleep=NOSLEEP)
    assert f.source_failed(res["a"]) and "RuntimeError" in res["a"]["README.md"].error
    assert not f.source_failed(res["b"]) and set(res["b"]) == {"README.md", "NG.md"}


def test_etag_lookup_key_is_repo_and_path():
    op = Opener(http_error(304))
    f.fetch_source(CFG["sources"][0], {"o/a/README.md": '"x"'}, opener=op, sleep=NOSLEEP)
    assert op.requests[0][0].get_header("If-none-match") == '"x"'


def test_f7_main_exits_nonzero_when_all_fail(monkeypatch, tmp_path):
    cfg = tmp_path / "c.yaml"
    cfg.write_text("timezone: UTC\nsources: [{id: a, repo: o/a, adapter: jobright_md, path: p, type: internship}]")
    monkeypatch.setattr(f, "fetch", lambda *a, **k: f.FetchResult("error", error="HTTP 404"))
    assert f.main([str(cfg)]) == 1


def test_last_commit_time():
    body = b'[{"commit": {"committer": {"date": "2026-12-08T23:23:40Z"}}}]'
    t = f.last_commit_time("speedyapply/x", "README.md", opener=Opener(Resp(body)))
    assert t.isoformat() == "2026-12-08T23:23:40+00:00"
    assert f.last_commit_time("o/r", "p", opener=Opener(http_error(403))) is None
    assert f.last_commit_time("o/r", "p", opener=Opener(Resp(b"[]"))) is None
