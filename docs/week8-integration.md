# 8주차: 테스트 저장소 통합 테스트 및 평가

- 기간: 11/16~11/22 (README 개발 계획 기준) · 문서 작성일: 2026-11-21
- 주제: 전체 파이프라인을 워크플로우 묶음에 돌려 **탐지·수정 해소·오탐**을 통합 평가하고, AI 수정과 비교할 **규칙 기반 수정 베이스라인**을 추가한다.
- 범위: 통합 테스트와 평가 리포트까지. 실제 저장소 PR 게시는 다음(보완) 단계.

## 1. 이번 주 목표

7주차까지 연결한 파이프라인(탐지→수정안→검증→결과)을 **여러 워크플로우(테스트 저장소)에 한꺼번에** 돌려 end-to-end 동작을 확인한다.
프로젝트 평가 계획에 맞춰 **탐지 결과·수정 효과·변경 범위(오탐)** 를 집계하고, **규칙 기반 수정**을 추가해 AI 수정과 비교할 기준을 만든다.

## 2. 테스트 저장소(워크플로우 묶음)

| 구분 | 파일 | 포함 취약점 |
| --- | --- | --- |
| 취약 | unpinned-actions.yml | Unpinned Actions ×2 |
| 취약 | excessive-permissions.yml | write-all |
| 취약 | script-injection.yml | Script Injection |
| 취약 | **multi-issue.yml**(신규) | write-all + Unpinned |
| 정상 | script-injection.yml (env 바인딩) | 없음 |
| 정상 | least-privilege.yml | 없음 |

## 3. 구현한 것

| 파일 | 내용 |
| --- | --- |
| `app/fixer/mechanical.py` | 규칙 기반 수정(`mechanical_fix`)과 `MechanicalLLM`(결정적 베이스라인) |
| `scripts/evaluate.py` | 묶음에 파이프라인을 돌려 탐지·오탐·해소율 집계 리포트 |
| `tests/test_integration.py` | 묶음 전체에 대한 end-to-end 통합 테스트 5건 |
| `tests/workflows/vulnerable/multi-issue.yml` | 한 파일에 2종 취약점이 있는 예제 |

데모(`scripts/demo_pipeline.py`)도 `MechanicalLLM`을 공유하도록 정리했다.

## 4. 설계 결정

- **규칙 기반 수정 베이스라인**: 평가 계획의 "규칙 기반 수정 vs AI 수정 비교"를 위해, 네트워크·LLM 없이 기계적으로 고칠 수 있는 패턴(unpinned·write-all)만 수정하는 결정적 베이스라인을 두었다.
- **결정적 평가**: 통합 테스트·평가는 `MechanicalLLM`으로 돌려 **재현 가능**하게 했다(실제 LLM은 비용·비결정성 때문에 7주차에서 별도 검증).
- **평가 항목 대응**: 탐지(규칙별 건수)·오탐(정상 예제)·수정 효과(해소율)를 분리해 집계한다.

## 5. 구현 중 고려한 점

1. **SHA placeholder** — 규칙 기반 unpinned 수정은 평가용 placeholder SHA를 쓴다. "패턴 해소"는 측정되지만, 실제 운영에선 GitHub API로 올바른 커밋 SHA를 조회해야 한다(기능 유지는 별도 확인 필요).
2. **script-injection의 한계** — 규칙 기반으론 안전하게 고치기 어려워 **미해소(검토 대상)** 로 남는다. 이는 AI 수정의 필요성을 보여주는 비교 지점이다.

## 6. 검증 결과

```text
python -m pytest        # 42 passed (분석 10 + 서버 7 + fixer 7 + validator 6 + pipeline 7 + 통합 5)

python scripts/evaluate.py
# 검사 파일: 취약 4개 · 정상 2개
# [탐지] 총 6건 (excessive 2 · script-injection 1 · unpinned 3)
# [오탐] 정상 예제 2개 중 0건 ✅
# [수정 효과] 규칙 기반 해소 3/4 (75%)
#   - script-injection.yml 만 미해소(검토) -> AI 수정 대상
```

## 7. 한계와 다음 단계

알려진 한계:
- 규칙 기반 수정은 **패턴 해소**만 측정하며, SHA가 실제 커밋인지(기능 유지)는 확인하지 않는다.
- 평가 묶음이 작다(취약 4·정상 2). 예제를 늘리면 통계적 의미가 커진다.
- 실제 LLM 수정의 해소율은 비결정적이라 이번 집계엔 포함하지 않았다(규칙 기반 기준).

다음 단계:
1. 실제 LLM 수정과 규칙 기반 수정의 **해소율 비교**(동일 묶음에 양쪽 적용).
2. unpinned의 태그→커밋 SHA 실제 조회(기능 유지 확인).
3. 통과한 수정안을 PR 코멘트/브랜치로 게시.

## 8. 관련 문서 및 커밋

- [프로젝트 소개](../README.md)
- [1주차](week1-study.md) · [2주차](week2-design.md) · [3주차](week3-detection.md) · [4주차](week4-backend.md) · [5주차](week5-fixer.md) · [6주차](week6-validator.md) · [7주차](week7-pipeline.md)
- 커밋: 이 문서 커밋 시 해시 기록.
