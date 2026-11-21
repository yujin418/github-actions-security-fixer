"""데모: 전체 파이프라인(탐지→수정안→검증→PR 코멘트)을 실제 코드 경로로 시연.

실행:  python scripts/demo_pipeline.py

app.pipeline.run_pipeline 를 그대로 사용하며, LLM 자리에는 데모용 클라이언트를 넣는다.
데모 클라이언트는 LLM 응답을 흉내 내어 기계적으로 고친 전체 워크플로우를 돌려준다.
실제 운영에서는 ANTHROPIC_API_KEY·LLM_MODEL 설정 시 실제 모델이 그 자리를 대신한다.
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

from app.fixer.mechanical import MechanicalLLM  # noqa: E402
from app.pipeline import format_report, run_pipeline  # noqa: E402

TARGETS = ["unpinned-actions.yml", "excessive-permissions.yml"]


def main() -> int:
    print("전체 파이프라인 데모: 탐지 → 수정안 → 검증 → PR 코멘트")
    print("※ 수정안은 데모용(기계적) 응답, 실제 운영 시 LLM이 생성\n")

    workflows = {}
    for name in TARGETS:
        path = REPO / "tests" / "workflows" / "vulnerable" / name
        workflows[f".github/workflows/{name}"] = path.read_text(encoding="utf-8")

    items = run_pipeline(workflows, MechanicalLLM())

    for item in items:
        print("=" * 72)
        print(f"파일: {item.file}")
        for finding in item.findings:
            print(f"  [탐지] [{finding.severity.upper()}] {finding.rule_id} (L{finding.line}): {finding.evidence}")
        if item.validation is not None:
            mark = "✅ 통과" if item.validation.passed else "⚠️ 검토 필요"
            print(f"  [검증] {item.validation.detail} -> {mark}")
    print("=" * 72)
    print("\n--- PR 코멘트 미리보기 ---\n")
    print(format_report(items))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
