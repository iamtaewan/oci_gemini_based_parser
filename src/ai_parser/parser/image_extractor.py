"""HTML 본문에서 이미지 정보를 추출하여 이미지 청크를 생성한다."""

import hashlib
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup, NavigableString, Tag

from ai_parser.models.schemas import Chunk

# 헤딩 태그 집합
_HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}

# 이미지 주변 컨텍스트를 가져올 최대 문자 수
_CONTEXT_MAX_CHARS = 200


def extract_image_chunks(body_html: str, source_url: str) -> list[Chunk]:
    """본문 HTML에서 이미지를 추출하여 이미지 청크 목록을 반환한다.

    DOM을 순서대로 순회하며 헤딩 스택을 유지하고,
    각 <img> 위치에서의 헤딩 계층 컨텍스트를 함께 기록한다.

    data: URI 이미지, src가 없는 이미지는 건너뛴다.

    Args:
        body_html: 정제된 본문 HTML 문자열
        source_url: 페이지 URL (상대 경로 → 절대 경로 변환용)

    Returns:
        이미지 Chunk 목록
    """
    if not body_html:
        return []

    soup = BeautifulSoup(body_html, "lxml")
    chunks: list[Chunk] = []

    # 헤딩 스택: 인덱스 0 = h1, ..., 5 = h6
    heading_stack: list[str] = []

    for element in soup.descendants:
        if not isinstance(element, Tag):
            continue

        tag_name = element.name

        # 헤딩 추적
        if tag_name in _HEADING_TAGS:
            level = int(tag_name[1])
            text = element.get_text(strip=True)
            while len(heading_stack) >= level:
                heading_stack.pop()
            heading_stack.append(text)
            continue

        # 이미지 처리
        if tag_name == "img":
            chunk = _build_image_chunk(element, source_url, list(heading_stack))
            if chunk:
                chunks.append(chunk)

    return chunks


def _build_image_chunk(img: Tag, source_url: str, heading_stack: list[str]) -> Chunk | None:
    """<img> 태그 하나로부터 Chunk를 생성한다."""
    src = img.get("src", "")
    if not src or not isinstance(src, str):
        return None

    # data: URI 이미지 건너뜀
    if src.startswith("data:"):
        return None

    # 상대 경로 → 절대 경로
    image_url = urljoin(source_url, src)

    # URL 유효성 기본 검사
    parsed = urlparse(image_url)
    if parsed.scheme not in ("http", "https"):
        return None

    alt = str(img.get("alt", "")).strip()
    title = str(img.get("title", "")).strip()
    caption = _extract_caption(img)
    context = _extract_context(img)

    # 콘텐츠 조합
    description = alt or title or "설명 없음"
    content_parts = [f"[이미지] {description}"]
    if caption:
        content_parts.append(f"캡션: {caption}")
    if context:
        content_parts.append(f"주변 내용: {context}")
    content_parts.append(f"이미지 URL: {image_url}")

    content = "\n".join(content_parts)

    return Chunk(
        chunk_id=_make_chunk_id(source_url, image_url),
        source_url=source_url,
        content=content,
        heading_hierarchy=list(heading_stack),
        html_tag="img",
        summary=description,
        keywords=_extract_keywords(alt, title, caption),
        semantic_type="image",
        image_url=image_url,
    )


def _extract_caption(img: Tag) -> str:
    """이미지의 <figcaption> 또는 인접 캡션 텍스트를 추출한다."""
    # <figure> 부모에서 <figcaption> 탐색
    figure = img.find_parent("figure")
    if isinstance(figure, Tag):
        figcaption = figure.find("figcaption")
        if isinstance(figcaption, Tag):
            return figcaption.get_text(strip=True)
    return ""


def _extract_context(img: Tag) -> str:
    """이미지 주변(부모 또는 형제)의 텍스트를 추출한다."""
    # 부모 단락이나 div에서 텍스트 수집
    parent = img.parent
    if not isinstance(parent, Tag):
        return ""

    parts: list[str] = []
    for child in parent.children:
        if isinstance(child, NavigableString):
            text = child.strip()
            if text:
                parts.append(text)
        elif isinstance(child, Tag) and child.name not in ("img", "figure"):
            text = child.get_text(strip=True)
            if text:
                parts.append(text)

    context = " ".join(parts).strip()
    return context[:_CONTEXT_MAX_CHARS] if len(context) > _CONTEXT_MAX_CHARS else context


def _extract_keywords(alt: str, title: str, caption: str) -> list[str]:
    """alt, title, caption에서 키워드를 추출한다."""
    keywords: list[str] = []
    for text in (alt, title, caption):
        if text:
            # 공백 기준으로 분리하고 3자 이상인 토큰만 사용
            keywords.extend(w for w in text.split() if len(w) >= 3)
    # 중복 제거, 최대 5개
    seen: set[str] = set()
    result: list[str] = []
    for kw in keywords:
        if kw not in seen:
            seen.add(kw)
            result.append(kw)
        if len(result) == 5:
            break
    return result


def _make_chunk_id(source_url: str, image_url: str) -> str:
    """source_url + image_url 조합으로 고유한 청크 ID를 생성한다."""
    raw = f"{source_url}::img::{image_url}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]
