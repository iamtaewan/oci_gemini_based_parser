"""requests 기반 웹 페이지 가져오기."""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from ai_parser.config import settings
from ai_parser.models.schemas import FetchResult

# 요청 시 사용할 User-Agent
_USER_AGENT = (
    "Mozilla/5.0 (compatible; ai-parser/0.1; +https://github.com/your-org/ai-parser)"
)


def _build_session() -> requests.Session:
    """재시도 로직이 포함된 requests 세션 생성."""
    session = requests.Session()
    retry = Retry(
        total=settings.http_max_retries,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    session.headers.update({"User-Agent": _USER_AGENT})
    return session


def fetch(url: str) -> FetchResult:
    """URL에서 HTML을 가져와 FetchResult를 반환한다.

    Args:
        url: 가져올 웹 페이지 URL

    Returns:
        FetchResult 객체

    Raises:
        requests.HTTPError: HTTP 오류 응답 시
        requests.RequestException: 네트워크 오류 시
    """
    session = _build_session()
    response = session.get(url, timeout=settings.http_timeout)
    response.raise_for_status()

    return FetchResult(
        url=url,
        status_code=response.status_code,
        html=response.text,
        content_type=response.headers.get("Content-Type", ""),
        encoding=response.encoding or "utf-8",
    )
