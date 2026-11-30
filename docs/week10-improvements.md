# 10주차: 탐지·수정 조건 보완 및 완성·확장

- 기간: 11/30~12/20 (README 개발 계획: "탐지·수정 조건 보완 및 전체 검증, 여유 시 확장") · 문서 작성일: 2026-11-30
- 주제: 8~9주차 평가·비교에서 드러난 **약점을 보완**하고, 도구를 **"실제 PR에 올라가는" 완성형**으로 만들고, 확장 대상(**Pwn Request**)을 추가한다.

## 1. 이번 주 목표

통합 평가(8주차)·zizmor 비교(9주차)에서 드러난 "실패·미완"을 발전시키고, 남은 완성·확장 작업을 수행한다.

| 구분 | 작업 |
| --- | --- |
| 보완 | Unpinned **실제 SHA 조회**, Artipacked **탐지+자동수정**, 단순 **Script Injection 기계 수정** |
| 완성 | **PR 코멘트 실제 게시**(GitHub API 쓰기) |
| 확장 | **Pwn Request 탐지** |
| 검증 | 평가 묶음 확대·규칙별 해소/잔존 재점검 |

## 2. 구현한 것

| 파일 | 내용 |
| --- | --- |
| `rules/artipacked.yml`, `app/analyzer/detectors.py` | **Artipacked 탐지**(checkout persist-credentials 미설정) |
| `rules/pwn-request.yml`, `app/analyzer/detectors.py` | **Pwn Request 탐지**(pull_request_target + PR head checkout) |
| `app/github/client.py` | `resolve_ref_to_sha`(태그→SHA), `post_pr_comment`(PR 게시) |
| `app/fixer/pin.py` | `pin_actions`/`github_resolver`: 실제 SHA 고정(주입식) |
| `app/fixer/mechanical.py` | 단순 script-injection(env 바인딩), Artipacked(persist-credentials: false) 자동 수정 |
| `app/webhook/router.py` | pull_request 결과를 PR 코멘트로 게시 |
| `app/validator/__init__.py` | '새 취약점' 판정을 규칙 단위로 보완 |
| `scripts/evaluate.py` | 규칙별 해소/잔존 정직 집계 |

## 3. 설계 결정

- **실제 SHA 조회**: resolver 주입식 → 오프라인 테스트 + 실제 연결(`github_resolver(token)`) 모두 가능. placeholder가 아닌 **실제 동작하는 고정**.
- **Artipacked 탐지+자동수정**: checkout 다음에 `with: persist-credentials: false` 삽입, 이미 있으면 건드리지 않음(중복 방지).
- **Script Injection 기계 수정**: `on:` 키가 사라지지 않도록 YAML 재직렬화 없이 **텍스트로만** 수정(단순 케이스 한정).
- **Pwn Request**: `on`에 pull_request_target + 스텝이 `github.event.pull_request.head`를 ref로 checkout할 때만 보고. 구조 분리가 필요해 **자동 수정 X → 검토 대상**. (`on`은 YAML 1.1에서 True로 파싱되므로 `True`/`"on"` 모두 확인.)
- **PR 게시**: pull_request 이벤트 + 토큰이 있을 때만 게시(쓰기 부작용). 테스트는 클라이언트 주입으로 검증(실제 게시 X).
- **검증 보완**: 근거 문자열은 수정으로 바뀌므로(같은 줄의 다른 규칙), '새 취약점'은 before에 없던 **규칙(rule_id)** 등장으로 판정.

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

- Artipacked는 **탐지+자동수정** 모두 되어 해소로 집계.
- Pwn Request는 탐지되나 기계 수정이 불가해 **정직하게 잔존(검토)** 으로 표기.

## 5. 추가 도구

- `python scripts/evaluate.py --compare` : 같은 묶음에 **규칙 기반 vs 실제 LLM** 수정을 돌려 완전 해소율을 비교(LLM은 `.env` 키 필요·과금).
- `python scripts/scan_pr.py <owner/repo> <PR번호>` : 실제 PR의 워크플로우를 분석해 결과를 **PR 코멘트로 게시**(`--dry-run` 은 게시 없이 출력).

### 규칙 기반 vs LLM 실측(참고)

| 수정기 | 완전 해소(우리 탐지기 기준) |
| --- | --- |
| 규칙 기반(결정적) | 4/5 |
| 실제 LLM(gpt-4o-mini) | 1/5 |

규칙 기반은 우리 탐지기에 맞춰 패턴을 확실히 없애고, LLM은 설명·일반화에 강하나
정확한 패턴 해소는 프롬프트·파싱 튜닝이 필요하다(해소율은 모델·프롬프트에 따라 달라짐).

## 6. 한계와 다음 단계

알려진 한계:
- LLM 수정의 해소율은 **모델·프롬프트에 민감**하다(위 실측은 1회·기본 프롬프트 기준).
- 실제 PR 게시·실제 SHA 조회는 토큰·네트워크 필요 → 테스트는 주입·모킹으로 검증.
- **Artifact Trust**는 워크플로우 간 흐름 분석이라 단일 파일로 판단 어려움 → 다음 확장 과제.

다음 단계:
1. 실제 토큰으로 PR 게시 end-to-end 확인.
2. 실제 LLM vs 규칙 기반 해소율 실측 비교.
3. 최종 발표 자료 정리(12/21~).

## 7. 관련 문서 및 커밋

- [프로젝트 소개](../README.md)
- [8주차 통합 테스트·평가](week8-integration.md) · [9주차 기존 도구 비교](week9-comparison.md)
- 커밋: `316a780`(보완) · `8b0fc34`(완성·확장) · 이 변경(평가 비교 모드·scan_pr CLI)
