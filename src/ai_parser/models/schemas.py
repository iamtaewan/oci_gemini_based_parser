"""프로젝트 전반에서 사용하는 Pydantic 데이터 모델."""

from pydantic import BaseModel, Field


class FetchResult(BaseModel):
    """웹 페이지 가져오기 결과."""

    url: str
    status_code: int
    html: str
    content_type: str = ""
    encoding: str = "utf-8"


class ParsedDocument(BaseModel):
    """HTML 파싱 및 정제 결과."""

    url: str
    title: str = ""
    description: str = ""
    language: str = ""
    # 정제된 본문 텍스트 (태그 제거)
    body_text: str = ""
    # 정제된 본문 HTML (노이즈 태그 제거 후)
    body_html: str = ""


class Chunk(BaseModel):
    """Document Understanding 기반 청킹 단위."""

    chunk_id: str
    source_url: str
    content: str
    # 헤딩 계층 경로 (예: ["메인 제목", "하위 섹션"])
    heading_hierarchy: list[str] = Field(default_factory=list)
    # 원본 처리 방식 태그
    html_tag: str = ""
    char_count: int = 0
    # Document Understanding 메타데이터
    summary: str = ""
    keywords: list[str] = Field(default_factory=list)
    # 청크의 의미 유형 (introduction/definition/explanation/example/conclusion/other)
    semantic_type: str = ""
    # 앞뒤 청크 연결 (청크 목록 확정 후 설정)
    prev_chunk_id: str | None = None
    next_chunk_id: str | None = None
    # 이미지 청크 전용 (semantic_type == "image" 일 때 사용)
    image_url: str = ""

    def model_post_init(self, __context: object) -> None:
        """char_count를 content 길이로 자동 설정."""
        if self.char_count == 0:
            object.__setattr__(self, "char_count", len(self.content))

    def to_meta(self) -> "ChunkMeta":
        """청크의 메타 정보만 추출한다."""
        return ChunkMeta(
            chunk_id=self.chunk_id,
            prev_chunk_id=self.prev_chunk_id,
            next_chunk_id=self.next_chunk_id,
            source_url=self.source_url,
            heading_path=self.heading_hierarchy,
            semantic_type=self.semantic_type,
            keywords=self.keywords,
            char_count=self.char_count,
            image_url=self.image_url,
        )


class ChunkMeta(BaseModel):
    """청크의 메타 정보 (벡터 DB 저장 및 검색 결과 표시용)."""

    chunk_id: str
    prev_chunk_id: str | None
    next_chunk_id: str | None
    source_url: str
    heading_path: list[str]
    semantic_type: str
    keywords: list[str]
    char_count: int
    image_url: str = ""


class EmbeddingResult(BaseModel):
    """청크 + 임베딩 벡터 결과."""

    chunk: Chunk
    embedding: list[float]
    model_id: str = ""
