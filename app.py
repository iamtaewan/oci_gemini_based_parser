"""Streamlit 기반 웹사이트 Chunking 파서 UI."""

import json

import streamlit as st

from ai_parser.fetcher.web_fetcher import fetch
from ai_parser.llm.oci_chunker import chunk_with_oci
from ai_parser.models.schemas import Chunk, ParsedDocument
from ai_parser.parser.html_parser import parse

# ──────────────────────────────────────────────
# 헬퍼 함수 (호출 전에 정의)
# ──────────────────────────────────────────────

# semantic_type별 색상 매핑
_SEMANTIC_TYPE_COLOR: dict[str, str] = {
    "introduction": "🟦",
    "definition": "🟨",
    "explanation": "🟩",
    "example": "🟧",
    "procedure": "🟪",
    "comparison": "🟫",
    "conclusion": "🟥",
    "image": "🖼️",
    "other": "⬜",
}


def _render_chunk_card(index: int, chunk: Chunk) -> None:
    """청크 하나를 Document Understanding 메타데이터와 함께 카드로 렌더링한다."""
    breadcrumb = " › ".join(chunk.heading_hierarchy) if chunk.heading_hierarchy else ""
    stype = chunk.semantic_type or "other"
    stype_icon = _SEMANTIC_TYPE_COLOR.get(stype, "⬜")

    with st.container(border=True):
        # 헤더: 번호 + semantic_type
        header_col, type_col = st.columns([3, 1])
        with header_col:
            st.markdown(f"**#{index}**  {breadcrumb or '—'}")
        with type_col:
            st.markdown(f"{stype_icon} `{stype}`")

        # 이미지 청크: 미리보기 표시
        if chunk.semantic_type == "image" and chunk.image_url:
            try:
                st.image(chunk.image_url, use_container_width=True)
            except Exception:
                st.markdown(f"🖼️ [{chunk.image_url}]({chunk.image_url})")

        # 요약 (Document Understanding 메타데이터)
        if chunk.summary:
            st.info(chunk.summary, icon="💡")

        # 본문 내용 (접기/펼치기)
        with st.expander("본문 보기", expanded=chunk.semantic_type != "image"):
            st.markdown(chunk.content)

        # 키워드 태그
        if chunk.keywords:
            kw_str = " &nbsp; ".join(f"`{kw}`" for kw in chunk.keywords)
            st.markdown(f"🏷️ {kw_str}")

        # 메타 JSON
        with st.expander("📋 Meta JSON", expanded=False):
            st.json(json.loads(chunk.to_meta().model_dump_json()))

        # 하단 정보 바
        info_col1, info_col2 = st.columns(2)
        with info_col1:
            st.caption(f"📏 {chunk.char_count:,}자")
        with info_col2:
            st.caption(f"🔑 `{chunk.chunk_id}`")


# ──────────────────────────────────────────────
# 페이지 기본 설정
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="AI Parser — 웹사이트 Chunking",
    page_icon="🔍",
    layout="wide",
)

st.title("🔍 AI Parser — 웹사이트 Chunking 도구")
st.caption("URL을 입력하면 페이지를 크롤링하고, OCI Generative AI로 의미 단위 청킹을 수행합니다.")

# ──────────────────────────────────────────────
# 세션 상태 초기화
# ──────────────────────────────────────────────
if "parsed_doc" not in st.session_state:
    st.session_state.parsed_doc: ParsedDocument | None = None
if "chunks" not in st.session_state:
    st.session_state.chunks: list[Chunk] | None = None
if "crawl_error" not in st.session_state:
    st.session_state.crawl_error: str = ""
if "chunk_error" not in st.session_state:
    st.session_state.chunk_error: str = ""

# ──────────────────────────────────────────────
# URL 입력 & 크롤링
# ──────────────────────────────────────────────
st.subheader("1단계. URL 입력 및 크롤링")

col_url, col_btn = st.columns([5, 1])
with col_url:
    url_input = st.text_input(
        label="URL",
        value="https://docs.oracle.com/en-us/iaas/Content/Identity/Tasks/addingidcsusersandgroups.htm",
        label_visibility="collapsed",
    )
with col_btn:
    crawl_clicked = st.button("🌐 크롤링", use_container_width=True)

