"""Unpinned action 을 '실제' 커밋 SHA 로 고정한다.

8주차 평가에서 규칙 기반 수정은 placeholder SHA 를 썼다(패턴 해소만). 여기서는
GitHub API 로 태그/브랜치를 대응하는 커밋 SHA 로 조회해 **실제 동작하는** 고정을
만든다. 조회(resolver)는 주입식이라 네트워크 없이 테스트할 수 있다.
"""

from __future__ import annotations

import re
from typing import Callable

# resolver(repo, ref) -> sha | None
Resolver = Callable[[str, str], "str | None"]

_USES_RE = re.compile(r"([ \t]*)uses:\s*([^\s@]+)@(\S+)")


def _repo_of(action: str) -> str | None:
    """owner/repo 또는 owner/repo/sub -> owner/repo."""
    parts = action.split("/")
    if len(parts) < 2:
        return None
    return "/".join(parts[:2])


def pin_actions(text: str, resolver: Resolver) -> str:
    """unpinned uses 를 resolver 로 조회한 커밋 SHA 로 고정한 텍스트를 반환한다."""

    def repl(match: re.Match) -> str:
        indent, action, ref = match.group(1), match.group(2), match.group(3)
        if re.fullmatch(r"[0-9a-f]{40}", ref):
            return match.group(0)  # 이미 고정됨
        if action.startswith("./") or action.startswith("docker://"):
            return match.group(0)
        repo = _repo_of(action)
        if repo is None:
            return match.group(0)
        sha = resolver(repo, ref)
        if not sha:
            return match.group(0)  # 조회 실패 시 원본 유지(검토 대상)
        return f"{indent}uses: {action}@{sha}  # {ref}"

    return _USES_RE.sub(repl, text)


def github_resolver(token: str | None = None, api_url: str = "https://api.github.com") -> Resolver:
    """GitHub API 로 ref 를 SHA 로 바꾸는 resolver 를 만든다."""
    from app.github.client import resolve_ref_to_sha

    def resolve(repo: str, ref: str) -> str | None:
        return resolve_ref_to_sha(repo, ref, token=token, api_url=api_url)

    return resolve
