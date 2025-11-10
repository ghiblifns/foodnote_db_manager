#!/usr/bin/env python3
"""
MariaDB 파티션 체크 스크립트 (47.properties 사용)
foodnote_prod 데이터베이스의 파티션 상태를 확인하고 2026년 파티션이 필요한 테이블을 찾습니다.
"""

import pymysql
import re
from datetime import datetime
from collections import defaultdict
from partition_sql_generator import generate_all_partitions_sql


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
    # jdbc:mysql://host:port/database?params
    pattern = r'jdbc:mysql://([^:]+):(\d+)/([^?]+)'
    match = re.match(pattern, jdbc_url)
    if match:
        return match.group(1), int(match.group(2)), match.group(3)
    return None, None, None


def analyze_partition_type(partition_name):
    """파티션 이름으로부터 파티셔닝 타입을 추론합니다."""
    # 일자별: p20251231, p2025_12_31 등
    if re.match(r'p\d{8}', partition_name) or re.match(r'p\d{4}_\d{2}_\d{2}', partition_name):
        return 'DAILY'
    # 주차별: p2025w01, p2025_w01 등
    elif re.match(r'p\d{4}w\d{2}', partition_name, re.IGNORECASE) or re.match(r'p\d{4}_w\d{2}', partition_name, re.IGNORECASE):
        return 'WEEKLY'
    # 월별: p202512, p2025_12 등
    elif re.match(r'p\d{6}', partition_name) or re.match(r'p\d{4}_\d{2}', partition_name):
        return 'MONTHLY'
    return 'UNKNOWN'


def extract_partition_date(partition_name, partition_type):
    """파티션 이름으로부터 날짜를 추출합니다."""
    try:
        if partition_type == 'DAILY':
            # p20251231 형식
            if re.match(r'p\d{8}', partition_name):
                date_str = partition_name[1:]
                return datetime.strptime(date_str, '%Y%m%d')
            # p2025_12_31 형식
            elif re.match(r'p\d{4}_\d{2}_\d{2}', partition_name):
                date_str = partition_name[1:].replace('_', '')
                return datetime.strptime(date_str, '%Y%m%d')

        elif partition_type == 'WEEKLY':
            # p2025w01 형식 - 대략적으로 년도와 주차로 계산
            match = re.match(r'p(\d{4})w(\d{2})', partition_name, re.IGNORECASE)
            if not match:
                match = re.match(r'p(\d{4})_w(\d{2})', partition_name, re.IGNORECASE)
            if match:
                year = int(match.group(1))
                week = int(match.group(2))
                # 대략적인 날짜로 변환 (년도 + 주차*7일)
                return datetime(year, 1, 1)  # 주차 정보만 년도로 반환

        elif partition_type == 'MONTHLY':
            # p202512 형식
            if re.match(r'p\d{6}', partition_name):
                date_str = partition_name[1:] + '01'
                return datetime.strptime(date_str, '%Y%m%d')
            # p2025_12 형식
            elif re.match(r'p\d{4}_\d{2}', partition_name):
                date_str = partition_name[1:].replace('_', '') + '01'
                return datetime.strptime(date_str, '%Y%m%d')
    except:
        pass

    return None


