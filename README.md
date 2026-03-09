# AI Parser

의미 검색(Semantic Search)에 적합한 웹사이트 **Document Understanding 기반 청킹 파서**입니다.

OCI Generative AI의 `google.gemini-2.5-pro` 모델이 웹 페이지를 문서 전체 구조 관점에서 분석하여,
기계적 분할이 아닌 **의미 단위**로 청크를 생성합니다.
각 청크에는 요약, 키워드, 의미 유형, 앞뒤 청크 연결 정보가 포함되어 RAG 파이프라인에 바로 활용할 수 있습니다.

---

## 주요 기능

- **Document Understanding 청킹** — Gemini 2.5 Pro가 HTML 개요(outline)와 전체 텍스트를 함께 분석해 의미적으로 완결된 청크 생성
- **이미지 청크** — `<img>` 태그에서 alt, figcaption, 주변 컨텍스트를 추출해 이미지 정보도 별도 청크로 포함
- **ChunkMeta JSON** — 각 청크에 연결된 메타데이터(URL, 헤딩 경로, prev/next 청크 ID 등)를 JSON으로 출력
- **Streamlit UI** — URL 입력 → 크롤링 → 청킹 결과를 카드 형태로 시각화

---

## 아키텍처

```
URL
 └─► fetch()               웹 크롤링 (Session + Retry + User-Agent)
       └─► parse()           HTML 파싱 (노이즈 제거 + 본문 영역 식별)
             └─► chunk_with_oci()
                   ├─► _extract_doc_outline()   HTML 헤딩 구조 추출
                   ├─► Gemini 2.5 Pro API 호출  Document Understanding 청킹
                   ├─► extract_image_chunks()   이미지 청크 생성
                   └─► _link_chunks()           prev/next 연결
                         └─► list[Chunk]
                               └─► chunk.to_meta() → ChunkMeta (벡터 DB 저장용)
```

---

## 기술 스택

| 구분 | 기술 |
|------|------|
| 언어 | Python 3.12 |
| 패키지 관리 | uv |
| 웹 파싱 | requests + BeautifulSoup4 + lxml |
| LLM (청킹) | OCI Generative AI — `google.gemini-2.5-pro` (Chicago Region) |
| LLM (임베딩) | OCI Generative AI — `cohere.embed-multilingual-v3.0` |
| 인증 | `~/.oci/config` API Key |
| UI | Streamlit |

---

## 빠른 시작

### 1. 의존성 설치

```bash
# uv 설치 (미설치 시)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 프로젝트 클론 후
uv sync
```

### 2. OCI 인증 설정

```bash
# OCI CLI 설치 후 인증 초기 설정
oci setup config
# → ~/.oci/config 파일 생성
# → 필요 정보: user OCID, tenancy OCID, region, fingerprint, private key 경로
```

### 3. 환경변수 설정

```bash
cp .env.example .env
# .env 파일에서 OCI_COMPARTMENT_ID 등 실제 값 입력
```

### 4. UI 실행

```bash
./scripts/run.sh
# → http://localhost:8501 에서 접속
```

---

## 프로젝트 구조

```
002.ai_parser/
├── app.py                        # Streamlit UI
├── scripts/
│   └── run.sh                    # 앱 실행 스크립트 (기존 프로세스 자동 종료)
├── notebooks/                    # Jupyter 학습 노트북 (5개)
├── src/
│   └── ai_parser/
│       ├── config.py             # pydantic-settings 기반 전역 설정
│       ├── models/
│       │   └── schemas.py        # 데이터 모델 (Chunk, ChunkMeta, ParsedDocument 등)
│       ├── fetcher/
│       │   └── web_fetcher.py    # HTTP 요청 (Session + Retry)
│       ├── parser/
│       │   ├── html_parser.py    # HTML 파싱 및 정제
│       │   └── image_extractor.py# 이미지 청크 추출
│       ├── chunker/
│       │   └── html_chunker.py   # HTML 구조 기반 청킹 (fallback)
│       └── llm/
│           ├── oci_chunker.py    # Gemini Document Understanding 청킹 (핵심)
│           └── oci_client.py     # OCI 임베딩 클라이언트
└── tests/                        # pytest 테스트
```

