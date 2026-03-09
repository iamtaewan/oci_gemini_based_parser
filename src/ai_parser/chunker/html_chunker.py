"""HTML 구조 기반 의미 단위 청킹."""

import hashlib
from collections.abc import Iterator

from bs4 import BeautifulSoup, NavigableString, Tag

from ai_parser.config import settings
from ai_parser.models.schemas import Chunk, ParsedDocument

# 청킹 경계로 사용할 헤딩 태그
_HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}

# 청킹 경계로 사용할 시맨틱 태그
_SECTION_TAGS = {"section", "article"}


def chunk(document: ParsedDocument) -> list[Chunk]:
    """ParsedDocument를 HTML 구조 기반으로 의미 단위 청크로 분할한다.

    헤딩(h1~h6) 및 시맨틱 태그(section, article)를 기준으로
    계층적으로 텍스트를 분할한다.

    Args:
        document: ParsedDocument 객체

    Returns:
        Chunk 목록
    """
    if not document.body_html:
        return []

    soup = BeautifulSoup(document.body_html, "lxml")
    chunks: list[Chunk] = []

    for chunk_data in _extract_chunks(soup, document.url):
        content = chunk_data["content"].strip()
        # 최소 크기 미만인 청크는 건너뜀
        if len(content) < settings.chunk_min_size:
            continue

        # 최대 크기 초과 시 하위 분할
        if len(content) > settings.chunk_max_size:
            sub_chunks = _split_large_chunk(
                content=content,
                source_url=document.url,
                heading_hierarchy=chunk_data["heading_hierarchy"],
                html_tag=chunk_data["html_tag"],
            )
            chunks.extend(sub_chunks)
        else:
            chunks.append(
                Chunk(
                    chunk_id=_make_chunk_id(document.url, content),
                    source_url=document.url,
                    content=content,
                    heading_hierarchy=chunk_data["heading_hierarchy"],
                    html_tag=chunk_data["html_tag"],
                )
            )

    return chunks


def _extract_chunks(soup: BeautifulSoup, url: str) -> Iterator[dict]:  # type: ignore[type-arg]
    """HTML DOM을 순회하며 헤딩 기반 청크 데이터를 추출한다."""
    # 현재 헤딩 계층 추적 (h1~h6에 대응하는 인덱스 0~5)
    heading_stack: list[str] = []
    current_texts: list[str] = []
    current_tag = ""

    def flush() -> Iterator[dict]:  # type: ignore[type-arg]
        """누적된 텍스트를 청크로 방출한다."""
        text = "\n".join(t for t in current_texts if t.strip())
        if text.strip():
            yield {
                "content": text,
                "heading_hierarchy": list(heading_stack),
                "html_tag": current_tag,
            }

    body = soup.find("body") or soup
    if not isinstance(body, Tag):
        return

    for element in body.descendants:
        if isinstance(element, NavigableString):
            text = element.strip()
            if text:
                current_texts.append(text)
        elif isinstance(element, Tag):
            tag_name = element.name

            if tag_name in _HEADING_TAGS:
                # 헤딩을 만나면 이전 누적 텍스트를 방출
                yield from flush()
                current_texts = []

                heading_level = int(tag_name[1])  # h1 → 1, h2 → 2 ...
                heading_text = element.get_text(strip=True)

                # 현재 헤딩 레벨에 맞게 스택 조정
                # 같은 레벨 이상의 항목을 스택에서 제거
                while len(heading_stack) >= heading_level:
                    heading_stack.pop()
                heading_stack.append(heading_text)
                current_tag = tag_name

    # 마지막 누적 텍스트 방출
    yield from flush()


def _split_large_chunk(
    content: str,
    source_url: str,
    heading_hierarchy: list[str],
    html_tag: str,
) -> list[Chunk]:
    """최대 크기를 초과하는 청크를 overlap을 포함하여 재분할한다."""
    chunks: list[Chunk] = []
    max_size = settings.chunk_max_size
    overlap = settings.chunk_overlap
    start = 0

    while start < len(content):
        end = start + max_size
        sub_content = content[start:end]

        chunks.append(
            Chunk(
                chunk_id=_make_chunk_id(source_url, sub_content),
                source_url=source_url,
                content=sub_content,
                heading_hierarchy=heading_hierarchy,
                html_tag=html_tag,
            )
        )

        if end >= len(content):
            break
        # overlap만큼 겹쳐서 다음 청크 시작
        start = end - overlap

    return chunks


def _make_chunk_id(url: str, content: str) -> str:
    """URL과 내용을 기반으로 고유한 청크 ID를 생성한다."""
    raw = f"{url}::{content[:200]}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]
