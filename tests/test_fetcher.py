"""web_fetcher 모듈 테스트."""

from unittest.mock import MagicMock, patch

import pytest
import requests

from ai_parser.fetcher.web_fetcher import fetch
from ai_parser.models.schemas import FetchResult


def test_fetch_success(sample_html: str) -> None:
    """정상적인 URL에서 HTML을 가져오는지 확인."""
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.text = sample_html
    mock_response.headers = {"Content-Type": "text/html; charset=utf-8"}
    mock_response.encoding = "utf-8"
    mock_response.raise_for_status = MagicMock()

    with patch("ai_parser.fetcher.web_fetcher._build_session") as mock_build:
        mock_session = MagicMock()
        mock_build.return_value = mock_session
        mock_session.get.return_value = mock_response

        result = fetch("https://example.com")

    assert isinstance(result, FetchResult)
    assert result.url == "https://example.com"
    assert result.status_code == 200


def test_fetch_http_error() -> None:
    """HTTP 오류 응답 시 예외가 발생하는지 확인."""
    with patch("ai_parser.fetcher.web_fetcher._build_session") as mock_build:
        mock_session = MagicMock()
        mock_build.return_value = mock_session
        mock_response = MagicMock()
        mock_response.raise_for_status.side_effect = requests.HTTPError("404")
        mock_session.get.return_value = mock_response

        with pytest.raises(requests.HTTPError):
            fetch("https://example.com/not-found")
