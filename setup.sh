#!/bin/bash

# MariaDB 파티션 체커 설정 스크립트
# venv 가상환경을 생성하고 필요한 라이브러리를 설치합니다.

set -e  # 에러 발생시 스크립트 중단

echo "================================"
echo "venv 환경 설정 시작"
echo "================================"
echo ""

# 1. Python 버전 확인
echo "[1/4] Python 버전 확인..."
python3 --version
echo ""

# 2. venv 생성
if [ -d "venv" ]; then
    echo "[2/4] 기존 venv 폴더가 존재합니다."
    read -p "기존 venv를 삭제하고 새로 생성하시겠습니까? (y/N): " answer
    if [ "$answer" = "y" ] || [ "$answer" = "Y" ]; then
        echo "기존 venv 삭제 중..."
        rm -rf venv
        echo "venv 생성 중..."
        python3 -m venv venv
    else
        echo "기존 venv를 유지합니다."
    fi
else
    echo "[2/4] venv 생성 중..."
    python3 -m venv venv
fi
echo ""

# 3. venv 활성화
echo "[3/4] venv 활성화..."
source venv/bin/activate
echo "가상환경 활성화 완료: $(which python)"
echo ""

# 4. 라이브러리 설치
echo "[4/4] 필수 라이브러리 설치 중..."
pip install --upgrade pip
pip install -r requirements.txt
echo ""

# 설치 확인
echo "================================"
echo "설치된 패키지 목록:"
echo "================================"
pip list
echo ""

echo "================================"
echo "설정 완료!"
echo "================================"
echo ""
echo "사용 방법:"
echo "  1. 가상환경 활성화:"
echo "     source venv/bin/activate"
echo ""
echo "  2. 스크립트 실행:"
echo "     python check_partitions_47.py"
echo "     또는"
echo "     python check_partitions_generic.py --properties 47.properties"
echo ""
echo "  3. 가상환경 비활성화:"
echo "     deactivate"
echo ""
