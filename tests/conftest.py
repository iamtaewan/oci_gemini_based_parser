"""pytest 공통 픽스처."""

import pytest

from ai_parser.models.schemas import FetchResult, ParsedDocument


@pytest.fixture
def sample_html() -> str:
    """테스트용 샘플 HTML."""
    return """
    <html lang="ko">
    <head>
        <title>테스트 페이지</title>
        <meta name="description" content="테스트 설명">
    </head>
    <body>
        <main>
            <h1>메인 제목</h1>
            <p>메인 제목 아래 본문입니다.</p>
            <h2>첫 번째 섹션</h2>
            <p>첫 번째 섹션 내용입니다. 의미 있는 텍스트가 여기에 들어갑니다.</p>
            <h2>두 번째 섹션</h2>
            <p>두 번째 섹션 내용입니다. 여기에도 의미 있는 텍스트가 있습니다.</p>
            <h3>하위 섹션</h3>
            <p>하위 섹션의 상세 내용입니다.</p>
        </main>
    </body>
    </html>
    """


@pytest.fixture
def sample_fetch_result(sample_html: str) -> FetchResult:
    """테스트용 FetchResult 픽스처."""
    return FetchResult(
        url="https://example.com",
        status_code=200,
        html=sample_html,
    )


@pytest.fixture
def sample_parsed_document() -> ParsedDocument:
    """테스트용 ParsedDocument 픽스처."""
    return ParsedDocument(
        url="https://example.com",
        title="테스트 페이지",
        description="테스트 설명",
        language="ko",
        body_text="메인 제목\n메인 제목 아래 본문입니다.\n첫 번째 섹션\n첫 번째 섹션 내용입니다.",
        body_html="<main><h1>메인 제목</h1><p>본문</p><h2>섹션</h2><p>내용</p></main>",
    )
