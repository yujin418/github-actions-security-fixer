"""Tests for the week-3 detection rules.

Run from the repository root:  python -m pytest
"""

from __future__ import annotations

from pathlib import Path

from app.analyzer import analyze_file, analyze_text

REPO_ROOT = Path(__file__).resolve().parents[1]
VULN = REPO_ROOT / "tests" / "workflows" / "vulnerable"
SAFE = REPO_ROOT / "tests" / "workflows" / "safe"


def _rule_ids(findings) -> set[str]:
    return {f.rule_id for f in findings}


# --- vulnerable examples are detected ---------------------------------------

def test_script_injection_detected():
    findings = analyze_file(VULN / "script-injection.yml")
    assert "script-injection" in _rule_ids(findings)
    hit = next(f for f in findings if f.rule_id == "script-injection")
    assert hit.severity == "high"
    assert hit.line > 0
    assert "github.event.issue.title" in hit.evidence.replace(" ", "")


def test_excessive_permissions_detected():
    findings = analyze_file(VULN / "excessive-permissions.yml")
    assert "excessive-permissions" in _rule_ids(findings)
    hit = next(f for f in findings if f.rule_id == "excessive-permissions")
    assert "write-all" in hit.evidence


def test_unpinned_actions_detected():
    findings = analyze_file(VULN / "unpinned-actions.yml")
    unpinned = [f for f in findings if f.rule_id == "unpinned-actions"]
    # both the tag ref and the branch ref should be reported, on distinct lines
    assert len(unpinned) == 2
    assert len({f.line for f in unpinned}) == 2


# --- safe examples produce no findings --------------------------------------

def test_safe_script_injection_clean():
    findings = analyze_file(SAFE / "script-injection.yml")
    assert findings == []


def test_safe_least_privilege_clean():
    findings = analyze_file(SAFE / "least-privilege.yml")
    assert findings == []


# --- behavioral details -----------------------------------------------------

def test_sha_pinned_action_is_not_flagged():
    text = """
name: t
on: [push]
permissions:
  contents: read
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
        with:
          persist-credentials: false
"""
    assert analyze_text(text) == []


def test_local_action_is_not_flagged():
    text = """
name: t
on: [push]
permissions:
  contents: read
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: ./.github/actions/local
"""
    assert analyze_text(text) == []


def test_missing_permissions_is_low_severity():
    text = """
name: t
on: [push]
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo hi
"""
    findings = analyze_text(text)
    perms = [f for f in findings if f.rule_id == "excessive-permissions"]
    assert len(perms) == 1
    assert perms[0].severity == "low"


def test_trusted_context_in_run_is_not_injection():
    text = """
name: t
on: [push]
permissions:
  contents: read
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo "${{ github.sha }}"
"""
    findings = analyze_text(text)
    assert all(f.rule_id != "script-injection" for f in findings)


def test_script_injection_in_github_script():
    # run 뿐 아니라 actions/github-script 의 script 싱크도 탐지해야 한다 (zizmor 비교로 보완).
    text = """
name: t
on: [issues]
permissions:
  issues: write
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/github-script@11bd71901bbe5b1630ceea73d27597364c9af683
        with:
          script: |
            console.log("${{ github.event.issue.title }}")
"""
    findings = analyze_text(text)
    assert any(f.rule_id == "script-injection" for f in findings)


def test_github_script_trusted_input_not_flagged():
    text = """
name: t
on: [push]
permissions:
  contents: read
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/github-script@11bd71901bbe5b1630ceea73d27597364c9af683
        with:
          script: |
            console.log("${{ github.sha }}")
"""
    findings = analyze_text(text)
    assert all(f.rule_id != "script-injection" for f in findings)


def test_artipacked_detected_when_persist_credentials_missing():
    text = """
name: t
on: [push]
permissions:
  contents: read
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
"""
    findings = analyze_text(text)
    assert any(f.rule_id == "artipacked" for f in findings)


def test_artipacked_not_flagged_when_persist_credentials_false():
    text = """
name: t
on: [push]
permissions:
  contents: read
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
        with:
          persist-credentials: false
"""
    findings = analyze_text(text)
    assert all(f.rule_id != "artipacked" for f in findings)


def test_pwn_request_detected():
    findings = analyze_file(VULN / "pwn-request.yml")
    assert any(f.rule_id == "pwn-request" for f in findings)


def test_pwn_request_not_flagged_without_head_checkout():
    # pull_request_target 이지만 외부 head 를 checkout 하지 않으면 미탐지
    text = """
name: t
on:
  pull_request_target:
permissions:
  contents: read
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - run: echo safe
"""
    findings = analyze_text(text)
    assert all(f.rule_id != "pwn-request" for f in findings)


def test_pwn_request_not_flagged_on_plain_pull_request():
    # 일반 pull_request 에서 head checkout 은 pwn-request 아님
    text = """
name: t
on: [pull_request]
permissions:
  contents: read
jobs:
  j:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683
        with:
          ref: ${{ github.event.pull_request.head.sha }}
          persist-credentials: false
"""
    findings = analyze_text(text)
    assert all(f.rule_id != "pwn-request" for f in findings)


def test_invalid_yaml_returns_empty():
    assert analyze_text("::: not valid yaml :::\n  - [") == []
