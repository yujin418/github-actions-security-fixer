"""Tests for real SHA pinning (resolver 주입으로 오프라인 검증)."""

from __future__ import annotations

from app.fixer.pin import pin_actions
from app.github.client import resolve_ref_to_sha

_SHA = "0" * 40


def _resolver(mapping):
    return lambda repo, ref: mapping.get((repo, ref))


def test_pin_replaces_unpinned_with_resolved_sha():
    text = "      - uses: actions/checkout@v4\n"
    out = pin_actions(text, _resolver({("actions/checkout", "v4"): _SHA}))
    assert f"actions/checkout@{_SHA}" in out
    assert "# v4" in out


def test_pin_leaves_already_pinned():
    text = f"      - uses: actions/checkout@{_SHA}\n"
    assert pin_actions(text, _resolver({})) == text


def test_pin_leaves_local_and_unresolvable():
    text = "      - uses: ./.github/actions/local\n"
    assert pin_actions(text, _resolver({})) == text
    text2 = "      - uses: actions/setup-node@main\n"
    # resolver 가 못 찾으면 원본 유지(검토 대상)
    assert pin_actions(text2, _resolver({})) == text2


def test_pin_handles_subpath_action():
    text = "      - uses: owner/repo/sub@v1\n"
    out = pin_actions(text, _resolver({("owner/repo", "v1"): _SHA}))
    assert f"owner/repo/sub@{_SHA}" in out


# --- resolve_ref_to_sha (fake http client) ---

class _FakeResp:
    def __init__(self, status, data):
        self.status_code = status
        self._data = data

    def json(self):
        return self._data


class _FakeClient:
    def __init__(self, resp):
        self._resp = resp

    def get(self, url, headers=None, **kw):
        return self._resp

    def close(self):
        pass


def test_resolve_ref_to_sha_ok():
    sha = "a" * 40
    client = _FakeClient(_FakeResp(200, {"sha": sha}))
    assert resolve_ref_to_sha("actions/checkout", "v4", client=client) == sha


def test_resolve_ref_to_sha_not_found():
    client = _FakeClient(_FakeResp(404, {}))
    assert resolve_ref_to_sha("actions/checkout", "nope", client=client) is None