def check_partitioned_tables(host, port, database, user, password):
    """파티셔닝된 테이블을 확인하고 2026년 파티션이 필요한 테이블을 찾습니다."""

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
            # 파티셔닝된 테이블과 파티션 정보 조회 (파티션 표현식 포함)
            query = """
                SELECT
                    TABLE_NAME,
                    PARTITION_NAME,
                    PARTITION_DESCRIPTION,
                    TABLE_ROWS,
                    PARTITION_EXPRESSION
                FROM INFORMATION_SCHEMA.PARTITIONS
                WHERE TABLE_SCHEMA = %s
                    AND PARTITION_NAME IS NOT NULL
                ORDER BY TABLE_NAME, PARTITION_NAME
            """
            cursor.execute(query, (database,))
            results = cursor.fetchall()

            # 테이블별로 파티션 정보 그룹화
            table_partitions = defaultdict(list)
            table_partition_expressions = {}  # 테이블별 파티션 표현식 저장
            for row in results:
                table_name, partition_name, partition_desc, table_rows, partition_expr = row
                table_partitions[table_name].append({
                    'name': partition_name,
                    'description': partition_desc,
                    'rows': table_rows
                })
                # 파티션 표현식 저장 (테이블당 하나만 저장)
                if table_name not in table_partition_expressions and partition_expr:
                    table_partition_expressions[table_name] = partition_expr

            print(f"\n{'='*100}")
            print(f"데이터베이스: {database}")
            print(f"파티셔닝된 테이블 수: {len(table_partitions)}")
            print(f"{'='*100}\n")

            needs_2026_partition = []

            for table_name, partitions in sorted(table_partitions.items()):
                print(f"\n[테이블: {table_name}]")
                print(f"  총 파티션 수: {len(partitions)}")

                # 파티션 표현식 확인 (to_days() 사용 여부)
                partition_expr = table_partition_expressions.get(table_name, '')
                uses_to_days = 'to_days' in partition_expr.lower() if partition_expr else False
                print(f"  파티션 표현식: {partition_expr}")
                print(f"  TO_DAYS 사용: {'예' if uses_to_days else '아니오'}")

                # 파티션 타입 분석 및 년도별 파티션 확인
                partition_types = set()
                latest_date = None
                latest_partition = None
                has_2025_partitions = False
                has_2026_partitions = False
                maxvalue_partition_name = None  # MAXVALUE 파티션 이름

                for partition in partitions:
                    # MAXVALUE 파티션 찾기
                    if partition['description'] and 'MAXVALUE' in str(partition['description']).upper():
                        maxvalue_partition_name = partition['name']

                    p_type = analyze_partition_type(partition['name'])
                    partition_types.add(p_type)

                    p_date = extract_partition_date(partition['name'], p_type)
                    if p_date:
                        # 년도별 파티션 존재 여부 체크
                        if p_date.year == 2025:
                            has_2025_partitions = True
                        elif p_date.year == 2026:
                            has_2026_partitions = True

                        if latest_date is None or p_date > latest_date:
                            latest_date = p_date
                            latest_partition = partition

                # 주요 파티션 타입 결정
                main_partition_type = 'UNKNOWN'
                if 'DAILY' in partition_types:
                    main_partition_type = 'DAILY'
                elif 'WEEKLY' in partition_types:
                    main_partition_type = 'WEEKLY'
                elif 'MONTHLY' in partition_types:
                    main_partition_type = 'MONTHLY'

                print(f"  파티셔닝 타입: {main_partition_type}")

                # 최근 5개 파티션 표시
                print(f"  최근 파티션 (최대 5개):")
                for partition in partitions[-5:]:
                    p_type = analyze_partition_type(partition['name'])
                    print(f"    - {partition['name']} (타입: {p_type}, 행수: {partition['rows']:,})")

                # 최신 파티션 정보
                if latest_partition:
                    print(f"  최신 파티션: {latest_partition['name']} ({latest_date.strftime('%Y-%m-%d') if latest_date else 'N/A'})")

                # 년도별 파티션 존재 여부 표시
                print(f"  2025년 파티션: {'있음' if has_2025_partitions else '없음'}")
                print(f"  2026년 파티션: {'있음' if has_2026_partitions else '없음'}")

                # 2026년 파티션 필요 여부 확인
                # 조건: 2025년 파티션이 있고, 2026년 파티션이 없는 경우만 보고
                if has_2025_partitions and not has_2026_partitions:
                    print(f"  ⚠️  2026년 파티션 필요! (2025년 파티션 존재, 2026년 파티션 없음)")
                    if maxvalue_partition_name:
                        print(f"  MAXVALUE 파티션: {maxvalue_partition_name}")
                    needs_2026_partition.append({
                        'table': table_name,
                        'type': main_partition_type,
                        'latest_date': latest_date,
                        'latest_partition': latest_partition['name'],
                        'maxvalue_partition': maxvalue_partition_name,
                        'uses_to_days': uses_to_days
                    })
                elif has_2026_partitions:
                    # 2026년 파티션이 있으면 전체가 커버되는지 확인
                    if latest_date and latest_date.year == 2026:
                        if main_partition_type == 'DAILY' and latest_date < datetime(2026, 12, 31):
                            print(f"  ⚠️  2026년 추가 파티션 필요! (현재: ~{latest_date.strftime('%Y-%m-%d')})")
                            if has_2025_partitions:  # 2025년 파티션이 있는 경우만 보고
                                if maxvalue_partition_name:
                                    print(f"  MAXVALUE 파티션: {maxvalue_partition_name}")
                                needs_2026_partition.append({
                                    'table': table_name,
                                    'type': main_partition_type,
                                    'latest_date': latest_date,
                                    'latest_partition': latest_partition['name'],
                                    'maxvalue_partition': maxvalue_partition_name,
                                    'uses_to_days': uses_to_days
                                })
                        elif main_partition_type == 'MONTHLY' and latest_date < datetime(2026, 12, 1):
                            print(f"  ⚠️  2026년 추가 파티션 필요! (현재: ~{latest_date.strftime('%Y-%m')})")
                            if has_2025_partitions:  # 2025년 파티션이 있는 경우만 보고
                                if maxvalue_partition_name:
                                    print(f"  MAXVALUE 파티션: {maxvalue_partition_name}")
                                needs_2026_partition.append({
                                    'table': table_name,
                                    'type': main_partition_type,
                                    'latest_date': latest_date,
                                    'latest_partition': latest_partition['name'],
                                    'maxvalue_partition': maxvalue_partition_name,
                                    'uses_to_days': uses_to_days
                                })
                        else:
                            print(f"  ✓ 2026년 파티션 충분")
                    else:
                        print(f"  ✓ 2026년 파티션 존재")
                elif not has_2025_partitions:
                    print(f"  ℹ️  2025년 파티션 없음 (점검 대상 아님)")
                else:
                    print(f"  ✓ 2026년 이후 파티션 존재")

            # 요약 정보
            print(f"\n{'='*100}")
            print(f"2026년 파티션이 필요한 테이블 요약 (2025년 파티션 존재 기준)")
            print(f"{'='*100}\n")

            if needs_2026_partition:
                print(f"총 {len(needs_2026_partition)}개 테이블에 2026년 파티션 설정 필요:\n")
                print("※ 2025년 파티션이 있고 2026년 파티션이 없거나 불충분한 테이블\n")

                daily_tables = [t for t in needs_2026_partition if t['type'] == 'DAILY']
                weekly_tables = [t for t in needs_2026_partition if t['type'] == 'WEEKLY']
                monthly_tables = [t for t in needs_2026_partition if t['type'] == 'MONTHLY']

                if daily_tables:
                    print(f"[일자별 파티셔닝] ({len(daily_tables)}개)")
                    for table in daily_tables:
                        print(f"  - {table['table']}")
                        print(f"    최신: {table['latest_partition']} ({table['latest_date'].strftime('%Y-%m-%d')})")
                    print()

                if weekly_tables:
                    print(f"[주차별 파티셔닝] ({len(weekly_tables)}개)")
                    for table in weekly_tables:
                        print(f"  - {table['table']}")
                        print(f"    최신: {table['latest_partition']} ({table['latest_date'].strftime('%Y-%m-%d') if table['latest_date'] else 'N/A'})")
                    print()

                if monthly_tables:
                    print(f"[월별 파티셔닝] ({len(monthly_tables)}개)")
                    for table in monthly_tables:
                        print(f"  - {table['table']}")
                        print(f"    최신: {table['latest_partition']} ({table['latest_date'].strftime('%Y-%m')})")
                    print()
            else:
                print("✓ 2025년 파티션이 있는 모든 테이블의 2026년 파티션이 충분합니다.")

            print(f"{'='*100}\n")

            return needs_2026_partition

    finally:
        connection.close()


