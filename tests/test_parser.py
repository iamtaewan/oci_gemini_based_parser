"""html_parser 모듈 테스트."""

from ai_parser.models.schemas import FetchResult, ParsedDocument
from ai_parser.parser.html_parser import parse


def test_parse_extracts_title(sample_fetch_result: FetchResult) -> None:
    """페이지 제목이 올바르게 추출되는지 확인."""
    result = parse(sample_fetch_result)
    assert result.title == "테스트 페이지"


def test_parse_extracts_description(sample_fetch_result: FetchResult) -> None:
    """페이지 설명이 올바르게 추출되는지 확인."""
    result = parse(sample_fetch_result)
    assert result.description == "테스트 설명"


def test_parse_extracts_language(sample_fetch_result: FetchResult) -> None:
    """페이지 언어가 올바르게 추출되는지 확인."""
    result = parse(sample_fetch_result)
    assert result.language == "ko"


def test_parse_returns_parsed_document(sample_fetch_result: FetchResult) -> None:
    """parse 함수가 ParsedDocument를 반환하는지 확인."""
    result = parse(sample_fetch_result)
    assert isinstance(result, ParsedDocument)
    assert result.url == sample_fetch_result.url


def test_parse_removes_script_tags(sample_fetch_result: FetchResult) -> None:
    """script 태그가 제거되는지 확인."""
    result = parse(sample_fetch_result)
    assert "<script" not in result.body_html
