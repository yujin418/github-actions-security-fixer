# GitHub Actions 워크플로우 취약점 자동 수정 도구

GitHub Actions Workflow의 보안 취약 패턴을 탐지하고, **AI 수정안과 검증 결과를 GitHub Pull Request(PR)에 제공하는 도구**입니다.

> 개발 초기 단계의 프로젝트입니다. 아래 기능과 일정은 구현 목표입니다.
> 현재는 **규칙 기반 탐지(CLI)** 와 **FastAPI Webhook 서버**(이벤트 수신·서명 검증·워크플로우 수집 → 탐지)까지 동작하며,
> LLM 수정안 생성·검증·PR 연동은 아직 제공하지 않습니다.

## 프로젝트 소개

GitHub Actions는 테스트·빌드·배포를 자동화하지만, Workflow의 입력 처리나 권한 설정, 외부 Action 사용 방식에 따라 보안 문제가 발생할 수 있습니다.

이 프로젝트는 위험한 설정을 찾아 **무엇을 왜 수정해야 하는지 설명하고, 수정 후에도 기존 작업이 정상적으로 동작하는지 확인하는 것**을 목표로 합니다.

수정안 생성과 제안까지 자동화하며, 실제 반영 여부는 사용자가 검토합니다. 자동 병합은 범위에 포함하지 않습니다.

## 주요 기능

| 기능 | 설명 |
| --- | --- |
| **취약 패턴 탐지** | Workflow를 규칙 기반으로 분석하여 문제 위치와 탐지 근거 제공 |
| **AI 수정 제안** | 분석 결과를 바탕으로 수정안과 변경 이유 생성 |
| **수정안 검증** | 형식 검사, 취약점 재분석 및 테스트 환경에서 동작 확인 |
| **GitHub 연동** | PR에 수정 전후 차이와 검증 결과 제공 |

기존 도구에도 탐지와 일부 자동 수정 기능이 있으므로, AI 도입 자체보다 **수정 결과의 적절성과 검증 근거를 제공하는 과정**에 중점을 둡니다. 실제 개선 효과는 기존 도구 및 규칙 기반 수정과 비교하여 확인할 계획입니다.

## 분석 대상 및 범위

개인 테스트용 저장소의 `.github/workflows/` 내 YAML 파일을 대상으로 합니다.

현재 탐지하는 패턴과 대표 취약 예제([`tests/workflows/vulnerable/`](tests/workflows/vulnerable/))는 다음과 같습니다.

| 탐지 대상 | 분석 내용 | 취약 예제 | 자동 수정 |
| --- | --- | --- | --- |
| **Script Injection** | 신뢰할 수 없는 입력이 `run`·`github-script`에 직접 삽입 | `script-injection.yml` | 단순 케이스 env 바인딩 |
| **Excessive GITHUB_TOKEN Permissions** | 필요 이상으로 넓은 토큰 권한(`write-all`) | `excessive-permissions.yml` | contents: read |
| **Unpinned Actions** | 커밋 SHA로 고정되지 않은 외부 Action | `unpinned-actions.yml` | 실제 SHA 조회 후 고정 |
| **Artipacked** | checkout의 자격증명 영속(persist-credentials 미설정) | (위 예제들에 포함) | persist-credentials: false |
| **Pwn Request** | `pull_request_target` + 외부 PR head checkout | `pwn-request.yml` | 검토 대상(구조 분리 필요) |
| (복합) | 한 파일에 여러 취약점 | `multi-issue.yml` | — |

정상(오탐 확인용) 예제는 [`tests/workflows/safe/`](tests/workflows/safe/)에 있습니다.

탐지 조건과 자동 수정 가능 조건은 구분하며, 기계적으로 안전하게 고칠 수 없는 경우(예: Pwn Request)는 **검토 대상**으로 남깁니다.

**확장 대상:** Artifact Trust (워크플로우 간 데이터 흐름 분석)

## 시스템 구성

```text
GitHub PR 이벤트
       ↓
Webhook 수신 및 요청 검증
       ↓
Workflow 파일 수집
       ↓
규칙 기반 취약점 분석
       ↓
AI 수정안 및 변경 이유 생성
       ↓
수정안 검사 및 재분석
       ↓
PR에 수정 제안과 검증 결과 제공
```

| 기술 | 역할 |
| --- | --- |
| **Python · FastAPI** | 백엔드 API, 이벤트 수신 및 처리 흐름 제어 |
| **Semgrep** | 규칙 기반 Workflow 정적 분석 |
| **LLM API** | 수정안과 변경 이유 생성 |
| **GitHub REST API · Webhooks** | 이벤트 전달, 파일 조회 및 PR 결과 제공 |

LLM 제공자와 모델, 의존성 버전 및 데이터 저장 방식은 구현 과정에서 결정합니다.

## 검증 및 평가 계획

취약 예제와 정상 예제를 함께 구성하고, 탐지와 수정 결과를 나누어 평가합니다.

| 항목 | 확인 기준 |
| --- | --- |
| **탐지 결과** | 취약 패턴 탐지 여부, 정상 설정에 대한 오탐 및 미탐 |
| **수정 효과** | 파일 형식과 설정의 유효성, 대상 취약 패턴의 해소 여부 |
| **기능 유지** | 테스트 저장소에서 수정 전후 작업의 정상 동작 여부 |
| **변경 범위** | 문제와 관계없는 불필요한 변경 여부 |

