# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 언어 및 커뮤니케이션 규칙

- **기본 응답 언어**: 한국어
- **코드 주석**: 한국어로 작성
- **커밋 메시지**: 한국어로 작성
- **문서화**: 한국어로 작성
- **변수명/함수명**: 영어로 작성 (코드 표준 준수)

## 프로젝트 개요

의미 검색에 적합한 웹사이트 chunking 파서.
HTML 구조(h1~h6, section, article)를 기반으로 웹 페이지를 의미 단위로 분할하고, OCI Generative AI로 임베딩을 생성한다.

- **Python**: 3.12
- **패키지 매니저**: uv
- **웹 파싱**: BeautifulSoup4 + lxml + requests
- **LLM (청킹)**: Google Gemini 2.5 Pro (`google-genai` SDK)
- **LLM (임베딩)**: OCI Generative AI (Chicago Region — `us-chicago-1`), `cohere.embed-multilingual-v3.0`
- **UI**: Streamlit (`app.py`)

## 주요 명령어

```bash
# Streamlit UI 실행
uv run streamlit run app.py

# 의존성 설치 (최초 또는 pyproject.toml 변경 후)
uv sync

# 전체 테스트 실행
uv run pytest

# 단일 테스트 실행
uv run pytest tests/test_chunker.py::test_chunk_returns_list -v

# 린트 검사
uv run ruff check .

# 린트 자동 수정
uv run ruff check . --fix

# 코드 포매팅
uv run ruff format .

# 타입 검사
uv run mypy src/

# 패키지 추가
uv add <package>

# 개발 패키지 추가
uv add --dev <package>
```

## 아키텍처

데이터 흐름: `URL → fetcher → parser → gemini_chunker → Chunk 목록`

```
app.py                     # Streamlit UI (3단계: URL 입력 → 크롤링 → 청킹 결과 카드)
src/ai_parser/
├── config.py              # pydantic-settings 기반 설정 (환경변수 / .env)
├── models/schemas.py      # 모듈 간 데이터 계약 (FetchResult, ParsedDocument, Chunk, EmbeddingResult)
├── fetcher/               # requests 기반 HTTP 요청 (재시도, User-Agent 포함)
├── parser/                # BeautifulSoup HTML 파싱, 노이즈 태그 제거, 본문 영역 추출
├── chunker/               # h1~h6 헤딩 계층 기반 청킹 (HTML 구조 기반 fallback용)
└── llm/
    ├── gemini_chunker.py  # Gemini 2.5 Pro 의미 단위 청킹 (JSON 구조화 출력)
    └── oci_client.py      # OCI GenerativeAiInferenceClient 래퍼 (임베딩용)
```

### 핵심 설계 결정

- **청킹**: 헤딩 태그를 순회하며 `heading_stack`으로 계층 경로를 추적. `chunk_min_size` 미만은 건너뛰고, `chunk_max_size` 초과 시 overlap 방식으로 재분할
- **OCI 인증**: `~/.oci/config` API Key 인증 (로컬), `OnDemandServingMode`로 모델 지정
- **설정 관리**: `config.py`의 `settings` 싱글턴 인스턴스를 각 모듈에서 임포트해 사용

## OCI 초기 설정

```bash
# OCI CLI 설치 후 인증 설정
oci setup config
# → ~/.oci/config 파일 생성됨
# → 필요 정보: user OCID, tenancy OCID, region, fingerprint, private key 경로
```

`.env` 파일 생성 (`.env.example` 참조):
```bash
cp .env.example .env
# OCI_COMPARTMENT_ID 등 실제 값 입력
```

OCI Generative AI 엔드포인트: `https://inference.generativeai.us-chicago-1.oci.oraclecloud.com`
