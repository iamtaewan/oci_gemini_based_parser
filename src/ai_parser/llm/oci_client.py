"""OCI Generative AI Inference 클라이언트."""

import oci
from oci.generative_ai_inference import GenerativeAiInferenceClient
from oci.generative_ai_inference.models import (
    EmbedTextDetails,
    OnDemandServingMode,
)

from ai_parser.config import settings
from ai_parser.models.schemas import Chunk, EmbeddingResult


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


def embed_chunks(chunks: list[Chunk]) -> list[EmbeddingResult]:
    """청크 목록에 대한 임베딩을 생성한다.

    Args:
        chunks: 임베딩할 Chunk 목록

    Returns:
        EmbeddingResult 목록 (청크 + 임베딩 벡터)

    Raises:
        oci.exceptions.ServiceError: OCI API 오류 시
    """
    client = _build_client()
    texts = [chunk.content for chunk in chunks]

    embed_details = EmbedTextDetails(
        inputs=texts,
        serving_mode=OnDemandServingMode(model_id=settings.oci_genai_model_id),
        compartment_id=settings.oci_compartment_id,
        input_type="SEARCH_DOCUMENT",
    )

    response = client.embed_text(embed_details)
    embeddings: list[list[float]] = response.data.embeddings

    return [
        EmbeddingResult(
            chunk=chunk,
            embedding=embedding,
            model_id=settings.oci_genai_model_id,
        )
        for chunk, embedding in zip(chunks, embeddings, strict=True)
    ]
