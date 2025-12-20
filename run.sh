#!/bin/bash
# 설교 PPT 변환기 실행 스크립트 (Linux/macOS)

echo "설교 PPT 변환기를 시작합니다..."

# 스크립트 디렉토리로 이동
cd "$(dirname "$0")"

# 가상환경이 있으면 활성화
if [ -d ".venv" ]; then
    source .venv/bin/activate
elif [ -d "venv" ]; then
    source venv/bin/activate
fi

# Python 실행
python3 main.py "$@"
