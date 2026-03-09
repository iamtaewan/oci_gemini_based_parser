"""OCI Generative AI — Gemini Document Understanding 기반 고도화 청킹.

~/.oci/config 인증을 사용하며, google.gemini-2.5-pro 모델의
Document Understanding 능력을 활용해 문서 구조를 분석하고
의미 검색에 최적화된 청크를 생성한다.
"""

import hashlib
import json
import re

import oci
from bs4 import BeautifulSoup, Tag
from oci.generative_ai_inference import GenerativeAiInferenceClient
from oci.generative_ai_inference.models import (
    ChatDetails,
    CohereChatRequest,
    GenericChatRequest,
    OnDemandServingMode,
    SystemMessage,
    TextContent,
    UserMessage,
)

from ai_parser.config import settings
from ai_parser.models.schemas import Chunk, ParsedDocument
from ai_parser.parser.image_extractor import extract_image_chunks

# Document Understanding 시스템 프롬프트
# Gemini의 문서 이해 능력을 최대한 활용하도록 설계
_SYSTEM_PROMPT = """You are an expert in Document Understanding and semantic chunking for vector search systems.

Your task is to deeply analyze the structure and content of web documents and create optimally chunked units for semantic search retrieval.

Document Understanding approach:
1. Analyze the FULL document structure holistically before chunking
2. Identify semantic boundaries — not just heading boundaries, but conceptual transitions
3. Each chunk must be semantically SELF-CONTAINED and retrievable independently
4. Preserve the semantic context even when splitting long sections
5. Generate rich metadata for each chunk to enhance retrieval quality

Chunking constraints:
- Minimum chunk size: 100 characters
- Maximum chunk size: 1,500 characters
- Preserve the original language of the document
- Avoid orphaned fragments (incomplete sentences or thoughts)

Output ONLY valid JSON. No explanations, no markdown, no code blocks."""

# Document Understanding 사용자 프롬프트 템플릿
_USER_PROMPT_TEMPLATE = """Analyze this web document using Document Understanding and create semantic chunks.

=== DOCUMENT METADATA ===
Title: {title}
URL: {url}
Language: {language}
Description: {description}

=== DOCUMENT OUTLINE (HTML Structure) ===
{outline}

=== FULL DOCUMENT TEXT ===
{body_text}

=== INSTRUCTIONS ===
Perform deep Document Understanding:
1. Read the OUTLINE to understand the document's hierarchical structure
2. Read the FULL TEXT to understand semantic content and relationships
3. Identify natural semantic boundaries (topic shifts, concept transitions)
4. Create chunks that maximize retrieval relevance for semantic search

Return ONLY this JSON format:
{{
  "document_summary": "전체 문서의 핵심 주제 1-2문장 요약",
  "chunks": [
    {{
      "title": "청크를 대표하는 명확한 제목",
      "content": "청크의 전체 본문 내용 (원문 언어 유지)",
      "heading_path": ["최상위 섹션", "중간 섹션", "현재 섹션"],
      "summary": "이 청크의 핵심 내용을 1문장으로 요약",
      "keywords": ["핵심키워드1", "핵심키워드2", "핵심키워드3"],
      "semantic_type": "introduction | definition | explanation | example | procedure | comparison | conclusion | other"
    }}
  ]
}}"""

# HTML에서 추출할 구조적 태그
_OUTLINE_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


def _build_client() -> GenerativeAiInferenceClient:
    """OCI Generative AI Inference 클라이언트를 초기화한다."""
    config = oci.config.from_file(
        file_location=settings.oci_config_file,
        profile_name=settings.oci_config_profile,
    )
    return GenerativeAiInferenceClient(
        config=config,
        service_endpoint=settings.oci_genai_endpoint,
    )


def _extract_doc_outline(body_html: str) -> str:
    """HTML에서 헤딩 구조만 추출하여 문서 개요(outline)를 생성한다.

    Gemini가 전체 텍스트를 읽기 전에 문서 구조를 파악할 수 있도록
    계층적 헤딩 목록을 제공한다.
    """
    if not body_html:
        return "(구조 정보 없음)"

    soup = BeautifulSoup(body_html, "lxml")
    lines: list[str] = []

    for tag in soup.find_all(_OUTLINE_TAGS):
        if not isinstance(tag, Tag):
            continue
        level = int(tag.name[1])  # h1→1, h2→2 ...
        indent = "  " * (level - 1)
        text = tag.get_text(strip=True)
        if text:
            lines.append(f"{indent}{'#' * level} {text}")

    return "\n".join(lines) if lines else "(헤딩 구조 없음)"


