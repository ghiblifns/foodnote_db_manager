#!/bin/bash

# 생성된 SQL 파일 정리 스크립트
# partition_sql_generator.py에서 생성한 SQL 파일들을 정리합니다.

echo "================================"
echo "생성된 SQL 파일 정리"
echo "================================"
echo ""

# add_partitions_로 시작하는 .sql 파일 찾기
sql_files=$(find . -maxdepth 1 -name "add_partitions_*.sql" -type f)

if [ -z "$sql_files" ]; then
    echo "정리할 SQL 파일이 없습니다."
    exit 0
fi

echo "발견된 SQL 파일:"
echo "$sql_files" | while read -r file; do
    echo "  - $file"
done
echo ""

read -p "위 파일들을 삭제하시겠습니까? (y/N): " answer

if [ "$answer" = "y" ] || [ "$answer" = "Y" ]; then
    echo "$sql_files" | while read -r file; do
        rm -f "$file"
        echo "삭제됨: $file"
    done
    echo ""
    echo "✓ 정리 완료"
else
    echo "취소되었습니다."
fi
