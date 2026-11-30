"""통합 테스트: 워크플로우 묶음에 전체 파이프라인을 돌려 end-to-end 동작 확인.

규칙 기반(MechanicalLLM, 결정적)으로 실행해 재현 가능하다.
"""

from __future__ import annotations

from pathlib import Path

from app.fixer.mechanical import MechanicalLLM
from app.pipeline import format_report, run_pipeline

REPO = Path(__file__).resolve().parents[1]
VULN = REPO / "tests" / "workflows" / "vulnerable"
SAFE = REPO / "tests" / "workflows" / "safe"


def _load(directory: Path) -> dict[str, str]:
    return {
        f".github/workflows/{p.name}": p.read_text(encoding="utf-8")
        for p in sorted(directory.glob("*.yml"))
    }


def _by_name(items):
    return {it.file.split("/")[-1]: it for it in items}


def test_safe_corpus_has_no_false_positives():
    items = run_pipeline(_load(SAFE), None)
    assert items == []


def test_vulnerable_corpus_all_detected():
    items = run_pipeline(_load(VULN), MechanicalLLM())
    assert len(items) == len(_load(VULN))
    assert all(it.findings for it in items)


def test_mechanical_resolves_unpinned_permissions_and_multi():
    items = _by_name(run_pipeline(_load(VULN), MechanicalLLM()))
    for name in ("unpinned-actions.yml", "excessive-permissions.yml", "multi-issue.yml"):
        assert items[name].validation is not None
        assert items[name].validation.passed, f"{name} 가 해소되지 않음"


def test_mechanical_resolves_simple_script_injection():
    # env 바인딩 기계 수정으로 단순 run 인젝션도 해소된다(9주차 보완).
    items = _by_name(run_pipeline(_load(VULN), MechanicalLLM()))
    si = items["script-injection.yml"]
    assert si.validation is not None
    assert si.validation.passed is True


def test_report_renders_for_corpus():
    items = run_pipeline(_load(VULN), MechanicalLLM())
    report = format_report(items)
    assert "보안 점검 결과" in report
    assert "multi-issue.yml" in report
