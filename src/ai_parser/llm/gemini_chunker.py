"""OCI Generative AI 기반 의미 단위 청킹.

이 모듈은 이전 Gemini 구현을 대체합니다.
하위 호환성을 위해 파일명을 유지하며, 실제로는 OCI Generative AI를 사용합니다.
"""

from ai_parser.llm.oci_chunker import chunk_with_oci as chunk_with_gemini

__all__ = ["chunk_with_gemini"]
