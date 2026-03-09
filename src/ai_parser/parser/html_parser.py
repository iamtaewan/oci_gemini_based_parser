"""BeautifulSoup 기반 HTML 파싱 및 정제."""

from bs4 import BeautifulSoup, Tag

from ai_parser.models.schemas import FetchResult, ParsedDocument

# 제거할 노이즈 태그
_NOISE_TAGS = [
    "script", "style", "noscript",
    "nav", "footer", "header",
    "aside", "form", "iframe",
    "svg", "button", "input",
]

# 본문 영역으로 인식할 태그 (우선순위 순)
_MAIN_CONTENT_SELECTORS = [
    "main",
    "article",
    '[role="main"]',
    "#content",
    "#main",
    ".content",
    ".main",
    "body",
]


def parse(fetch_result: FetchResult) -> ParsedDocument:
    """원시 HTML을 파싱하고 정제하여 ParsedDocument를 반환한다.

    Args:
        fetch_result: FetchResult 객체

    Returns:
        ParsedDocument 객체
    """
    soup = BeautifulSoup(fetch_result.html, "lxml")

    # 노이즈 태그 제거
    for tag_name in _NOISE_TAGS:
        for tag in soup.find_all(tag_name):
            tag.decompose()

    # 메타데이터 추출
    title = _extract_title(soup)
    description = _extract_description(soup)
    language = soup.find("html", attrs={"lang": True})
    lang = language.get("lang", "") if isinstance(language, Tag) else ""  # type: ignore[union-attr]

    # 본문 영역 추출
    body_tag = _find_main_content(soup)
    body_html = str(body_tag) if body_tag else ""
    body_text = body_tag.get_text(separator="\n", strip=True) if body_tag else ""

    return ParsedDocument(
        url=fetch_result.url,
        title=title,
        description=description,
        language=str(lang),
        body_text=body_text,
        body_html=body_html,
    )


def _extract_title(soup: BeautifulSoup) -> str:
    """페이지 제목 추출."""
    # og:title 우선
    og_title = soup.find("meta", property="og:title")
    if isinstance(og_title, Tag):
        content = og_title.get("content")
        if content:
            return str(content).strip()

    title_tag = soup.find("title")
    if isinstance(title_tag, Tag):
        return title_tag.get_text(strip=True)

    return ""


def _extract_description(soup: BeautifulSoup) -> str:
    """페이지 설명 추출."""
    # og:description 우선
    og_desc = soup.find("meta", property="og:description")
    if isinstance(og_desc, Tag):
        content = og_desc.get("content")
        if content:
            return str(content).strip()

    meta_desc = soup.find("meta", attrs={"name": "description"})
    if isinstance(meta_desc, Tag):
        content = meta_desc.get("content")
        if content:
            return str(content).strip()

    return ""


def _find_main_content(soup: BeautifulSoup) -> Tag | None:
    """본문 영역 태그를 찾아 반환한다."""
    for selector in _MAIN_CONTENT_SELECTORS:
        element = soup.select_one(selector)
        if element and isinstance(element, Tag):
            return element
    return None