if crawl_clicked:
    if not url_input.strip():
        st.warning("URL을 입력해 주세요.")
    else:
        # 이전 결과 초기화
        st.session_state.parsed_doc = None
        st.session_state.chunks = None
        st.session_state.crawl_error = ""
        st.session_state.chunk_error = ""

        with st.spinner("페이지를 가져오는 중..."):
            try:
                fetch_result = fetch(url_input.strip())
                st.session_state.parsed_doc = parse(fetch_result)
            except Exception as e:
                st.session_state.crawl_error = str(e)

# ──────────────────────────────────────────────
# 크롤링 오류 표시
# ──────────────────────────────────────────────
if st.session_state.crawl_error:
    st.error(f"크롤링 오류: {st.session_state.crawl_error}")

# ──────────────────────────────────────────────
# 크롤링 결과 미리보기
# ──────────────────────────────────────────────
if st.session_state.parsed_doc is not None:
    doc = st.session_state.parsed_doc

    st.divider()
    st.subheader("2단계. 크롤링 결과 미리보기")

    # 페이지 메타 정보
    meta_col1, meta_col2 = st.columns(2)
    with meta_col1:
        st.markdown(f"**제목:** {doc.title or '—'}")
        st.markdown(f"**언어:** {doc.language or '—'}")
    with meta_col2:
        st.markdown(f"**URL:** {doc.url}")
        st.markdown(f"**설명:** {doc.description or '—'}")

    # 본문 텍스트 미리보기
    with st.expander("본문 텍스트 미리보기", expanded=False):
        preview_text = doc.body_text[:3000]
        if len(doc.body_text) > 3000:
            preview_text += f"\n\n... (총 {len(doc.body_text):,}자 중 3,000자 표시)"
        st.text(preview_text)

    st.markdown(f"**추출된 본문:** 총 **{len(doc.body_text):,}자**")

    # ──────────────────────────────────────────
    # 청킹 실행
    # ──────────────────────────────────────────
    st.divider()
    st.subheader("3단계. Gemini 2.5 Pro — Document Understanding 청킹")

    chunk_clicked = st.button("✂️ 청킹 시작", type="primary")

    if chunk_clicked:
        st.session_state.chunks = None
        st.session_state.chunk_error = ""

        with st.spinner("Gemini 2.5 Pro가 문서 구조를 분석하는 중... (Document Understanding)"):
            try:
                st.session_state.chunks = chunk_with_oci(doc)
            except Exception as e:
                st.session_state.chunk_error = str(e)

    # ──────────────────────────────────────────
    # 청킹 오류 표시
    # ──────────────────────────────────────────
    if st.session_state.chunk_error:
        st.error(f"청킹 오류: {st.session_state.chunk_error}")

    # ──────────────────────────────────────────
    # 청킹 결과 출력
    # ──────────────────────────────────────────
    if st.session_state.chunks is not None:
        chunks = st.session_state.chunks

        st.divider()
        st.subheader(f"청킹 결과 — 총 {len(chunks)}개 청크")

        if not chunks:
            st.info("추출된 청크가 없습니다. 본문이 너무 짧거나 파싱에 실패했을 수 있습니다.")
        else:
            # 통계 요약
            total_chars = sum(c.char_count for c in chunks)
            avg_chars = total_chars // len(chunks) if chunks else 0

            # semantic_type 분포 계산
            type_counts: dict[str, int] = {}
            for c in chunks:
                t = c.semantic_type or "other"
                type_counts[t] = type_counts.get(t, 0) + 1

            stat1, stat2, stat3 = st.columns(3)
            stat1.metric("총 청크 수", f"{len(chunks)}개")
            stat2.metric("총 문자 수", f"{total_chars:,}자")
            stat3.metric("평균 청크 크기", f"{avg_chars:,}자")

            # semantic_type 분포 표시
            if type_counts:
                type_labels = " &nbsp;".join(
                    f"`{t}` **{n}**" for t, n in sorted(type_counts.items())
                )
                st.markdown(f"**유형 분포:** {type_labels}")

            st.divider()

            # 청크 카드 출력 (2열 그리드)
            for i in range(0, len(chunks), 2):
                left_col, right_col = st.columns(2)

                for col, idx in [(left_col, i), (right_col, i + 1)]:
                    if idx >= len(chunks):
                        break
                    chunk = chunks[idx]
                    with col:
                        _render_chunk_card(idx + 1, chunk)
