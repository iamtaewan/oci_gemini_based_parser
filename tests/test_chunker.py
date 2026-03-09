"""html_chunker 모듈 테스트."""

from ai_parser.chunker.html_chunker import chunk
from ai_parser.models.schemas import Chunk, ParsedDocument


def test_chunk_returns_list(sample_parsed_document: ParsedDocument) -> None:
    """chunk 함수가 리스트를 반환하는지 확인."""
    result = chunk(sample_parsed_document)
    assert isinstance(result, list)


def test_chunk_returns_chunk_objects(sample_parsed_document: ParsedDocument) -> None:
    """반환된 항목이 Chunk 객체인지 확인."""
    result = chunk(sample_parsed_document)
    for item in result:
        assert isinstance(item, Chunk)


def test_chunk_has_unique_ids(sample_parsed_document: ParsedDocument) -> None:
    """각 청크의 ID가 고유한지 확인."""
    result = chunk(sample_parsed_document)
    ids = [c.chunk_id for c in result]
    assert len(ids) == len(set(ids))


def test_chunk_empty_document() -> None:
    """본문이 없는 문서는 빈 리스트를 반환하는지 확인."""
    doc = ParsedDocument(url="https://example.com", body_html="")
    result = chunk(doc)
    assert result == []


def test_chunk_preserves_source_url(sample_parsed_document: ParsedDocument) -> None:
    """청크에 source_url이 보존되는지 확인."""
    result = chunk(sample_parsed_document)
    for c in result:
        assert c.source_url == sample_parsed_document.url