기존 도구와 지원 범위가 겹치는 항목에는 동일한 예제를 적용합니다. 수정 방식이 명확한 경우에는 규칙 기반 수정과 AI 수정도 비교합니다.

검증 결과는 **통과·실패·미수행**으로 구분합니다. 일부 검사 통과만으로 전체 안전성을 보장하지 않으며, 확인하지 못한 사항을 함께 표시합니다.

실행 테스트는 비밀정보가 없는 개인 테스트 환경에서 진행하고, 자동화 범위는 구현 과정에서 구체화합니다.

## 프로젝트 구조

```text
app/
├── main.py          # 애플리케이션 진입점
├── webhook/         # 이벤트 수신 및 요청 검증
├── analyzer/        # Workflow 분석 및 탐지 결과 정리
├── fixer/           # 수정안과 변경 이유 생성
├── validator/       # 수정안 검증 및 재분석
├── github/          # GitHub API 연동
└── database/        # 결과 저장 — 도입 여부 미정
rules/               # 보안 탐지 규칙
tests/               # 테스트 코드 및 Workflow 예제
docs/                # 학습·설계 문서
.github/workflows/   # 프로젝트 자체의 Workflow
requirements.txt
README.md
```

기능별 모듈을 분리하고, 세부 구현 파일은 개발 과정에서 추가합니다.

## 개발 계획

**개발 기간: 9월 14일~12월 27일**

| 기간 | 주요 내용 |
| --- | --- |
| 9/14~9/27 | 기초 학습, 취약점 조사 및 프로젝트 구조 설계 |
| 9/28~10/4 | 초기 3개 유형의 탐지 규칙 및 탐지 결과 형식 구현 |
| 10/5~10/25 | FastAPI 기본 서버, Webhook 수신·검증 및 Workflow 파일 수집 |
| 10/26~11/1 | AI 수정안 및 변경 이유 생성 |
| 11/2~11/8 | 수정안 기본 검증 및 PR 결과 제공 |
| 11/9~11/15 | 전체 기능 연동 |
| 11/16~11/22 | 테스트 저장소를 활용한 통합 테스트 |
| 11/23~11/29 | 기존 도구 비교, 주요 오류 수정 및 확장 가능성 검토 |
| 11/30~12/20 | 탐지·수정 조건 보완 및 전체 검증, 여유 시 확장 기능 구현 |
| 12/21~12/27 | 최종 발표 및 결과 정리 |

초기 3개 유형을 기본 목표로 유지하되, 일정과 테스트 결과에 따라 자동 수정 조건을 조정합니다. 유형 확장보다 핵심 기능의 안정성과 검증을 우선합니다.

## 실행 안내

규칙 기반 탐지(CLI)와 FastAPI Webhook 서버를 실행할 수 있습니다.

```bash
pip install -r requirements.txt

# 1) 워크플로우 디렉터리 스캔 (CLI)
python -m app.analyzer tests/workflows

# 2) Webhook 서버 실행
cp .env.example .env            # GITHUB_WEBHOOK_SECRET, GITHUB_TOKEN 입력
uvicorn app.main:app --reload   # 상태 확인: GET http://127.0.0.1:8000/health

# 3) 탐지 → AI 수정안 데모 (발표용)
python scripts/demo_fixer.py

# 3-1) 탐지 → 수정안 → 적용 → 검증 → PR 코멘트 전 과정 데모
python scripts/demo_pipeline.py

# 3-2) 워크플로우 묶음 통합 평가 (탐지·오탐·해소율)
python scripts/evaluate.py
python scripts/evaluate.py --compare   # 규칙 기반 vs 실제 LLM (키 필요·과금)

# 3-3) 실제 PR 스캔 후 결과를 PR 코멘트로 게시
python scripts/scan_pr.py <owner/repo> <PR번호> [--dry-run]

# 테스트 실행
python -m pytest
```

`POST /webhook` 은 GitHub 이벤트(push·pull_request)를 받아 서명(HMAC-SHA256)을 검증한 뒤,
해당 저장소의 `.github/workflows/*.yml` 을 수집해 탐지 결과를 JSON 으로 반환합니다.
비밀값은 `.env`(커밋되지 않음)에 두며, 예시는 `.env.example` 을 참고합니다.

## 관련 문서

- [GitHub Actions 기초 학습](docs/week1-study.md)
- [분석 범위 및 프로젝트 구조 설계](docs/week2-design.md)
- [초기 탐지 규칙 구현](docs/week3-detection.md)
- [FastAPI 서버·Webhook 구현 및 FastAPI/REST 조사](docs/week4-backend.md)
- [AI 수정안 및 변경 이유 생성](docs/week5-fixer.md)
- [수정안 검증 및 결과 제공](docs/week6-validator.md)
- [전체 기능 연동 (파이프라인)](docs/week7-pipeline.md)
- [테스트 저장소 통합 테스트 및 평가](docs/week8-integration.md)
- [기존 도구(zizmor) 비교 및 오류 수정](docs/week9-comparison.md)
- [탐지·수정 조건 보완 및 완성·확장 (artipacked·실제 SHA·PR 게시·Pwn Request)](docs/week10-improvements.md)
