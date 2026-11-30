"""실제 PR 스캔·게시: 저장소 PR의 워크플로우를 분석해 결과를 PR 코멘트로 올린다.

사용:
    python scripts/scan_pr.py <owner/repo> <PR번호> [--dry-run]

.env 의 GITHUB_TOKEN(쓰기 권한)과, 수정안 생성 시 LLM 키를 사용한다.
--dry-run 은 게시하지 않고 리포트만 출력한다.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # pragma: no cover
    pass

from app.config import load_settings  # noqa: E402
from app.github import client as gh  # noqa: E402
from app.pipeline import build_llm, format_report, run_pipeline  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    dry_run = "--dry-run" in argv
    args = [a for a in argv if not a.startswith("--")]
    if len(args) < 2:
        print("사용법: python scripts/scan_pr.py <owner/repo> <PR번호> [--dry-run]")
        return 2
    repo, pr_number = args[0], int(args[1])

    settings = load_settings()
    token = settings.github_token
    if not token:
        print("GITHUB_TOKEN 이 필요합니다 (.env).")
        return 2

    head = gh.get_pull_request_head(repo, pr_number, token=token, api_url=settings.github_api_url)
    if not head:
        print(f"PR #{pr_number} 의 head 를 조회하지 못했습니다.")
        return 1

    workflows = gh.collect_workflows(repo, head, token=token, api_url=settings.github_api_url)
    items = run_pipeline(workflows, build_llm())
    report = format_report(items)
    print(report)

    if dry_run:
        print("\n(--dry-run: 게시하지 않음)")
        return 0

    url = gh.post_pr_comment(repo, pr_number, report, token=token, api_url=settings.github_api_url)
    if url:
        print(f"\n✅ PR 코멘트 게시됨: {url}")
        return 0
    print("\n게시 실패 (토큰 권한·PR 번호 확인).")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
