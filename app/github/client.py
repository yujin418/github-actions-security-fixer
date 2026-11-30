"""Collect workflow files for a repository/ref via the GitHub REST API.

Uses the "contents" API to list ``.github/workflows`` and fetch each YAML
file's content. A missing directory yields an empty result rather than an
error, so a repository without workflows is handled gracefully.
"""

from __future__ import annotations

import base64

import httpx


def _headers(token: str | None) -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def resolve_ref_to_sha(
    repo: str,
    ref: str,
    *,
    token: str | None = None,
    api_url: str = "https://api.github.com",
    client: httpx.Client | None = None,
) -> str | None:
    """태그·브랜치 ref 를 전체 커밋 SHA 로 조회한다. 실패 시 None."""
    owns_client = client is None
    client = client or httpx.Client(timeout=15)
    try:
        resp = client.get(f"{api_url}/repos/{repo}/commits/{ref}", headers=_headers(token))
        if resp.status_code != 200:
            return None
        sha = resp.json().get("sha")
        return sha if isinstance(sha, str) and len(sha) == 40 else None
    finally:
        if owns_client:
            client.close()


def get_pull_request_head(
    repo: str,
    pr_number: int,
    *,
    token: str | None = None,
    api_url: str = "https://api.github.com",
    client: httpx.Client | None = None,
) -> str | None:
    """PR 의 head 커밋 SHA 를 조회한다. 실패 시 None."""
    owns_client = client is None
    client = client or httpx.Client(timeout=15)
    try:
        resp = client.get(f"{api_url}/repos/{repo}/pulls/{pr_number}", headers=_headers(token))
        if resp.status_code != 200:
            return None
        sha = (resp.json().get("head") or {}).get("sha")
        return sha if isinstance(sha, str) else None
    finally:
        if owns_client:
            client.close()


def post_pr_comment(
    repo: str,
    pr_number: int,
    body: str,
    *,
    token: str | None = None,
    api_url: str = "https://api.github.com",
    client: httpx.Client | None = None,
) -> str | None:
    """PR 에 코멘트를 게시하고 생성된 코멘트 URL 을 반환한다. 실패 시 None.

    토큰이 없으면 게시하지 않는다(쓰기 권한 필요).
    """
    if not token:
        return None
    owns_client = client is None
    client = client or httpx.Client(timeout=15)
    try:
        url = f"{api_url}/repos/{repo}/issues/{pr_number}/comments"
        resp = client.post(url, json={"body": body}, headers=_headers(token))
        if resp.status_code not in (200, 201):
            return None
        return resp.json().get("html_url")
    finally:
        if owns_client:
            client.close()


def collect_workflows(
    repo: str,
    ref: str,
    *,
    token: str | None = None,
    api_url: str = "https://api.github.com",
    client: httpx.Client | None = None,
) -> dict[str, str]:
    """Return ``{path: content}`` for every ``.yml``/``.yaml`` workflow file."""
    owns_client = client is None
    client = client or httpx.Client(timeout=15)
    try:
        listing_url = f"{api_url}/repos/{repo}/contents/.github/workflows"
        resp = client.get(listing_url, params={"ref": ref}, headers=_headers(token))
        if resp.status_code == 404:
            return {}
        resp.raise_for_status()

        result: dict[str, str] = {}
        for item in resp.json():
            if item.get("type") != "file":
                continue
            name = item.get("name", "")
            if not (name.endswith(".yml") or name.endswith(".yaml")):
                continue
            file_resp = client.get(item["url"], headers=_headers(token))
            file_resp.raise_for_status()
            encoded = file_resp.json().get("content", "")
            content = base64.b64decode(encoded).decode("utf-8", "replace")
            result[item["path"]] = content
        return result
    finally:
        if owns_client:
            client.close()
