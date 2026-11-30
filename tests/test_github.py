"""Tests for GitHub API helpers (fake http client, 오프라인)."""

from __future__ import annotations

from app.github.client import get_pull_request_head, post_pr_comment


class _Resp:
    def __init__(self, status, data):
        self.status_code = status
        self._data = data

    def json(self):
        return self._data


class _Client:
    def __init__(self, resp):
        self._resp = resp
        self.calls = []

    def post(self, url, json=None, headers=None, **kw):
        self.calls.append((url, json))
        return self._resp

    def get(self, url, headers=None, **kw):
        self.calls.append((url, None))
        return self._resp

    def close(self):
        pass


def test_post_pr_comment_returns_url():
    client = _Client(_Resp(201, {"html_url": "https://github.com/o/r/pull/5#c1"}))
    url = post_pr_comment("o/r", 5, "hello", token="t", client=client)
    assert url == "https://github.com/o/r/pull/5#c1"
    assert client.calls[0][0].endswith("/repos/o/r/issues/5/comments")
    assert client.calls[0][1] == {"body": "hello"}


def test_post_pr_comment_requires_token():
    assert post_pr_comment("o/r", 5, "hello", token=None) is None


def test_post_pr_comment_handles_error():
    client = _Client(_Resp(403, {}))
    assert post_pr_comment("o/r", 5, "hello", token="t", client=client) is None


def test_get_pull_request_head():
    sha = "b" * 40
    client = _Client(_Resp(200, {"head": {"sha": sha}}))
    assert get_pull_request_head("o/r", 3, token="t", client=client) == sha
    assert client.calls[0][0].endswith("/repos/o/r/pulls/3")


def test_get_pull_request_head_not_found():
    client = _Client(_Resp(404, {}))
    assert get_pull_request_head("o/r", 999, token="t", client=client) is None
