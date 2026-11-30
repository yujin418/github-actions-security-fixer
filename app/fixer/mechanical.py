"""규칙 기반(결정적) 수정 — AI 수정과 비교하기 위한 베이스라인.

프로젝트 평가 계획의 "규칙 기반 수정 vs AI 수정 비교"를 위해, 네트워크·LLM 없이
기계적으로 고칠 수 있는 패턴만 수정한다.

- unpinned action -> 커밋 SHA 고정
- permissions: write-all -> contents: read

주의: SHA 고정에 쓰는 값은 평가용 placeholder 다. 실제 운영에서는 GitHub API 로
태그를 대응하는 커밋 SHA 로 조회해야 하며, 여기서는 "패턴 해소" 측정만 한다.
"""

from __future__ import annotations

import re

from app.analyzer.detectors import _EXPR_RE, _UNTRUSTED_RE

# 40자리 16진수(= 우리 규칙이 '고정됨'으로 인정). 평가용 placeholder.
PLACEHOLDER_SHA = "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0"


def _fix_script_injection(text: str) -> str:
    """단일 행 run 의 신뢰할 수 없는 ${{ }} 를 env 로 바인딩하고 $VAR 로 치환한다.

    간단한 케이스(한 줄 run, 기존 env 없음)만 다룬다. 블록 스칼라(run: |)나
    이미 env 가 있는 스텝은 그대로 두어 안전하게 처리한다. `on:` 키가 사라지지
    않도록 YAML 재직렬화 없이 텍스트로만 수정한다.
    """
    lines = text.split("\n")
    out: list[str] = []
    counter = 0
    for line in lines:
        match = re.match(r"^([ \t]*)run:[ \t]*(\S.*)$", line)
        if not match:
            out.append(line)
            continue
        indent, run_val = match.group(1), match.group(2)
        untrusted = [
            m for m in _EXPR_RE.finditer(run_val)
            if _UNTRUSTED_RE.search(re.sub(r"\s+", "", m.group(1)))
        ]
        if not untrusted:
            out.append(line)
            continue
        env_block = [f"{indent}env:"]
        new_val = run_val
        for m in untrusted:
            counter += 1
            var = f"UNTRUSTED_INPUT_{counter}"
            env_block.append(f"{indent}  {var}: {m.group(0)}")
            new_val = new_val.replace(m.group(0), f"${var}")
        out.extend(env_block)
        out.append(f"{indent}run: {new_val}")
    return "\n".join(out)


def _fix_artipacked(text: str) -> str:
    """checkout 스텝에 persist-credentials: false 가 없으면 추가한다.

    이미 with/persist-credentials 가 있는 스텝은 건드리지 않는다(중복 방지).
    """
    lines = text.split("\n")
    out: list[str] = []
    n = len(lines)
    i = 0
    while i < n:
        line = lines[i]
        if not re.match(r"^[ \t]*(?:- )?uses:[ \t]*actions/checkout@\S+", line):
            out.append(line)
            i += 1
            continue
        uses_col = line.index("uses:")
        indent = " " * uses_col
        has_block = False
        for k in range(i + 1, min(i + 8, n)):
            nxt = lines[k]
            if not nxt.strip():
                continue
            if len(nxt) - len(nxt.lstrip()) < uses_col:
                break  # 스텝을 벗어남
            if "persist-credentials" in nxt or re.match(rf"^{indent}with\s*:", nxt):
                has_block = True
                break
        out.append(line)
        if not has_block:
            out.append(f"{indent}with:")
            out.append(f"{indent}  persist-credentials: false")
        i += 1
    return "\n".join(out)


def mechanical_fix(text: str) -> str:
    """기계적으로 수정 가능한 패턴만 고친 전체 워크플로우 텍스트를 반환한다."""

    def pin(match: re.Match) -> str:
        indent, repo, ref = match.group(1), match.group(2), match.group(3)
        if re.fullmatch(r"[0-9a-f]{40}", ref):
            return match.group(0)
        return f"{indent}uses: {repo}@{PLACEHOLDER_SHA}  # {ref}"

    text = re.sub(r"([ \t]*)uses:\s*([^\s@]+)@(\S+)", pin, text)
    text = re.sub(
        r"(?m)^([ \t]*)permissions:\s*write-all\s*$",
        r"\1permissions:\n\1  contents: read",
        text,
    )
    text = _fix_script_injection(text)
    text = _fix_artipacked(text)
    return text


class MechanicalLLM:
    """규칙 기반 수정을 LLM 인터페이스(`complete`)로 감싼 베이스라인 클라이언트.

    결정적이라 평가·통합 테스트·데모에서 재현 가능한 결과를 준다.
    """

    name = "mechanical"

    def complete(self, prompt: str) -> str:
        match = re.search(r"원본 워크플로우:\s*```yaml\s*(.*?)```", prompt, re.DOTALL)
        original = match.group(1) if match else ""
        return f"```yaml\n{mechanical_fix(original)}\n```"