def main():
    """메인 함수"""
    properties_file = '47.properties'

    print(f"properties 파일 읽기: {properties_file}")
    props = read_properties(properties_file)

    host, port, database = parse_jdbc_url(props['db.url'])
    user = props['db.user']
    password = props['db.password']

    print(f"접속 정보: {user}@{host}:{port}/{database}\n")

    needs_partition = check_partitioned_tables(host, port, database, user, password)

    # 2026년 파티션이 필요한 테이블이 있으면 SQL 생성 옵션 제공
    if needs_partition:
        print("\n" + "="*100)
        print("파티션 추가 SQL 생성")
        print("="*100 + "\n")

        response = input("2026년 파티션 추가 SQL을 생성하시겠습니까? (y/N): ").strip().lower()

        if response in ['y', 'yes']:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f"add_partitions_2026_{database}_{timestamp}.sql"

            print(f"\nSQL 파일 생성 중: {output_file}")

            try:
                generate_all_partitions_sql(needs_partition, 2026, output_file)
                print(f"✓ SQL 파일이 생성되었습니다: {output_file}")
                print("\n주의사항:")
                print("  1. 프로덕션 환경에 적용하기 전에 반드시 테스트 환경에서 검증하세요.")
                print("  2. ALTER TABLE 작업은 테이블 잠금을 유발할 수 있습니다.")
                print("  3. 대용량 테이블의 경우 작업 시간이 오래 걸릴 수 있습니다.")
                print("  4. 피크 시간대를 피해서 실행하는 것을 권장합니다.")
                print("\n실행 방법:")
                print(f"  mysql -h {host} -P {port} -u {user} -p {database} < {output_file}")
            except Exception as e:
                print(f"✗ SQL 파일 생성 중 오류 발생: {e}")
        else:
            print("SQL 생성을 건너뜁니다.")


if __name__ == '__main__':
    main()
