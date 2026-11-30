"""통합 평가: 워크플로우 묶음(테스트 저장소)에 전체 파이프라인을 돌려 집계.

측정 항목(프로젝트 평가 계획 대응):
- 탐지 결과: 취약 예제 탐지 건수(규칙별), 정상 예제 오탐 수
- 수정 효과: 수정 후 재분석으로 규칙별 해소/잔존

사용:
    python scripts/evaluate.py             # 규칙 기반(결정적, 무료)
    python scripts/evaluate.py --compare   # 규칙 기반 vs 실제 LLM 비교(.env 키 필요, 과금)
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
from app.pipeline import build_llm, run_pipeline  # noqa: E402

VULN = REPO / "tests" / "workflows" / "vulnerable"
SAFE = REPO / "tests" / "workflows" / "safe"


def _load(directory: Path) -> dict[str, str]:
    return {
        f".github/workflows/{p.name}": p.read_text(encoding="utf-8")
        for p in sorted(directory.glob("*.yml"))
    }


def collect_stats(vuln: dict[str, str], safe: dict[str, str], llm) -> dict:
    """주어진 수정기(llm)로 묶음을 평가한 통계를 반환한다."""
    vuln_items = run_pipeline(vuln, llm)
    detect: Counter = Counter()
    for item in vuln_items:
        for finding in item.findings:
            detect[finding.rule_id] += 1

    safe_items = run_pipeline(safe, None)
    false_positives = sum(len(it.findings) for it in safe_items)

    resolved: Counter = Counter()
    remaining: Counter = Counter()
    fully_clean = 0
    per_file = {}
    for item in vuln_items:
        before = {f.rule_id for f in item.findings}
        after = {f.rule_id for f in analyze_text(item.fixed_text or "", item.file)}
        res, rem = sorted(before - after), sorted(after)
        for r in res:
            resolved[r] += 1
        for r in rem:
            remaining[r] += 1
        if not rem:
            fully_clean += 1
        per_file[item.file.split("/")[-1]] = (res, rem)

    return {
        "detect": dict(detect),
        "false_positives": false_positives,
        "resolved": dict(resolved),
        "remaining": dict(remaining),
        "fully_clean": fully_clean,
        "total": len(vuln_items),
        "per_file": per_file,
    }


def print_stats(label: str, stats: dict, detail: bool = True) -> None:
    print(f"\n[{label}]")
    print(f"  탐지: 총 {sum(stats['detect'].values())}건 {stats['detect']}")
    print(f"  오탐(정상 예제): {stats['false_positives']}건")
    if detail:
        for name, (res, rem) in stats["per_file"].items():
            print(f"   - {name}: 해소 {res or '-'} / 잔존 {rem or '-'}")
    print(f"  완전 해소 파일: {stats['fully_clean']}/{stats['total']}")
    print(f"  규칙별 해소: {stats['resolved']} / 잔존: {stats['remaining']}")


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    compare = "--compare" in argv

    vuln, safe = _load(VULN), _load(SAFE)
    print("=" * 60)
    print("통합 평가" + (" (규칙 기반 vs 실제 LLM 비교)" if compare else " (규칙 기반 수정 베이스라인)"))
    print("=" * 60)
    print(f"검사 파일: 취약 {len(vuln)}개 · 정상 {len(safe)}개")

    rule_stats = collect_stats(vuln, safe, MechanicalLLM())
    print_stats("규칙 기반", rule_stats)

    if compare:
        llm = build_llm()
        if llm is None:
            print("\n[실제 LLM] 키가 없어 생략 (.env 에 OPENAI_API_KEY/ANTHROPIC_API_KEY 설정 후 재실행)")
        else:
            llm_stats = collect_stats(vuln, safe, llm)
            print_stats(f"실제 LLM ({getattr(llm, 'name', '?')})", llm_stats, detail=False)
            print("\n[비교] 완전 해소 파일 — "
                  f"규칙 기반 {rule_stats['fully_clean']}/{rule_stats['total']} "
                  f"vs LLM {llm_stats['fully_clean']}/{llm_stats['total']}")

    print("\n" + "=" * 60)
    print("※ 규칙 기반은 unpinned·write-all·artipacked·단순 script-injection 을 해소. "
          "pwn-request 등 구조적 수정은 LLM/수동 검토 대상.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
