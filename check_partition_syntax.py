#!/usr/bin/env python3
"""
기존 테이블의 파티션 구조를 확인하는 스크립트
실제 CREATE TABLE 문을 확인하여 파티션 정의 방식을 파악합니다.
"""

import pymysql
import sys


def read_properties(file_path):
    """properties 파일에서 DB 접속 정보를 읽습니다."""
    props = {}
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#') and '=' in line:
                key, value = line.split('=', 1)
                props[key.strip()] = value.strip()
    return props


def parse_jdbc_url(jdbc_url):
    """JDBC URL을 파싱하여 host, port, database를 추출합니다."""
    import re
    pattern = r'jdbc:mysql://([^:]+):(\d+)/([^?]+)'
    match = re.match(pattern, jdbc_url)
    if match:
        return match.group(1), int(match.group(2)), match.group(3)
    return None, None, None


def check_table_partition_syntax(host, port, database, user, password, table_name):
    """테이블의 파티션 정의를 확인합니다."""
    connection = pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        charset='utf8mb4'
    )

    try:
        with connection.cursor() as cursor:
            # SHOW CREATE TABLE로 테이블 정의 확인
            cursor.execute(f"SHOW CREATE TABLE {table_name}")
            result = cursor.fetchone()

            if result:
                create_table_sql = result[1]
                print(f"\n{'='*100}")
                print(f"테이블: {table_name}")
                print(f"{'='*100}\n")
                print(create_table_sql)
                print(f"\n{'='*100}\n")

                # 파티션 정보만 추출
                if "PARTITION BY" in create_table_sql:
                    partition_section = create_table_sql[create_table_sql.find("PARTITION BY"):]
                    print("파티션 정의 섹션:")
                    print("-" * 100)
                    print(partition_section[:1000])  # 처음 1000자만 표시
                    if len(partition_section) > 1000:
                        print("... (생략) ...")
                else:
                    print("이 테이블은 파티셔닝되지 않았습니다.")

    finally:
        connection.close()


def main():
    properties_file = '47.properties'

    if len(sys.argv) < 2:
        print("사용법: python check_partition_syntax.py <table_name>")
        print("예시: python check_partition_syntax.py tj_j_web_review_queue")
        sys.exit(1)

    table_name = sys.argv[1]

    print(f"properties 파일 읽기: {properties_file}")
    props = read_properties(properties_file)

    host, port, database = parse_jdbc_url(props['db.url'])
    user = props['db.user']
    password = props['db.password']

    print(f"접속 정보: {user}@{host}:{port}/{database}")
    print(f"확인할 테이블: {table_name}\n")

    check_table_partition_syntax(host, port, database, user, password, table_name)


if __name__ == '__main__':
    main()
