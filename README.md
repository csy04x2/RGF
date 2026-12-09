# RGF — Reporting Gap Finder

![Python](https://img.shields.io/badge/Python-technology-23659b?style=flat-square) ![FastAPI](https://img.shields.io/badge/FastAPI-technology-23659b?style=flat-square) ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-technology-23659b?style=flat-square) ![MySQL](https://img.shields.io/badge/MySQL-technology-23659b?style=flat-square) ![OpenAI](https://img.shields.io/badge/OpenAI-technology-23659b?style=flat-square) ![Google Cloud Run](https://img.shields.io/badge/Google%20Cloud%20Run-technology-23659b?style=flat-square)

> 정책자료에서 정보 공백을 찾아 후속 취재 질문으로 연결하는 AI 취재 지원 도구

| 분석 흐름 | 핵심 테이블 | 운영 환경 |
|:---:|:---:|:---:|
| **3단계 AI 분석** | **5개** | **Cloud Run** |

---

**정책자료의 빈틈에서 취재의 출발점을 찾다.**

RGF는 정부 보도자료와 정책자료를 AI로 분석해, 단순 요약을 넘어 기자가 추가 취재해야 할 정보 공백과 기사 아이디어를 발굴하는 데이터 저널리즘 도구입니다. 기사 아이디어가 원문의 어느 대목에서 출발했는지 추적하고, AI가 생성한 분석을 기자가 직접 검토·승인·보류할 수 있게 하는 것이 핵심입니다.

**[웹앱 열기 — RGF](https://rgf-cpebk22yva-ue.a.run.app/)**

현재 운영 배포는 Google Cloud Run을 사용합니다. `main` push 시 Cloud Build가 테스트·Docker 빌드를 거쳐 기존 서비스의 이미지만 갱신합니다. 배포 설정과 리소스별 콘솔 링크는 [Google Cloud 배포 안내](docs/google-cloud-deployment.md)를 참고하세요. 아래 과거 구현 기록은 해당 시점의 기록으로 유지합니다.

![RGF 분석 개요 — 정책 변화와 정보 공백](docs/images/rgf-overview.png)

## 목차

1. [현재 구현 상태 및 배포 (2026-12-04 기준)](#현재-구현-상태-및-배포-2026-12-04-기준)
2. [1. 프로젝트 소개](#1-프로젝트-소개)
3. [2. 핵심 기능 정의서](#2-핵심-기능-정의서)
4. [3. 화면구성도](#3-화면구성도)
5. [4. 시스템 아키텍처 및 AI 분석 흐름](#4-시스템-아키텍처-및-ai-분석-흐름)
6. [5. DB 설계](#5-db-설계)
7. [6. 데이터 입력 및 처리 방법](#6-데이터-입력-및-처리-방법)
8. [7. AI 분석 및 검증 설계](#7-ai-분석-및-검증-설계)
9. [📐 UI 가이드](#-ui-가이드)
10. [🔑 데이터 식별자 규칙](#-데이터-식별자-규칙)
11. [📂 프로그램 및 폴더 구조](#-프로그램-및-폴더-구조)
12. [8. 개발 환경](#8-개발-환경)
13. [9. 실행 방법](#9-실행-방법)
14. [10. 테스트 및 품질 검증](#10-테스트-및-품질-검증)

---

## 현재 구현 상태 및 배포 (2026-12-04 기준)

**PDF 업로드 → AI 정책 분석 → DB 저장 → 분석 개요·취재 아이디어 검토** 흐름이 구현되어 있습니다. Google Cloud Run으로 이전했으며, 2026-12-04 실제 PDF 분석·저장·검토 화면을 확인했습니다. 세부 배포 검증 범위는 [배포 기록](docs/google-cloud-deployment.md)을 참고하세요.

| 영역 | 확인된 구현 | 남은 과제·주의점 |
|---|---|---|
| 입력·분석 | PDF 업로드, 3단계 AI 분석, 분석 실행 상태 조회, CLI JSON·HTML 출력 | 텍스트 직접 입력 UI·스캔 PDF OCR 미구현 |
| 저장·배포 | 로컬 MySQL, 운영 Cloud SQL PostgreSQL, Cloud Run·Cloud Tasks | 로컬 MySQL 통합 테스트는 배포 검증에서 제외 |
| 웹 화면 | 새 자료 분석, 분석 개요, 취재 아이디어 조회·검토, 분석·아이디어 이름 변경 및 삭제, 사이드바 탐색 | 정확도와 추천 우선순위의 전역적 가시성은 개선 대상 |
| 근거 연결 | 일부 PDF 인용 구간의 정확 일치 탐색 및 `CONTEXT` 연결, 누락 시 안내 | 문자 일치가 의미적 타당성의 검증을 뜻하지 않음 |
| 기자 검토 | 검토대기·승인·보류, 검토자와 메모 저장 | 연결 근거가 없더라도 승인 차단하지 않음 |

**실사용 기록:** 2025년 10월 15일 「주택시장 안정화 대책」을 로컬 웹에서 분석해 AI 분석 결과 및 DB 저장을 확인한 사례가 있습니다. 이는 모든 출처 인용의 정확성이나 운영 기능 전체를 검증했다는 뜻은 아닙니다. 과거 자동 테스트 통과 기록은 당시의 결과로 보며 최신 커밋의 테스트 통과를 주장하지 않습니다.

**후속 백로그:** 정확도·추천순위 가시성, 읽기 편의성, 정책 발표 전후(특히 발표 이전) 관련기사 탐색과 기존 보도 쟁점 비교. [GitHub Issue #1](https://github.com/csy04x2/RGF/issues/1)에서 관리하며 미구현 아이디어는 현재 기능으로 소개하지 않습니다.

## 1. 프로젝트 소개

### 기획 배경과 해결하려는 문제

정부 보도자료와 정책자료는 발표 주체의 관점에서 작성되므로 핵심 수치와 정책 변화는 담고 있어도 비교 기준, 분모, 정의, 시행 조건, 영향을 받는 집단의 관점 등이 빠질 수 있습니다. 기자가 이를 매번 수작업으로 읽고 검증 지점을 찾는 데에는 많은 시간이 듭니다.

RGF는 자료의 내용을 먼저 구조화한 뒤, 자료 안에서 확인되는 사실과 아직 확인되지 않은 부분을 구분합니다. 이후 추가 취재 가치가 있는 정보 공백을 기사 아이디어, 취재 질문, 필요한 증거와 연결해 기자의 판단을 돕습니다. AI의 결과는 완성된 기사나 확정된 사실이 아니라 취재를 시작하기 위한 보조 자료입니다.

### 주요 사용자 및 활용 사례

- 정부 정책과 공공자료를 취재하는 기자
- 많은 보도자료를 빠르게 검토해야 하는 편집자·인턴 기자
- 정책 발표의 전후 변화, 수치 근거, 시행 조건을 확인하려는 데이터 저널리스트
- AI가 제안한 기사 아이디어를 원문 근거와 대조하고 승인 또는 보류하려는 사용자

### v0.1 개발 범위

| 구분 | v0.1 범위 | 현재 상태 |
|---|---|---|
| 입력 | 텍스트 추출 가능한 PDF | CLI와 웹 PDF 업로드·등록 구현 |
| 입력 | 정책자료 텍스트 직접 입력 | DB 저장 지원, 사용자 입력 경로 미구현 |
| 분석 | 구조화·정보 공백·취재 아이디어 발굴 | CLI 3단계 분석 구현 |
| 검증 | JSON 구조·ID·참조·렌더링 보존·관계 의미 검토 | 구조 검사 및 별도 관계 검토 함수 구현; 관계 검토는 CLI 미연결 |
| 근거 | 원문 위치 추적·근거 및 아이디어 연결 | 단일 페이지 정확 일치 구간 자동 CONTEXT 연결 구현·실사용 확인; 의미 검증 미완료 |
| 검토 | 기자 승인·보류 및 메모 | `/review` 웹 화면 및 MySQL 저장 실제 확인 |
| 웹 앱 | FastAPI 기반 화면과 API | 업로드·분석·전체 분석 상세 조회·기자 검토 구현; 진행률·배포 미완료 |
| DB | MySQL 저장 | CLI 선택적 저장과 웹 분석 저장 경로 연결·Mock 검증 |

CSV 업로드, 공공데이터 Open API 연결, URL 자동 수집, 기사 초안 자동 작성, 로그인, 배포 자동화는 v0.1 필수 범위에 포함하지 않습니다.

### 실제 웹앱 화면

**정책자료 등록** — 제목·발표 기관과 PDF를 입력합니다.

![RGF 새 정책자료 등록](docs/images/rgf-upload.png)

**분석 개요** — 취재 아이디어 수, 원문 정보 공백, 주요 정책 변화와 핵심 요약을 확인합니다. 표시된 건수는 정확도 점수가 아닙니다.

![RGF 분석 개요](docs/images/rgf-overview.png)

**취재 아이디어** — 우선순위와 핵심 취재 포인트, 취재 가치, 질문, 필요한 증거를 확인합니다. 기자 검토 및 원문 근거 확인 영역은 아래로 스크롤하면 볼 수 있습니다.

![RGF 취재 아이디어 상세](docs/images/rgf-reporting-leads.png)

---

## 2. 핵심 기능 정의서

| ID | 기능명 | 설명 | 입력 → 출력 | 상태 |
|---|---|---|---|---|
| F01 | 정책자료 PDF 입력 | PDF를 받아 페이지별 텍스트를 추출합니다. 스캔 PDF OCR은 v0.1에서 지원하지 않습니다. | PDF → 페이지 표식이 포함된 원문 텍스트 | CLI·웹 업로드 구현 |
| F02 | 정책자료 텍스트 입력 | 보도자료 또는 정책자료 본문을 직접 입력합니다. | 텍스트 → 원문 자료 | 작성 예정 |
| F03 | 자료 메타데이터 관리 | 제목·기관·자료 유형 등 일부 저장; 발표일·원문 URL 보정은 미구현 | 추출값·사용자 입력 → 자료 메타데이터 | 일부 구현 |
| F04 | 자료 구조화 | 핵심 주장, 수치, 정책 변화, 시행 시점과 자료 내부 근거를 추출합니다. | 원문 → 구조화된 출처 분석 | 구현됨 |
| F05 | 정보 공백 탐지 | 기준점, 분모, 정의, 기간, 근거, 관점의 누락을 찾습니다. | 구조화 자료 → 정보 공백 목록 | 구현됨 |
| F06 | 기사 아이디어·취재 질문 생성 | 정책 조치와 정보 공백을 취재 가능한 질문과 필요한 증거로 바꿉니다. | 구조화 자료 → 취재 분석 JSON | 구현됨 |
| F07 | 원문 근거 연결·검증 | 출처 위치·참조 무결성 검사, 근거 저장·중복 방지, 정확 일치 구간 자동 CONTEXT 연결 | 취재 분석·원문 → 근거 기록·관계 | 웹 자동 연결 구현 및 부동산 분석 일부 실사용 확인; 의미 검증·전수 연결 미완료 |
| F08 | 분석 결과 조회 | CLI 정적 HTML, 웹 `/analysis/{run_id}` 전체 분석 조회, `/review` 아이디어·근거 조회 | 분석 결과 → HTML·검토 화면 | 구현; 디자인·탐색 경험은 프론트엔드에서 개선 예정 |
| F09 | 기자 검토 | 검토대기·승인·보류, 메모 및 기자·시각 저장 | 상태·메모 → JSON 또는 MySQL 갱신 | `/review` 웹 화면·DB 저장 확인 |
| F10 | 결과 내보내기 | 분석 결과를 JSON과 HTML로 저장합니다. | 분석 결과 → JSON·HTML | CLI 구현됨 |

기사 아이디어에는 우선순위, 취재 질문, 취재 가치, 필요한 증거·데이터, 취재 대상, 연결된 정책 조치·변화, 원문 근거와 한계를 포함합니다.

---

## 3. 화면구성도

### S01. 분석 개요·자료 탐색

| 구성 요소 | 설명 |
|---|---|
| 새 자료 분석 | 자료 등록 화면으로 이동 |
| 최근 자료 목록 | 제목, 기관, 자료 유형, 등록일, 분석 상태 표시 |
| 기사 아이디어 현황 | 검토대기·승인·보류 건수 표시 |
| 검색·필터 | 기관, 등록일, 분석 상태로 자료 검색 |

### S02. 자료 등록

| 구성 요소 | 설명 |
|---|---|
| 입력 방식 | PDF 업로드 또는 텍스트 직접 입력 선택 |
| PDF 업로드 | 텍스트 추출 가능한 정책자료 PDF 선택 |
| 텍스트 입력 | 보도자료·정책자료 본문 붙여넣기 |
| 메타데이터 | 제목, 기관, 발표일, 원문 URL 입력·보정 |
| 분석 시작 | 자료 저장 후 AI 분석 실행 |

### S03. AI 분석 진행

| 구성 요소 | 설명 |
|---|---|
| 단계 표시 | 입력 처리 → 자료 구조화 → 기사거리 생성 → 근거 검증 → 저장 |
| 상태 표시 | 대기, 진행 중, 완료, 실패 |
| 오류 안내 | PDF 추출 실패, OpenAI API 오류, 구조 검증 실패 등을 한국어로 표시 |
| 결과 보기 | 완료된 분석의 상세 화면으로 이동 |

### S04. 분석 결과 상세

| 구성 요소 | 설명 |
|---|---|
| 자료 개요 | 제목, 기관, 발표일, 입력 형식 |
| 핵심 주장·수치 | 자료가 말하는 내용, 자료 내부 근거와 근거 상태 |
| 정책 변화 | 이전, 이후, 변화 내용과 시행 시점 |
| 정보 공백 | 기준점·분모·정의·기간·근거·관점의 누락 |
| 기사 아이디어 | 취재 질문, 중요성, 취재 대상, 추가 확보 자료 |
| 원문 근거 | 연결된 페이지·문단과 인용 구간 |
| 검토 상태 | 검토대기·승인·보류 변경 |
| 내보내기 | JSON·HTML 결과 저장 |

### S05. 기사 아이디어 검토

| 구성 요소 | 설명 |
|---|---|
| 아이디어 목록 | 상태, 우선순위, 기관, 등록일 기준 정렬 |
| 아이디어 상세 | 취재 질문, 취재 가치, 필요한 증거 표시 |
| 근거 확인 | 연결된 원문 구간과 출처 위치 표시 |
| 상태 변경 | 검토대기·승인·보류 선택 |
| 기자 메모 | 판단 이유와 후속 취재 메모 입력 |

### 화면 이동 흐름

```mermaid
flowchart TD
    S01["대시보드"] --> S02["자료 등록"]
    S02 --> S03["AI 분석 진행"]
    S03 --> S04["분석 결과 상세"]
    S04 --> S05["기사 아이디어 검토"]
    S05 --> S04
    S04 --> S01
    S01 --> S05
```

현재 웹 경로에는 `/`(PDF 업로드), POST `/analyze`(분석 시작), `/analysis-status/{run_id}`(분석 상태), `/workspace/{run_id}`(분석 개요), `/analysis/{run_id}`(전체 분석), GET·POST `/review`(아이디어·근거 조회·기자 검토)가 있습니다. 저장된 분석의 탐색과 이름 변경·삭제 기능도 구현되어 있습니다. 텍스트 직접 입력 UI는 미구현입니다.

---

## 4. 시스템 아키텍처 및 AI 분석 흐름

### 구성 요소의 역할

| 구성 요소 | 역할 | 현재 상태 |
|---|---|---|
| FastAPI 백엔드 | PDF 업로드, 분석 실행, 전체 분석 결과·아이디어·근거 조회, 검토 상태 저장 | 최소 웹 경로 구현; 텍스트 입력·자료 목록 등 미구현 |
| PDF 처리 모듈 | PDF 페이지별 텍스트 추출 및 페이지 표식 부여 | 구현됨 |
| OpenAI API | 구조화된 출처 분석, 취재 분석, 최종 근거 검증 수행 | 구현됨 |
| Pydantic·JSON Schema | AI 출력 형식과 필수 필드 검증 | 구현됨 |
| 무결성 검사 | 중복 ID, 잘못된 참조, 검증 전후 객체 보존 여부 검사 | 구현됨 |
| Jinja2 렌더러 | 검증된 분석 결과를 HTML로 표현하고 객체 누락 검사 | 구현됨 |
| MySQL | 원문, 분석 실행, 기사 아이디어, 근거, 검토 상태 저장 | 저장 함수 및 CLI·웹 경로 구현, 부동산 정책자료 웹 실사용 확인 |

### 전체 처리 흐름

```mermaid
flowchart TD
    A["PDF·텍스트 입력"] --> B["텍스트 추출·전처리"]
    B --> C["출처 구조화"]
    C --> D["정보 공백·기사 아이디어 생성"]
    D --> E["최종 근거 검증"]
    E --> F["서버 무결성 검사"]
    F --> G["MySQL 결과 저장"]
    G --> H["기자 검토·승인·보류"]
```

CLI는 PDF 입력에 대해 **텍스트 추출 → 출처 구조화 → 취재 분석 → 최종 AI 검증 → 서버 무결성 검사 → JSON·HTML 출력**을 수행합니다. `--source-id`를 지정하면 기존 등록 원문에 분석 실행·취재 아이디어도 저장합니다. 웹에서는 PDF 업로드·등록·AI 분석·DB 저장, 정확 일치 인용 구간의 CONTEXT 연결, `/review` 이동과 `/analysis/{run_id}` 전체 결과 조회를 지원합니다. 단, 자동 문자열 대조가 의미적 근거 검증을 뜻하지 않으며 텍스트 직접 입력은 미구현입니다.

---

### 운영 배포 아키텍처

```mermaid
flowchart LR
  GH["GitHub main"] --> CB["Cloud Build: 테스트·이미지 빌드"]
  CB --> AR["Artifact Registry"]
  AR --> CR["Cloud Run / FastAPI"]
  U["기자 브라우저"] --> CR
  CR --> CT["Cloud Tasks"]
  CT -->|"OIDC 인증 / 분석 요청"| CR
  CR --> PG["Cloud SQL PostgreSQL"]
  CR --> GCS["비공개 PDF 저장소"]
  CR --> AI["OpenAI API"]
  SM["Secret Manager"] --> CR
```

로컬은 MySQL과 FastAPI BackgroundTasks, 운영은 PostgreSQL과 Cloud Tasks를 사용합니다. 운영 큐는 한 번에 한 분석을 처리하며 요청 제한 시간은 30분입니다. 런타임 비밀 값은 Secret Manager에서 주입합니다. [상세 배포 기록](docs/google-cloud-deployment.md) 참조.

### 기술적 의사결정

| 구현 | 설계 효과 |
|---|---|
| PDF 페이지별 원문 추출 | 인용 위치를 다시 추적할 수 있음 |
| 구조화 → 취재 분석 → 최종 검증 | 출처와 후속 취재 질문을 구분하고 참조 무결성을 확인 |
| 실행·아이디어·근거 분리 저장 | 동일 자료의 재분석 결과와 기자 검토를 구분 |
| Cloud Tasks와 DB 잠금 | 요청 수명 내 분석을 실행하고 중복 배달의 동시 처리를 방지 |

## 5. DB 설계

### MySQL을 사용하는 목적

MySQL(로컬) 및 PostgreSQL(운영 Cloud SQL)은 원문 자료, 반복 가능한 AI 분석 실행, 기사 아이디어, 원문 근거, 기자의 검토 상태를 지속적으로 저장하기 위해 사용합니다. 같은 자료를 다시 분석하더라도 실행별 결과와 사용 모델·프롬프트 버전을 구분합니다.

v0.1은 다음 5개 핵심 테이블을 사용합니다. 로컬 MySQL 스키마는 `db/schema.sql`, PostgreSQL 스키마는 `db/schema_postgresql.sql`을 참고하세요. 별도 사용자·검토 이력 테이블은 만들지 않고 기사 아이디어에 현재 상태와 메모를 저장해 복잡성을 줄입니다.

### `source_documents` — 정책자료

| 컬럼 | 타입 | 키 | Null | 설명·제약조건 |
|---|---|---|---|---|
| `id` | BIGINT | PK | N | AUTO_INCREMENT |
| `title` | VARCHAR(500) |  | N | 자료 제목 |
| `source_type` | ENUM |  | N | `PDF`, `TEXT` |
| `organization` | VARCHAR(255) |  | Y | 발표 기관 |
| `published_at` | DATETIME |  | Y | 발표 시점 |
| `source_url` | TEXT |  | Y | 원문 주소 |
| `file_path` | TEXT |  | Y | 업로드 PDF 저장 경로 |
| `raw_text` | LONGTEXT |  | Y | 입력·추출한 원문 |
| `metadata_json` | JSON |  | Y | 파일 정보 등 부가정보 |
| `created_at` | DATETIME |  | N | 기본값 CURRENT_TIMESTAMP |

애플리케이션에서 `file_path`와 `raw_text` 중 최소 하나가 존재하도록 검사합니다.

### `source_evidence` — 원문 근거

| 컬럼 | 타입 | 키 | Null | 설명·제약조건 |
|---|---|---|---|---|
| `id` | BIGINT | PK | N | AUTO_INCREMENT |
| `source_document_id` | BIGINT | FK | N | `source_documents.id`, 삭제 시 CASCADE |
| `evidence_type` | ENUM |  | N | `PAGE_TEXT`, `PARAGRAPH`, `TABLE` |
| `location_label` | VARCHAR(255) |  | Y | 예: `PDF 7쪽`, `3번째 문단` |
| `content` | LONGTEXT |  | N | 실제 원문 근거 |
| `structured_data` | JSON |  | Y | 표 등 구조화 값 |
| `content_hash` | CHAR(64) |  | Y | 중복 감지용 SHA-256 |
| `created_at` | DATETIME |  | N | 기본값 CURRENT_TIMESTAMP |

### `analysis_runs` — AI 분석 실행

| 컬럼 | 타입 | 키 | Null | 설명·제약조건 |
|---|---|---|---|---|
| `id` | BIGINT | PK | N | AUTO_INCREMENT |
| `source_document_id` | BIGINT | FK | N | `source_documents.id`, 삭제 시 CASCADE |
| `model_name` | VARCHAR(100) |  | N | 실제 사용 모델 |
| `prompt_version` | VARCHAR(50) |  | N | 프롬프트 버전 |
| `status` | ENUM |  | N | `PENDING`, `RUNNING`, `COMPLETED`, `FAILED` |
| `structured_source_json` | JSON |  | Y | 자료 구조화 결과 |
| `analysis_json` | JSON |  | Y | 검증된 전체 취재 분석 |
| `error_message` | TEXT |  | Y | 실패 원인 |
| `started_at` | DATETIME |  | Y | 분석 시작 시각 |
| `completed_at` | DATETIME |  | Y | 분석 종료 시각 |
| `created_at` | DATETIME |  | N | 기본값 CURRENT_TIMESTAMP |

### `article_ideas` — 기사 아이디어와 기자 검토

| 컬럼 | 타입 | 키 | Null | 설명·제약조건 |
|---|---|---|---|---|
| `id` | BIGINT | PK | N | AUTO_INCREMENT |
| `analysis_run_id` | BIGINT | FK | N | `analysis_runs.id`, 삭제 시 CASCADE |
| `title` | VARCHAR(500) |  | N | 기사 가제 |
| `angle` | TEXT |  | N | 핵심 기사거리 |
| `why_it_matters` | TEXT |  | N | 취재 가치 |
| `reporting_questions` | JSON |  | N | 취재 질문 배열 |
| `evidence_needed` | JSON |  | N | 추가 확보 자료 배열 |
| `reporting_targets` | JSON |  | Y | 취재 대상 배열 |
| `priority` | ENUM |  | N | `HIGH`, `MEDIUM`, `LOW` |
| `review_status` | ENUM |  | N | `검토대기`, `승인`, `보류`; 기본값 `검토대기` |
| `review_note` | TEXT |  | Y | 기자 메모 |
| `created_at` | DATETIME |  | N | 기본값 CURRENT_TIMESTAMP |
| `updated_at` | DATETIME |  | N | 수정 시 자동 갱신 |

### `article_evidence` — 기사 아이디어와 근거 연결

| 컬럼 | 타입 | 키 | Null | 설명·제약조건 |
|---|---|---|---|---|
| `article_idea_id` | BIGINT | PK, FK | N | `article_ideas.id`, 삭제 시 CASCADE |
| `source_evidence_id` | BIGINT | PK, FK | N | `source_evidence.id`, 삭제 시 CASCADE |
| `relation_type` | ENUM |  | N | `SUPPORTS`, `CONTEXT`, `GAP_TRIGGER` |
| `explanation` | TEXT |  | N | 기사 아이디어와 연결되는 이유 |
| `created_at` | DATETIME |  | N | 기본값 CURRENT_TIMESTAMP |

복합 기본키는 `(article_idea_id, source_evidence_id)`입니다.

### ERD

```mermaid
erDiagram
    SOURCE_DOCUMENTS ||--o{ SOURCE_EVIDENCE : contains
    SOURCE_DOCUMENTS ||--o{ ANALYSIS_RUNS : analyzed_by
    ANALYSIS_RUNS ||--o{ ARTICLE_IDEAS : produces
    ARTICLE_IDEAS ||--o{ ARTICLE_EVIDENCE : cites
    SOURCE_EVIDENCE ||--o{ ARTICLE_EVIDENCE : supports

    SOURCE_DOCUMENTS {
        BIGINT id PK
        VARCHAR title
        ENUM source_type
        VARCHAR organization
        DATETIME published_at
        LONGTEXT raw_text
        JSON metadata_json
    }

    SOURCE_EVIDENCE {
        BIGINT id PK
        BIGINT source_document_id FK
        ENUM evidence_type
        VARCHAR location_label
        LONGTEXT content
        CHAR content_hash
    }

    ANALYSIS_RUNS {
        BIGINT id PK
        BIGINT source_document_id FK
        VARCHAR model_name
        VARCHAR prompt_version
        ENUM status
        JSON structured_source_json
        JSON analysis_json
    }

    ARTICLE_IDEAS {
        BIGINT id PK
        BIGINT analysis_run_id FK
        VARCHAR title
        TEXT angle
        ENUM priority
        ENUM review_status
        TEXT review_note
    }

    ARTICLE_EVIDENCE {
        BIGINT article_idea_id PK,FK
        BIGINT source_evidence_id PK,FK
        ENUM relation_type
        TEXT explanation
    }
```

---

## 6. 데이터 입력 및 처리 방법

### v0.1 입력

| 출처 | 수집 값 | 형식 | 입력 방식 | 상태·주의점 |
|---|---|---|---|---|
| 정책자료집 | 제목, 기관, 본문, 페이지 | PDF | CLI 또는 웹 업로드 | 텍스트 추출 가능한 PDF만 지원; 웹 최대 10MB |
| 정부 보도자료·정책자료 | 제목, 기관, 발표일, 본문, 원문 URL | TEXT | 사용자가 본문 직접 입력 | 작성 예정 |

공공데이터 API와 정부 사이트 URL 자동 수집은 v0.1 필수 기능이 아닙니다.

### 처리 원칙

1. PDF는 페이지별로 텍스트를 추출하고 각 페이지 앞에 `[SOURCE PAGE N]` 표식을 붙입니다.
2. 텍스트 입력은 원문을 그대로 보존하고 문단 단위 위치 정보를 생성하도록 설계합니다.
3. 제목, 기관, 발표일, 입력 형식, 원문 URL, 파일 정보 등 공통 메타데이터를 정규화합니다.
4. 원문 구간에는 페이지·문단 위치와 실제 내용을 함께 저장합니다.
5. 근거 저장 함수는 SHA-256 해시와 자료 ID·PDF 페이지를 활용하며, DB 복합 고유 인덱스로 동일 근거 중복을 방지합니다.
6. 스캔 PDF OCR, 복잡한 표 복원, 외부 데이터 자동 수집은 v0.1에서 지원하지 않습니다.

---

## 7. AI 분석 및 검증 설계

### 3단계 분석

| 단계 | 입력 | 주요 처리 | 출력 |
|---|---|---|---|
| 1. 자료 구조화 | 원문 | 자료 개요, 핵심 주장·수치, 정책 변화, 자료 내부 정보 공백 추출 | `SourceStructure` |
| 2. 취재 분석 | 원문 + 구조화 결과 | 정책 조치, 중요한 변화, 기사 아이디어, 취재 질문, 후속 확인, 관점, 취재 행동 생성 | `ReportingAnalysis` |
| 3. 최종 검증 | 원문 + 두 분석 결과 | 근거 없는 전제, 잘못된 관계, 출처 위치 오류와 스키마 위반을 최소 수정 | 검증된 `ReportingAnalysis` |

세 단계의 프롬프트는 `docs/legacy-opal/prompts/`에 보존되어 있으며, 현재 런타임이 이를 읽어 OpenAI Responses API에 전달합니다. 해당 경로의 자료는 Opal에서 이전한 원본 자산이고, 애플리케이션의 Pydantic 모델과 JSON Schema가 실행 시 출력 계약을 담당합니다.

### 핵심 주장·수치·정책 변화 추출

- 주장 유형을 사실·수치, 인과, 비교, 전망, 평가·홍보성으로 구분합니다.
- 자료 내부 근거 상태는 `SUPPORTED`, `PARTIALLY_SUPPORTED`, `ASSERTION_ONLY`로 구분합니다.
- 이 상태는 자료 안에 근거가 있는지를 뜻하며 독립적인 사실 검증 완료를 뜻하지 않습니다.
- 전후 상태가 모두 자료에서 확인될 때만 Before → After 변화를 만듭니다.

### 정보 공백 탐지 기준

자료 이해에 실질적 영향을 주는 경우에만 다음 공백을 표시합니다.

- `BASELINE`: 비교 기준 누락
- `DENOMINATOR`: 분모·전체 모집단 누락
- `DEFINITION`: 주요 용어·대상·측정 기준 불명확
- `TIME`: 기준 시점·기간 불명확
- `EVIDENCE`: 주장을 평가할 자료 내부 근거 부족
- `PERSPECTIVE`: 영향을 받는 집단·전문가 등 중요한 관점 누락

### 기사 아이디어와 취재 질문

취재 분석은 정책 조치와 중요한 변화에서 출발해 기사 아이디어, 취재 질문, 확인할 증거, 접촉할 대상과 후속 확인 항목을 제안합니다. 원문에 없는 사실을 확정적으로 추가하지 않으며, 예상되는 결과는 사실 진술보다 확인 질문으로 표현합니다. 기사 초안은 생성하지 않습니다.

### 원문 근거 연결 및 검증

- 원문이 최종 사실 근거이고, 구조화 결과는 원문을 찾기 위한 보조 자료입니다.
- 각 분석 객체는 페이지·섹션·인용문·근거 설명 형태의 provenance를 가질 수 있습니다.
- 근거를 확인할 수 없는 provenance 값은 임의로 만들지 않고 `null`로 둡니다.
- 객체 ID 중복, 잘못된 타입의 참조, 존재하지 않는 참조, 정책 조치·변화 설명 불일치를 서버 코드에서 검사합니다.
- 최종 AI 검증 전후에 객체 수와 안정 ID가 유지되는지 확인합니다.
- HTML 렌더러가 분석 객체를 누락하거나 ID를 바꾸지 않았는지 검사합니다.

### 사실, 분석, 미확인 정보의 구분

- **원문 확인 사실:** 원문이 직접 밝히고 실제 근거 위치를 제시할 수 있는 내용
- **AI 분석:** 원문 확인 사실이 어떤 취재 질문이나 검증 필요성을 만드는지에 대한 해석
- **미확인 정보:** 원문만으로 알 수 없어 외부 취재가 필요한 내용

AI 결과는 기자의 판단을 대체하지 않습니다. 현재 웹 `/review`는 아이디어·연결된 근거를 표시하고 기자가 `검토대기`, `승인`, `보류` 상태와 메모를 저장할 수 있습니다. 연결 근거가 없는 아이디어도 표시되며, 승인 차단은 구현되지 않았습니다.

---

## 📐 UI 가이드

| 구분 | 구현 기준 (자료 등록 화면) |
|---|---|
| 화면·반응형 | CSS viewport 기준 650px 이하 분기, 고정 해상도 요구 없음 |
| 레이아웃 | 244px 사이드바 + 본문, 본문 최대 1050px |
| 색상 | 배경 `#f7f1eb`, 본문 `#2b2521`, 주요 버튼 `#e76b2b` |
| 글꼴 | system-ui, Malgun Gothic |
| 버튼·입력 | 버튼 radius 9px, padding 13px 24px; 입력 padding 13px, radius 9px; 파일 입력 점선 |
| 간격 | 본문 좌우 clamp(20px, 5vw, 72px), 패널 padding 30px |
| 상태 | 분석 PENDING/RUNNING/COMPLETED/FAILED; 검토대기/승인/보류 |

기준 코드: [자료 등록 템플릿](app/templates/workspace_upload.html). 다른 화면은 개별 템플릿의 스타일을 따릅니다.

## 🔑 데이터 식별자 규칙

| 식별자 | 실제 규칙 |
|---|---|
| 정책자료·원문 근거·분석 실행·기사 아이디어 `id` | BIGINT 자동 증가(MySQL) / identity(PostgreSQL) |
| `lead_id` | 분석 실행 내부의 문자열 식별자; `(analysis_run_id, lead_id)` 고유 제약 |
| 기사-근거 연결 | `(article_idea_id, source_evidence_id)` 복합 기본키 |
| `content_hash` | 원문 근거 SHA-256 중복 감지 |

`PRJ_001` 같은 신규 접두어 체계는 사용하지 않습니다. [MySQL](db/schema.sql) · [PostgreSQL](db/schema_postgresql.sql).

## 📂 프로그램 및 폴더 구조

```text
app/
  web.py, cli.py           # 웹·CLI 진입점
  pdf.py, pipeline.py     # 원문 추출·3단계 분석
  llm.py, prompts.py      # 모델 호출·지침
  schema.py, validation.py # 구조화 출력·무결성 검사
  analysis_jobs.py, cloud_tasks.py # 분석 실행·큐
  *_repository.py         # DB 접근
  templates/              # 웹 화면
db/                       # MySQL·PostgreSQL 스키마
docs/                     # 방법론·아키텍처·배포 기록
tests/                    # 자동 테스트
Dockerfile, cloudbuild.yaml # 운영 빌드·배포
scripts/deploy_image.py   # 기존 서비스 이미지 갱신
```

## 8. 개발 환경

| 영역 | 기술·설정 | 역할 |
|---|---|---|
| 개발 환경 | Windows, VS Code, Python(로컬 사용 환경: 3.14.7) | 개발 및 실행 |
| 웹 백엔드 | FastAPI, Uvicorn, Jinja2 | 웹 서버·화면 |
| AI 분석 | OpenAI API, Pydantic 및 JSON Schema | 구조화·취재 아이디어·결과 형식 검사 |
| PDF | pypdf | 텍스트 추출 |
| DB | 로컬 MySQL Server 8.0.34, PyMySQL | 로컬 저장 |
| 배포 DB | PostgreSQL, psycopg | Cloud SQL 연결 |
| 배포 | Google Cloud Run, Cloud Tasks | 웹앱 운영 및 비동기 분석 처리 |
| 테스트 | pytest | 자동 테스트 |

실제 의존성은 `requirements.txt`를 기준으로 확인합니다. SQLAlchemy·Alembic은 사용하지 않습니다.

### 환경변수

- OpenAI API: `OPENAI_API_KEY`, `OPENAI_MODEL`
- PostgreSQL: `DATABASE_URL`이 있으면 PostgreSQL에 연결
- 로컬 MySQL: `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, `MYSQL_PASSWORD`
- 운영 접근 보호 및 배포 환경 설정은 `app/web.py`와 [Google Cloud 배포 안내](docs/google-cloud-deployment.md)를 참조

비밀값이 들어 있는 `.env`를 Git에 커밋하지 않습니다. 예시 파일은 `.env.example`입니다.

---

## 9. 실행 방법

### CLI로 PDF 분석

```powershell
python -m pip install -r requirements.txt
python -m app.cli --input docs/legacy-opal/benchmark/deepfake-policy-source-2024-11.pdf --json-output outputs/deepfake-analysis.json --html-output outputs/deepfake-analysis.html
```

`.env`에 OpenAI 키·모델을 설정해야 하며 AI 호출에는 별도 요금이 발생할 수 있습니다. 출력 디렉터리는 미리 생성해야 합니다. 이 명령은 **분석 JSON·HTML을 만들고**, `--source-id`를 생략하면 MySQL에 저장하지 않습니다. 등록된 동일 PDF의 자료 ID를 `--source-id 3`처럼 지정하면 분석 실행과 기사 아이디어를 MySQL에 저장합니다. 기본 CLI는 별도 AI 의미 관계 검토도 실행하지 않습니다.

### MySQL 저장 기능

- `app/source_service.py:register_pdf()`: PDF 텍스트를 추출해 원문 등록
- `app/analysis_repository.py:save_analysis_run()`: 구조화 결과(선택)와 최종 분석 JSON 저장
- `app/idea_repository.py:save_article_idea()`, `save_journalist_review()`, `link_article_evidence()`: 아이디어 등록·기자 상태 갱신·근거 연결
- `app/source_repository.py:save_source_evidence()`: PDF 페이지별 근거 내용 및 해시 저장, 동일 근거 ID 재사용
- `app/review.py`: 기자 검토 기록 JSON 저장·조회

위 저장 함수는 CLI의 선택적 DB 저장이나 웹 `/analyze`에서 호출됩니다. 웹은 AI가 생성한 인용 구간 중 PDF의 단일 페이지에서 공백 제거 후 정확히 일치하는 구간을 원문 근거로 저장하고 `CONTEXT`로 연결합니다. 일치하지 않거나 여러 페이지에서 발견된 구간은 자동 연결하지 않습니다. `CONTEXT`는 문자 존재를 뜻하며 주장에 대한 실질적 뒷받침은 확인하지 않습니다. 기존 자료를 다시 분석하면 API 비용과 새로운 DB 실행 기록이 발생할 수 있습니다.

### 웹 앱

FastAPI 개발 서버 실행:

```powershell
python -m uvicorn app.web:app --reload --host 127.0.0.1 --port 8000
```

- `http://127.0.0.1:8000/`: PDF 업로드(최대 10MB)와 AI 분석 시작. 실제 분석 버튼을 누르면 OpenAI API 요금이 발생하며, 분석 완료 후 `/review?run_id=<신규 ID>`로 이동합니다.
- `http://127.0.0.1:8000/review?run_id=1`: 딥페이크 취재 아이디어·연결 근거 조회 및 기자 검토 저장.
- `http://127.0.0.1:8000/review?run_id=2`: 2025.10.15 부동산 정책자료 실사용 분석의 취재 아이디어 9개 조회.
- `http://127.0.0.1:8000/analysis/2`: 저장된 전체 부동산 정책자료 AI 분석 결과 HTML 조회.
- 현재 웹에는 분석 상태 조회 경로가 있습니다. 실패 후 자동 복구와 배포 환경에서의 정상 동작 여부는 별도 확인이 필요합니다. 원문 근거는 정확 일치하는 일부 구간만 자동 연결합니다.
- `127.0.0.1` 주소는 로컬 개발 PC 전용입니다. 현재 운영 배포는 Google Cloud Run이며 기존 Railway 대응 코드는 이전 배포 기록으로 유지합니다.

---

## 10. 테스트 및 품질 검증

```powershell
python -m pytest -q --basetemp=.pytest_tmp
```

**이전 테스트 기록:** 2026-11-04 로컬 실행 보고 88 passed. 최신 코드 및 이번 문서 수정에 대한 테스트를 새로 실행한 결과는 아닙니다.

검증된 범위: PDF 추출, 구조화 출력 스키마, ID/참조·렌더링 무결성, 기자 검토 모델/저장, MySQL 저장 함수의 정상·오류 처리, 근거 중복 방지 SQL 및 관계 연결 검증. 실제 MySQL에서는 딥페이크 정책자료·분석 결과·아이디어 7건 저장 대조, 검토 상태 롤백, RL1의 근거 2건 연결·동일 연결 보존을 확인했습니다.

**실사용 검증:** 2025.10.15 「주택시장 안정화 대책」의 웹 업로드부터 OpenAI 분석, MySQL 분석 실행 ID 2 저장, 기사 아이디어 9개 및 4개 아이디어에 5개 인용 구간 표시를 확인했습니다. **미완료·미검증:** 전체 인용의 의미적 타당성·누락 원인 해결, 모든 아이디어의 원문 근거 연결, 텍스트 입력, AI 의미 관계 검토 기본 경로 통합, 저장 도중 실패 시 복구, 외부 배포. 부동산 사례에서 중요 아이디어 일부의 근거가 미연결 상태였으며, AI가 논란이나 부작용을 전제로 삼지 않도록 분석 품질을 개선할 여지가 있습니다. 이 과제는 프론트엔드 개발과 분리한 후속 백로그로 관리합니다.


### 후속 개선 백로그

- 정확도·근거 확인 상태와 취재 아이디어 우선순위의 시각적 구별 및 개요 화면 강조
- 실제 사용 화면의 가독성·정보 위계 개선
- 정책 발표·배포일을 기준으로 **발표 이전 선행 보도**와 이후 관련기사 현황을 탐색하고, 이미 보도된 쟁점과 추가 취재할 정보 공백 비교 (미구현)
- [백로그 Issue #1](https://github.com/csy04x2/RGF/issues/1)
