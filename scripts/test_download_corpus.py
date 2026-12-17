import hashlib

import httpx2
import pytest

import download_corpus as corpus

URL = "https://www.meity.gov.in/sample.pdf"


@pytest.mark.parametrize("existing", [False, True])
@pytest.mark.parametrize(
    ("content_type", "error"),
    [("text/html", "expected PDF"), ("application/pdf", "missing PDF signature")],
)
def test_html_response_never_publishes_or_overwrites(
    tmp_path, monkeypatch, existing, content_type, error
):
    raw = tmp_path / "data/raw"
    raw.mkdir(parents=True)
    monkeypatch.setattr(corpus, "ROOT", tmp_path)
    monkeypatch.setattr(corpus, "RAW", raw)
    path = raw / "sample.pdf"
    original = b"preexisting bytes"
    if existing:
        path.write_bytes(original)

    source = {
        "download_url": URL,
        "local_path": "data/raw/sample.pdf",
        "sha256": hashlib.sha256(original).hexdigest(),
        "retrieved_at": "2026-12-17T00:00:00+00:00",
    }
    transport = httpx2.MockTransport(
        lambda _: httpx2.Response(
            200, text="<html>error page</html>", headers={"Content-Type": content_type}
        )
    )
    with httpx2.Client(transport=transport) as client:
        with pytest.raises(corpus.InvalidSource, match=error):
            corpus.process_source(client, source, set(), check_only=False)
    if existing:
        assert path.read_bytes() == original
        assert list(raw.iterdir()) == [path]
    else:
        assert list(raw.iterdir()) == []


def test_official_redirect_cannot_escape_to_an_unofficial_domain():
    requests = []

    def redirect(request):
        requests.append(str(request.url))
        return httpx2.Response(302, headers={"Location": "https://example.com/sample.pdf"})

    with httpx2.Client(transport=httpx2.MockTransport(redirect)) as client:
        with pytest.raises(corpus.InvalidSource, match="official government HTTPS"):
            corpus.download(client, URL)
    assert requests == [URL]


def test_transient_failure_is_retried_at_most_twice(monkeypatch):
    requests = []
    monkeypatch.setattr(corpus.time, "sleep", lambda _: None)

    def unavailable(request):
        requests.append(str(request.url))
        return httpx2.Response(503)

    with httpx2.Client(transport=httpx2.MockTransport(unavailable)) as client:
        with pytest.raises(httpx2.HTTPStatusError):
            corpus.download(client, URL)
    assert requests == [URL] * 3
