#!/usr/bin/env bash
# Streamlit 앱 실행 스크립트

set -euo pipefail

# 프로젝트 루트로 이동
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR/.."

# .env 파일 존재 확인
if [ ! -f ".env" ]; then
    echo "[경고] .env 파일이 없습니다. .env.example을 복사하여 설정하세요."
    echo "  cp .env.example .env"
    exit 1
fi

# 기존 Streamlit 프로세스 및 포트 점유 프로세스 종료
PORT="${STREAMLIT_PORT:-8501}"

# streamlit 프로세스 종료
STREAMLIT_PIDS=$(pgrep -f "streamlit run" 2>/dev/null || true)
if [ -n "$STREAMLIT_PIDS" ]; then
    echo "[정보] 기존 Streamlit 프로세스를 종료합니다. (PID: $STREAMLIT_PIDS)"
    echo "$STREAMLIT_PIDS" | xargs kill -9 2>/dev/null || true
fi

# 포트 점유 프로세스 종료
PORT_PIDS=$(lsof -ti :"$PORT" 2>/dev/null || true)
if [ -n "$PORT_PIDS" ]; then
    echo "[정보] 포트 $PORT 를 점유한 프로세스를 종료합니다. (PID: $PORT_PIDS)"
    echo "$PORT_PIDS" | xargs kill -9 2>/dev/null || true
fi

# 가상환경 확인 및 의존성 동기화
if [ ! -d ".venv" ]; then
    echo "[정보] 가상환경을 생성합니다..."
    uv sync
fi

echo "[정보] Streamlit 앱을 시작합니다... (포트: $PORT)"
uv run streamlit run app.py --server.port "$PORT" "$@"
