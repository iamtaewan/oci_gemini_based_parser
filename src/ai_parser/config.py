"""pydantic-settings 기반 설정 관리."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """프로젝트 전역 설정."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # OCI 인증 설정
    oci_config_file: str = "~/.oci/config"
    oci_config_profile: str = "DEFAULT"

    # OCI Generative AI 설정
    oci_region: str = "us-chicago-1"
    oci_compartment_id: str = ""
    oci_genai_endpoint: str = "https://inference.generativeai.us-chicago-1.oci.oraclecloud.com"
    oci_genai_model_id: str = "cohere.embed-multilingual-v3.0"
    # 청킹에 사용할 채팅 모델 (cohere.* → CohereChatRequest, 그 외 → GenericChatRequest)
    oci_chat_model_id: str = "google.gemini-2.5-pro"

    # HTTP 요청 설정
    http_timeout: int = 30
    http_max_retries: int = 3

    # 청킹 설정
    chunk_min_size: int = 100
    chunk_max_size: int = 1500
    chunk_overlap: int = 50


# 전역 설정 인스턴스
settings = Settings()
