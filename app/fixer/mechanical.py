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

# 40자리 16진수(= 우리 규칙이 '고정됨'으로 인정). 평가용 placeholder.
PLACEHOLDER_SHA = "a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0"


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
