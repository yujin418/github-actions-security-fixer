# 10주차: 탐지·수정 조건 보완

- 기간: 11/30~12/20 (README 개발 계획 기준) · 문서 작성일: 2026-11-30
- 주제: 8~9주차의 평가·비교에서 드러난 **"실패·미완" 항목 3가지를 보완**한다.

## 1. 이번 주 목표

통합 평가(8주차)와 zizmor 비교(9주차)에서 드러난 약점을 발전시킨다.

| 실패/미완 | 어디서 드러났나 | 보완 |
| --- | --- | --- |
| Unpinned 수정이 placeholder SHA | 8주차 평가(기능 유지 X) | GitHub API로 **실제 커밋 SHA 조회** |
| Artipacked 미탐지 | 9주차 zizmor 비교 | **탐지 규칙 추가** |
| 단순 Script Injection 미해소 | 8주차 평가(규칙 기반 실패) | **env 바인딩 기계 수정** 추가 |

## 2. 구현한 것

| 파일 | 내용 |
| --- | --- |
| `rules/artipacked.yml`, `app/analyzer/detectors.py` | **Artipacked 탐지**: checkout 에 persist-credentials: false 미설정 |
| `app/github/client.py` | `resolve_ref_to_sha`: 태그/브랜치 → 실제 커밋 SHA 조회 |
| `app/fixer/pin.py` | `pin_actions`/`github_resolver`: 실제 SHA 로 고정(resolver 주입식) |
| `app/fixer/mechanical.py` | 단순 run 인젝션을 **env 바인딩 + $VAR** 로 기계 수정 |
| `app/validator/__init__.py` | '새 취약점' 판정을 **규칙 단위**로 보완(같은 줄 수정 시 오판 방지) |
| `scripts/evaluate.py` | 규칙별 **해소/잔존**을 재분석으로 정직하게 집계 |

## 3. 설계 결정

- **Artipacked**: zizmor가 잡던 credential 유출 패턴을 우리도 탐지. 자동 수정은 다음 과제(탐지만 추가).
- **실제 SHA 조회**: 조회(resolver)를 주입식으로 두어, 네트워크 없이 테스트하고 실제는 `github_resolver(token)` 로 연결한다. placeholder가 아닌 **실제 동작하는 고정**.
- **Script Injection 기계 수정**: `on:` 키가 사라지지 않도록 YAML 재직렬화 없이 **텍스트로만** 수정한다. 단순 케이스(한 줄 run, 기존 env 없음)만 다루고, 복잡한 경우는 AI 수정/수동 검토로 남긴다.
- **검증 보완**: 근거 문자열은 수정으로 바뀔 수 있으므로(같은 줄의 다른 규칙), '새 취약점'은 before에 없던 **규칙(rule_id)** 이 등장한 경우로 판정한다.

## 4. 한계

- Artipacked는 **탐지만**이며 자동 수정은 미구현(평가에서 "잔존"으로 표기).
- 실제 SHA 조회·실제 LLM 수정은 네트워크/키가 필요해 테스트는 주입·모킹으로 검증.
- Script Injection 기계 수정은 **단순 케이스 한정**(블록 스칼라·기존 env 있는 스텝 제외).

## 5. 검증 결과

```text
python -m pytest        # 52 passed (기존 44 + pin 6 + artipacked 2)

python scripts/evaluate.py
# [탐지] 총 9건 (artipacked 3 · excessive 2 · script-injection 1 · unpinned 3)
# [오탐] 정상 예제 0건 ✅
# [수정 효과] 규칙별 해소: excessive 2 · unpinned 2 · script-injection 1
#            규칙별 잔존: artipacked 3 (탐지만, 자동수정 미구현)
#            완전 해소 파일: 1/4
```

## 6. 다음 단계

1. Artipacked **자동 수정**(persist-credentials: false 추가) 구현.
2. 실제 LLM 수정 vs 규칙 기반 수정의 해소율 비교.
3. 통과한 수정안을 PR 코멘트/브랜치로 게시.

## 7. 관련 문서 및 커밋

- [프로젝트 소개](../README.md)
- [8주차 통합 테스트·평가](week8-integration.md) · [9주차 기존 도구 비교](week9-comparison.md)
- 커밋: 이 문서 커밋 시 해시 기록.
