# 11주차: 완성·확장 (PR 게시·Artipacked 수정·Pwn Request)

- 기간: 11/30~12/20 블록 내 (README "탐지·수정 조건 보완 및 전체 검증, 여유 시 확장") · 문서 작성일: 2026-11-30
- 주제: 도구를 "데모"에서 "실제 PR에 올라가는" 수준으로 완성하고, 확장 대상(Pwn Request)을 추가한다.

## 1. 이번 주 목표

10주차 보완에 이어, 남은 완성·확장 작업을 수행한다.

| 작업 | 분류 |
| --- | --- |
| PR 코멘트 **실제 게시**(GitHub API 쓰기) | 완성 |
| Artipacked **자동 수정**(persist-credentials: false 추가) | 보완 |
| **Pwn Request 탐지** 추가 | 확장 |
| 전체 검증(평가 묶음 확대·재점검) | 검증 |

## 2. 구현한 것

| 파일 | 내용 |
| --- | --- |
| `app/github/client.py` | `post_pr_comment`: PR에 결과 코멘트 게시(토큰 필요) |
| `app/webhook/router.py` | pull_request 이벤트면 결과 report를 PR 코멘트로 게시 |
| `app/fixer/mechanical.py` | `_fix_artipacked`: checkout에 persist-credentials: false 추가 |
| `rules/pwn-request.yml`, `app/analyzer/detectors.py` | **Pwn Request 탐지**(pull_request_target + PR head checkout) |
| `tests/workflows/vulnerable/pwn-request.yml` | Pwn Request 취약 예제 |

## 3. 설계 결정

- **PR 게시는 pull_request 이벤트 + 토큰이 있을 때만**: 쓰기 부작용이므로 토큰 없으면 게시하지 않고, 테스트는 클라이언트 주입으로 검증(실제 게시 X).
- **Artipacked 자동 수정**: checkout 다음에 `with: persist-credentials: false`를 삽입하되, 이미 with/persist-credentials가 있으면 건드리지 않는다(중복 방지).
- **Pwn Request는 복합 조건**: `on`에 pull_request_target이 있고 + 스텝이 `github.event.pull_request.head`를 ref로 checkout할 때만 보고. 구조 분리가 필요해 **자동 수정은 하지 않고 검토 대상**으로 둔다.
- **`on` 파싱 주의**: YAML 1.1에서 `on`이 boolean True로 파싱되므로 트리거를 읽을 때 `True`/`"on"` 둘 다 확인.

## 4. 검증 결과

```text
python -m pytest        # 59 passed

python scripts/evaluate.py
# [탐지] 총 10건 (artipacked 3·excessive 2·pwn-request 1·script-injection 1·unpinned 3)
# [오탐] 정상 예제 0건 ✅
# [수정 효과] 규칙별 해소: artipacked 3·excessive 2·unpinned 2·script-injection 1
#            규칙별 잔존: pwn-request 1 (구조 분리 필요 → 검토 대상)
#            완전 해소 파일: 4/5
```

- Artipacked가 **이제 자동 수정**되어 해소로 집계된다(10주차엔 잔존).
- Pwn Request는 탐지되나 기계적 수정이 불가해 **정직하게 잔존(검토)** 으로 표기.

## 5. 한계와 다음 단계

- 실제 PR 게시·실제 SHA 조회는 **토큰·네트워크 필요**로 테스트는 주입·모킹으로 검증(실호출은 별도).
- **실제 LLM 수정 vs 규칙 기반**의 해소율 비교는 키·비용이 필요 → `build_llm()`로 교체해 동일 묶음에 돌리면 됨(방법만 정리, 실측은 별도).
- **Artifact Trust**(워크플로우 간 데이터 흐름)는 단일 파일로 판단이 어려워 다음 확장 과제로 남김.

다음 단계:
1. 실제 토큰으로 PR 게시 end-to-end 확인.
2. 실제 LLM vs 규칙 기반 해소율 실측 비교.
3. 최종 발표 자료 정리(12/21~).

## 6. 관련 문서 및 커밋

- [프로젝트 소개](../README.md)
- [9주차 비교](week9-comparison.md) · [10주차 보완](week10-improvements.md)
- 커밋: 이 문서 커밋 시 해시 기록.