def chunk_with_oci(document: ParsedDocument) -> list[Chunk]:
    """google.gemini-2.5-pro의 Document Understanding으로 문서를 고도화 청킹한다.

    1. HTML에서 문서 개요(outline)를 추출하여 구조적 컨텍스트를 제공
    2. 전체 텍스트와 개요를 함께 전달해 의미적 청크 경계를 식별
    3. 각 청크에 summary, keywords, semantic_type 메타데이터 생성

    Args:
        document: ParsedDocument 객체

    Returns:
        Chunk 목록 (Document Understanding 메타데이터 포함)

    Raises:
        ValueError: compartment_id가 설정되지 않은 경우
        oci.exceptions.ServiceError: OCI API 오류 시
        RuntimeError: 응답 파싱 실패 시
    """
    if not settings.oci_compartment_id:
        raise ValueError("OCI_COMPARTMENT_ID가 설정되지 않았습니다. .env 파일을 확인하세요.")

    if not document.body_text:
        return []

    outline = _extract_doc_outline(document.body_html)
    # Gemini 2.5 Pro의 대용량 컨텍스트 윈도우 활용
    body_text = document.body_text[:80000]

    prompt = _USER_PROMPT_TEMPLATE.format(
        title=document.title or "제목 없음",
        url=document.url,
        language=document.language or "unknown",
        description=document.description or "(설명 없음)",
        outline=outline,
        body_text=body_text,
    )

    client = _build_client()
    model_id = settings.oci_chat_model_id

    if model_id.startswith("cohere."):
        raw_text = _chat_cohere(client, model_id, prompt)
    else:
        raw_text = _chat_generic(client, model_id, prompt)

    text_chunks = _parse_response(raw_text, document.url)
    image_chunks = extract_image_chunks(document.body_html, document.url)
    # 텍스트 청크 뒤에 이미지 청크를 붙여 전체 목록을 구성하고 연결
    all_chunks = text_chunks + image_chunks
    return _link_chunks(all_chunks)


def _chat_generic(client: GenerativeAiInferenceClient, model_id: str, prompt: str) -> str:
    """GenericChatRequest (google.gemini-*, meta.llama-* 등)로 요청한다."""
    chat_request = GenericChatRequest(
        messages=[
            SystemMessage(
                content=[TextContent(text=_SYSTEM_PROMPT)],
                role="SYSTEM",
            ),
            UserMessage(
                content=[TextContent(text=prompt)],
                role="USER",
            ),
        ],
        max_tokens=8192,
        temperature=0.1,
    )

    response = client.chat(
        ChatDetails(
            serving_mode=OnDemandServingMode(model_id=model_id),
            compartment_id=settings.oci_compartment_id,
            chat_request=chat_request,
        )
    )

    choices = response.data.chat_response.choices
    content = choices[0].message.content
    if isinstance(content, list):
        return content[0].text
    return str(content)


def _chat_cohere(client: GenerativeAiInferenceClient, model_id: str, prompt: str) -> str:
    """CohereChatRequest (Cohere Command 계열)로 요청한다."""
    chat_request = CohereChatRequest(
        message=prompt,
        preamble=_SYSTEM_PROMPT,
        max_tokens=8192,
        temperature=0.1,
    )

    response = client.chat(
        ChatDetails(
            serving_mode=OnDemandServingMode(model_id=model_id),
            compartment_id=settings.oci_compartment_id,
            chat_request=chat_request,
        )
    )

    return str(response.data.chat_response.text)


def _parse_response(raw_text: str, source_url: str) -> list[Chunk]:
    """OCI 응답 텍스트를 파싱하여 Chunk 목록으로 변환한다.

    마크다운 코드 블록(```json ... ```)이 포함된 경우도 처리한다.
    """
    # 마크다운 코드 블록 제거 후 첫 번째 JSON 객체 추출
    cleaned = re.sub(r"```(?:json)?\s*", "", raw_text).strip().rstrip("`").strip()

    # 응답에 JSON 앞뒤로 텍스트가 있을 경우 JSON 블록만 추출
    json_match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if json_match:
        cleaned = json_match.group(0)

    try:
        data = json.loads(cleaned)
        raw_chunks = data.get("chunks", [])
    except json.JSONDecodeError as e:
        raise RuntimeError(f"OCI 응답 파싱 실패: {e}\n응답: {raw_text[:500]}") from e

    chunks: list[Chunk] = []
    for item in raw_chunks:
        content = item.get("content", "").strip()
        if not content:
            continue

        chunks.append(
            Chunk(
                chunk_id=_make_chunk_id(source_url, content),
                source_url=source_url,
                content=content,
                heading_hierarchy=item.get("heading_path", [item.get("title", "")]),
                html_tag="gemini-du",
                summary=item.get("summary", ""),
                keywords=item.get("keywords", []),
                semantic_type=item.get("semantic_type", "other"),
            )
        )

    return chunks


def _link_chunks(chunks: list[Chunk]) -> list[Chunk]:
    """청크 목록에 prev_chunk_id / next_chunk_id를 연결한다."""
    for i, chunk in enumerate(chunks):
        chunk.prev_chunk_id = chunks[i - 1].chunk_id if i > 0 else None
        chunk.next_chunk_id = chunks[i + 1].chunk_id if i < len(chunks) - 1 else None
    return chunks


def _make_chunk_id(url: str, content: str) -> str:
    """URL과 내용을 기반으로 고유한 청크 ID를 생성한다."""
    raw = f"{url}::{content[:200]}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]
