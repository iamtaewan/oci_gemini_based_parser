"""oci_client 모듈 테스트."""

from unittest.mock import MagicMock, patch

from ai_parser.llm.oci_client import embed_chunks
from ai_parser.models.schemas import Chunk, EmbeddingResult


def _make_chunk(content: str = "테스트 내용입니다.") -> Chunk:
    return Chunk(
        chunk_id="test-id-001",
        source_url="https://example.com",
        content=content,
    )


def test_embed_chunks_returns_embedding_results() -> None:
    """embed_chunks가 EmbeddingResult 목록을 반환하는지 확인."""
    chunks = [_make_chunk()]
    mock_embedding = [0.1, 0.2, 0.3]

    with patch("ai_parser.llm.oci_client._build_client") as mock_build:
        mock_client = MagicMock()
        mock_build.return_value = mock_client
        mock_response = MagicMock()
        mock_response.data.embeddings = [mock_embedding]
        mock_client.embed_text.return_value = mock_response

        result = embed_chunks(chunks)

    assert len(result) == 1
    assert isinstance(result[0], EmbeddingResult)
    assert result[0].embedding == mock_embedding
    assert result[0].chunk == chunks[0]
