"""통합 평가: 워크플로우 묶음(테스트 저장소)에 전체 파이프라인을 돌려 집계.

측정 항목(프로젝트 평가 계획 대응):
- 탐지 결과: 취약 예제 탐지 건수(규칙별), 정상 예제 오탐 수
- 수정 효과: 규칙 기반 수정 후 취약점 해소(검증 통과) 비율

실행:  python scripts/evaluate.py
기본은 규칙 기반(MechanicalLLM, 결정적). 실제 LLM 로 평가하려면 .env 에 키를 넣고
build_llm() 을 쓰도록 바꿀 수 있다(비용·비결정성 주의).
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # pragma: no cover
    pass

from app.analyzer import analyze_text  # noqa: E402
from app.fixer.mechanical import MechanicalLLM  # noqa: E402
from app.pipeline import run_pipeline  # noqa: E402

VULN = REPO / "tests" / "workflows" / "vulnerable"
SAFE = REPO / "tests" / "workflows" / "safe"


def _load(directory: Path) -> dict[str, str]:
    return {
        f".github/workflows/{p.name}": p.read_text(encoding="utf-8")
        for p in sorted(directory.glob("*.yml"))
    }


def main() -> int:
    vuln = _load(VULN)
    safe = _load(SAFE)
    llm = MechanicalLLM()

    print("=" * 60)
    print("통합 평가 (규칙 기반 수정 베이스라인)")
    print("=" * 60)
    print(f"검사 파일: 취약 {len(vuln)}개 · 정상 {len(safe)}개\n")

    # 1) 탐지
    vuln_items = run_pipeline(vuln, llm)
    rule_counts: Counter = Counter()
    for item in vuln_items:
        for finding in item.findings:
            rule_counts[finding.rule_id] += 1
    total_findings = sum(rule_counts.values())

    print(f"[탐지] 취약 예제에서 총 {total_findings}건")
    for rule, n in sorted(rule_counts.items()):
        print(f"   - {rule}: {n}건")

    # 2) 오탐 (정상 예제)
    safe_items = run_pipeline(safe, None)
    fp = sum(len(it.findings) for it in safe_items)
    print(f"\n[오탐] 정상 예제 {len(safe)}개 중 오탐 {fp}건", "(없음 ✅)" if fp == 0 else "")

    # 3) 수정 효과 (규칙별 해소/잔존)
    resolved_rules: Counter = Counter()
    remaining_rules: Counter = Counter()
    fully_clean = 0
    print("\n[수정 효과] 규칙 기반 수정 후 재분석 (규칙별 해소/잔존)")
    for item in vuln_items:
        name = item.file.split("/")[-1]
        before = {f.rule_id for f in item.findings}
        after = {f.rule_id for f in analyze_text(item.fixed_text or "", item.file)}
        resolved = sorted(before - after)
        remaining = sorted(after)
        for r in resolved:
            resolved_rules[r] += 1
        for r in remaining:
            remaining_rules[r] += 1
        if not remaining:
            fully_clean += 1
        print(f"   - {name}: 해소 {resolved or '-'} / 잔존 {remaining or '-'}")

    print(f"\n   완전 해소 파일: {fully_clean}/{len(vuln_items)}")
    print(f"   규칙별 해소: {dict(resolved_rules)}")
    print(f"   규칙별 잔존: {dict(remaining_rules)}")

    print("\n" + "=" * 60)
    print("※ 규칙 기반 수정은 unpinned·write-all·artipacked·단순 script-injection 을 해소. "
          "pwn-request 는 구조 분리가 필요해 자동 수정 불가 → 검토 대상(잔존).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