---

## 환경변수

`.env.example`을 복사하여 `.env`로 사용합니다.

| 변수 | 기본값 | 설명 |
|------|--------|------|
| `OCI_CONFIG_FILE` | `~/.oci/config` | OCI 인증 파일 경로 |
| `OCI_CONFIG_PROFILE` | `DEFAULT` | OCI 설정 프로필 이름 |
| `OCI_REGION` | `us-chicago-1` | OCI 리전 (Chicago) |
| `OCI_COMPARTMENT_ID` | _(필수)_ | OCI 컴파트먼트 OCID |
| `OCI_GENAI_ENDPOINT` | Chicago 엔드포인트 | Generative AI 서비스 엔드포인트 |
| `OCI_CHAT_MODEL_ID` | `google.gemini-2.5-pro` | 청킹에 사용할 채팅 모델 |
| `OCI_GENAI_MODEL_ID` | `cohere.embed-multilingual-v3.0` | 임베딩 모델 |
| `HTTP_TIMEOUT` | `30` | HTTP 요청 타임아웃 (초) |
| `HTTP_MAX_RETRIES` | `3` | HTTP 최대 재시도 횟수 |
| `CHUNK_MIN_SIZE` | `100` | 청크 최소 크기 (자) |
| `CHUNK_MAX_SIZE` | `1500` | 청크 최대 크기 (자) |
| `CHUNK_OVERLAP` | `50` | 청크 분할 시 겹침 크기 (자) |

---

## Chunk 모델

청킹 결과의 핵심 데이터 구조입니다.

| 필드 | 타입 | 설명 |
|------|------|------|
| `chunk_id` | `str` | SHA-256 기반 고유 ID (16자) |
| `source_url` | `str` | 원본 페이지 URL |
| `content` | `str` | 청크 본문 텍스트 |
| `heading_hierarchy` | `list[str]` | 헤딩 계층 경로 (예: `["개요", "설치 방법"]`) |
| `summary` | `str` | Gemini가 생성한 1문장 요약 |
| `keywords` | `list[str]` | 핵심 키워드 목록 |
| `semantic_type` | `str` | 의미 유형 (`introduction` / `definition` / `explanation` / `example` / `procedure` / `comparison` / `conclusion` / `image` / `other`) |
| `prev_chunk_id` | `str \| None` | 이전 청크 ID |
| `next_chunk_id` | `str \| None` | 다음 청크 ID |
| `image_url` | `str` | 이미지 청크 전용 — 이미지 절대 URL |
| `char_count` | `int` | 본문 문자 수 (자동 계산) |

### ChunkMeta JSON 예시

```json
{
  "chunk_id": "a1b2c3d4e5f6g7h8",
  "prev_chunk_id": "f8e7d6c5b4a39281",
  "next_chunk_id": "12345678abcdef90",
  "source_url": "https://example.com/docs/intro",
  "heading_path": ["시작하기", "설치 방법"],
  "semantic_type": "procedure",
  "keywords": ["설치", "uv", "Python"],
  "char_count": 342,
  "image_url": ""
}
```

---

## Jupyter 노트북 학습 가이드

`notebooks/` 폴더에 개념 학습용 노트북 5개가 있습니다.
Cursor에서 열고 커널로 **"AI Parser (Python 3.12)"** 를 선택하세요.

```bash
# 커널 등록 (최초 1회)
uv run python -m ipykernel install --user --name ai-parser --display-name "AI Parser (Python 3.12)"
```

| 파일 | 주제 |
|------|------|
| `01_web_fetching.ipynb` | 웹 크롤링 기초 — Session, Retry, User-Agent |
| `02_html_parsing.ipynb` | HTML 파싱 — BeautifulSoup, 노이즈 제거, 본문 식별 |
| `03_chunking_strategy.ipynb` | 청킹 전략 — 헤딩 스택 알고리즘, Chunk 모델, prev/next 연결 |
| `04_image_extraction.ipynb` | 이미지 추출 — img 태그 분석, 절대 URL 변환 |
| `05_oci_document_understanding.ipynb` | OCI Generative AI — 인증, 프롬프트 설계, 전체 파이프라인 |

---

## 개발 명령어

```bash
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
```
