# 9주차: 기존 도구 비교 및 오류 수정

- 기간: 11/23~11/29 (README 개발 계획 기준) · 문서 작성일: 2026-11-30
- 주제: 성숙한 오픈소스 도구 **zizmor**를 우리와 동일한 테스트 묶음에 실제로 돌려 탐지 결과를 비교하고, 그 과정에서 발견한 **미탐(오류)을 수정**한다.

## 1. 이번 주 목표

3주차에서 문헌 조사로 비교했던 기존 도구를 **실측 비교**한다. 보안 중심 정적 분석기
**zizmor**(`pip install zizmor`, v1.30.1)를 우리 취약·정상 예제에 직접 적용해 탐지 범위를
대조하고, 차이에서 드러나는 우리 도구의 **미탐을 수정**한다.

## 2. 비교 방법

```bash
pip install zizmor
# 우리 도구
python -m app.analyzer tests/workflows
# zizmor (네트워크 없이)
zizmor --offline tests/workflows/vulnerable/<파일>.yml
```

같은 묶음(취약 4 · 정상 2)에 두 도구를 적용하고 규칙별 탐지 건수를 대조했다.

## 3. 비교 결과

| 취약 패턴 | 우리 도구 | zizmor (기본) | zizmor (pedantic) |
| --- | --- | --- | --- |
| Script Injection | ✅ high | ✅ `template-injection` | ✅ |
| Unpinned Actions | ✅ medium | ✅ `unpinned-uses` | ✅ |
| Excessive Permissions (write-all) | ✅ medium | (기본 숨김, 저신뢰) | ✅ `excessive-permissions` |
| Artipacked (credential 유출) | ❌ 미탐지 | ✅ `artipacked` | ✅ |

관찰:
- **우리 초기 3개 대상이 zizmor 감사 항목과 모두 대응**된다 → 탐지 대상 선정의 타당성이 성숙한 도구로 교차 검증됨.
- 우리는 `write-all`을 **기본 노출**하지만 zizmor는 기본 persona에서 숨긴다(정책 차이).
- **zizmor가 더 넓다**: `artipacked`(persist-credentials), github-script 싱크 등 추가 범위 보유.
- **zizmor는 탐지·기계적 auto-fix 중심**이며, "왜 고쳐야 하는지" 자연어 설명·수정 후 재검증은 우리 프로젝트의 차별점(이미 fixer·validator로 구현).

## 4. 오류 수정 (미탐 보완)

비교에서 드러난 차이: zizmor의 `template-injection`은 `run` 뿐 아니라
**`actions/github-script`의 `script` 입력**도 싱크로 본다. 우리 탐지는 `run`만 보고
있어 아래 패턴을 **놓치는 미탐**이 있었다.

```yaml
- uses: actions/github-script@<sha>
  with:
    script: |
      console.log("${{ github.event.issue.title }}")   # 미탐 → 이제 탐지
```

**수정**: `detect_script_injection`을 확장해 `actions/github-script` 스텝의 `script`
입력에서도 신뢰할 수 없는 컨텍스트를 탐지하도록 했다(신뢰 컨텍스트는 여전히 제외).

## 5. 검증 결과

```text
python -m pytest        # 44 passed (기존 42 + github-script 미탐 테스트 2)
# - test_script_injection_in_github_script : github-script 싱크 탐지
# - test_github_script_trusted_input_not_flagged : github.sha 등 신뢰 입력은 미탐지
```

## 6. 한계와 다음 단계

알려진 한계:
- `artipacked`(persist-credentials) 등 zizmor가 잡는 일부 패턴은 아직 우리 범위 밖이다.
- 비교는 작은 묶음 기준이며, 실제 저장소 다수에 대한 대규모 비교는 못 했다.

다음 단계:
1. `artipacked` 등 확장 대상 탐지 추가 검토.
2. 실제 LLM 수정 vs 규칙 기반 수정의 해소율 비교(8주차 평가 틀 활용).
3. 탐지·수정 조건 보완 및 전체 검증.

## 7. 관련 문서 및 커밋

- [프로젝트 소개](../README.md)
- [1주차](week1-study.md) · [2주차](week2-design.md) · [3주차](week3-detection.md) · [4주차](week4-backend.md) · [5주차](week5-fixer.md) · [6주차](week6-validator.md) · [7주차](week7-pipeline.md) · [8주차](week8-integration.md)
- 커밋: 이 문서 커밋 시 해시 기록.
