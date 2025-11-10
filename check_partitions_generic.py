#!/usr/bin/env python3
"""
MariaDB 파티션 체크 범용 스크립트
데이터베이스의 파티션 상태를 확인하고 특정 년도 파티션이 필요한 테이블을 찾습니다.

사용법:
  python check_partitions_generic.py --host 192.168.5.47 --port 3306 --database foodnote_prod --user fnrepl --password xxx
  python check_partitions_generic.py --properties 47.properties
  python check_partitions_generic.py --host 192.168.5.47 --database foodnote_prod --user fnrepl --password xxx --year 2027
"""

import pymysql
import re
import argparse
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
    # 년별: p2025, p_2025 등
    elif re.match(r'p_?\d{4}$', partition_name):
        return 'YEARLY'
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
                # 주차 정보만 년도로 반환 (정확한 날짜 계산은 복잡하므로)
                return datetime(year, 1, 1)

        elif partition_type == 'MONTHLY':
            # p202512 형식
            if re.match(r'p\d{6}', partition_name):
                date_str = partition_name[1:] + '01'
                return datetime.strptime(date_str, '%Y%m%d')
            # p2025_12 형식
            elif re.match(r'p\d{4}_\d{2}', partition_name):
                date_str = partition_name[1:].replace('_', '') + '01'
                return datetime.strptime(date_str, '%Y%m%d')

        elif partition_type == 'YEARLY':
            # p2025 또는 p_2025 형식
            match = re.match(r'p_?(\d{4})$', partition_name)
            if match:
                year = int(match.group(1))
                return datetime(year, 1, 1)

    except Exception as e:
        pass

    return None


def extract_year_from_partition(partition_name):
    """파티션 이름에서 년도만 추출합니다."""
    # 년도 패턴 찾기 (4자리 숫자)
    match = re.search(r'(\d{4})', partition_name)
    if match:
        return int(match.group(1))
    return None


def check_partitioned_tables(host, port, database, user, password, target_year=2026):
    """파티셔닝된 테이블을 확인하고 특정 년도 파티션이 필요한 테이블을 찾습니다."""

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
            print(f"대상 년도: {target_year}")
            print(f"파티셔닝된 테이블 수: {len(table_partitions)}")
            print(f"{'='*100}\n")

            needs_target_year_partition = []

            prev_year = target_year - 1  # 전년도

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
                max_year = 0
                has_prev_year_partitions = False  # 전년도 파티션 존재 여부
                has_target_year_partitions = False  # 대상 년도 파티션 존재 여부
                maxvalue_partition_name = None  # MAXVALUE 파티션 이름

                for partition in partitions:
                    # MAXVALUE 파티션 찾기
                    if partition['description'] and 'MAXVALUE' in str(partition['description']).upper():
                        maxvalue_partition_name = partition['name']

                    p_type = analyze_partition_type(partition['name'])
                    partition_types.add(p_type)

                    # 년도 추출
                    year = extract_year_from_partition(partition['name'])
                    if year:
                        max_year = max(max_year, year)
                        # 전년도 및 대상 년도 파티션 존재 여부 체크
                        if year == prev_year:
                            has_prev_year_partitions = True
                        elif year == target_year:
                            has_target_year_partitions = True

                    # 날짜 추출
                    p_date = extract_partition_date(partition['name'], p_type)
                    if p_date:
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
                elif 'YEARLY' in partition_types:
                    main_partition_type = 'YEARLY'

                print(f"  파티셔닝 타입: {main_partition_type}")

                # 최근 5개 파티션 표시
                print(f"  최근 파티션 (최대 5개):")
                for partition in partitions[-5:]:
                    p_type = analyze_partition_type(partition['name'])
                    print(f"    - {partition['name']} (타입: {p_type}, 행수: {partition['rows']:,})")

                # 최신 파티션 정보
                if latest_partition:
                    print(f"  최신 파티션: {latest_partition['name']} ({latest_date.strftime('%Y-%m-%d') if latest_date else 'N/A'})")
                elif partitions:
                    print(f"  최신 파티션: {partitions[-1]['name']}")

                # 최대 년도 정보
                print(f"  최대 파티션 년도: {max_year}")

                # 년도별 파티션 존재 여부 표시
                print(f"  {prev_year}년 파티션: {'있음' if has_prev_year_partitions else '없음'}")
                print(f"  {target_year}년 파티션: {'있음' if has_target_year_partitions else '없음'}")

                # 대상 년도 파티션 필요 여부 확인
                # 조건: 전년도 파티션이 있고, 대상 년도 파티션이 없거나 불충분한 경우만 보고
                needs_partition = False
                reason = ""

                if has_prev_year_partitions and not has_target_year_partitions:
                    needs_partition = True
                    reason = f"{prev_year}년 파티션 존재, {target_year}년 파티션 없음"
                elif has_prev_year_partitions and has_target_year_partitions and max_year == target_year:
                    # 해당 년도의 모든 기간이 커버되는지 확인
                    if latest_date:
                        if main_partition_type == 'DAILY' and latest_date < datetime(target_year, 12, 31):
                            needs_partition = True
                            reason = f"{target_year}년 일부 파티션만 존재 (현재: ~{latest_date.strftime('%Y-%m-%d')})"
                        elif main_partition_type == 'MONTHLY' and latest_date < datetime(target_year, 12, 1):
                            needs_partition = True
                            reason = f"{target_year}년 일부 파티션만 존재 (현재: ~{latest_date.strftime('%Y-%m')})"
                        elif main_partition_type == 'WEEKLY':
                            # 주차는 정확한 계산이 어려우므로 파티션 개수로 판단
                            target_year_partitions = [p for p in partitions if extract_year_from_partition(p['name']) == target_year]
                            if len(target_year_partitions) < 52:
                                needs_partition = True
                                reason = f"{target_year}년 주차 파티션 부족 (현재: {len(target_year_partitions)}개)"

                if needs_partition:
                    print(f"  ⚠️  {target_year}년 파티션 필요! ({reason})")
                    if maxvalue_partition_name:
                        print(f"  MAXVALUE 파티션: {maxvalue_partition_name}")
                    needs_target_year_partition.append({
                        'table': table_name,
                        'type': main_partition_type,
                        'latest_date': latest_date,
                        'latest_partition': latest_partition['name'] if latest_partition else partitions[-1]['name'],
                        'max_year': max_year,
                        'reason': reason,
                        'maxvalue_partition': maxvalue_partition_name,
                        'uses_to_days': uses_to_days
                    })
                elif not has_prev_year_partitions:
                    print(f"  ℹ️  {prev_year}년 파티션 없음 (점검 대상 아님)")
                else:
                    print(f"  ✓ {target_year}년 파티션 충분")

            # 요약 정보
            print(f"\n{'='*100}")
            print(f"{target_year}년 파티션이 필요한 테이블 요약 ({prev_year}년 파티션 존재 기준)")
            print(f"{'='*100}\n")

            if needs_target_year_partition:
                print(f"총 {len(needs_target_year_partition)}개 테이블에 {target_year}년 파티션 설정 필요:\n")
                print(f"※ {prev_year}년 파티션이 있고 {target_year}년 파티션이 없거나 불충분한 테이블\n")

                daily_tables = [t for t in needs_target_year_partition if t['type'] == 'DAILY']
                weekly_tables = [t for t in needs_target_year_partition if t['type'] == 'WEEKLY']
                monthly_tables = [t for t in needs_target_year_partition if t['type'] == 'MONTHLY']
                yearly_tables = [t for t in needs_target_year_partition if t['type'] == 'YEARLY']

                if daily_tables:
                    print(f"[일자별 파티셔닝] ({len(daily_tables)}개)")
                    for table in daily_tables:
                        print(f"  - {table['table']}")
                        print(f"    최신: {table['latest_partition']} (최대년도: {table['max_year']})")
                        print(f"    이유: {table['reason']}")
                    print()

                if weekly_tables:
                    print(f"[주차별 파티셔닝] ({len(weekly_tables)}개)")
                    for table in weekly_tables:
                        print(f"  - {table['table']}")
                        print(f"    최신: {table['latest_partition']} (최대년도: {table['max_year']})")
                        print(f"    이유: {table['reason']}")
                    print()

                if monthly_tables:
                    print(f"[월별 파티셔닝] ({len(monthly_tables)}개)")
                    for table in monthly_tables:
                        print(f"  - {table['table']}")
                        print(f"    최신: {table['latest_partition']} (최대년도: {table['max_year']})")
                        print(f"    이유: {table['reason']}")
                    print()

                if yearly_tables:
                    print(f"[년별 파티셔닝] ({len(yearly_tables)}개)")
                    for table in yearly_tables:
                        print(f"  - {table['table']}")
                        print(f"    최신: {table['latest_partition']} (최대년도: {table['max_year']})")
                        print(f"    이유: {table['reason']}")
                    print()
            else:
                print(f"✓ {prev_year}년 파티션이 있는 모든 테이블의 {target_year}년 파티션이 충분합니다.")

            print(f"{'='*100}\n")

            return needs_target_year_partition

    finally:
        connection.close()


def main():
    """메인 함수"""
    parser = argparse.ArgumentParser(
        description='MariaDB 파티션 체크 범용 스크립트',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
사용 예시:
  # 직접 접속 정보 입력
  %(prog)s --host 192.168.5.47 --port 3306 --database foodnote_prod --user fnrepl --password xxx

  # properties 파일 사용
  %(prog)s --properties 47.properties

  # 2027년 파티션 체크
  %(prog)s --host 192.168.5.47 --database foodnote_prod --user fnrepl --password xxx --year 2027

  # properties 파일 + 특정 년도
  %(prog)s --properties 47.properties --year 2027
        """
    )

    # 접속 방법 1: properties 파일
    parser.add_argument('--properties', '-p', help='properties 파일 경로')

    # 접속 방법 2: 직접 입력
    parser.add_argument('--host', '-H', help='데이터베이스 호스트')
    parser.add_argument('--port', '-P', type=int, default=3306, help='데이터베이스 포트 (기본값: 3306)')
    parser.add_argument('--database', '-d', help='데이터베이스 이름')
    parser.add_argument('--user', '-u', help='데이터베이스 사용자')
    parser.add_argument('--password', '-pw', help='데이터베이스 비밀번호')

    # 옵션
    parser.add_argument('--year', '-y', type=int, default=2026, help='체크할 대상 년도 (기본값: 2026)')

    args = parser.parse_args()

    # 접속 정보 결정
    if args.properties:
        # properties 파일에서 읽기
        print(f"properties 파일 읽기: {args.properties}")
        props = read_properties(args.properties)
        host, port, database = parse_jdbc_url(props['db.url'])
        user = props['db.user']
        password = props['db.password']
    elif args.host and args.database and args.user and args.password:
        # 직접 입력
        host = args.host
        port = args.port
        database = args.database
        user = args.user
        password = args.password
    else:
        parser.error('--properties 또는 --host, --database, --user, --password를 모두 입력해야 합니다.')

    print(f"접속 정보: {user}@{host}:{port}/{database}")
    print(f"대상 년도: {args.year}\n")

    needs_partition = check_partitioned_tables(host, port, database, user, password, args.year)

    # 대상 년도 파티션이 필요한 테이블이 있으면 SQL 생성 옵션 제공
    if needs_partition:
        print("\n" + "="*100)
        print("파티션 추가 SQL 생성")
        print("="*100 + "\n")

        response = input(f"{args.year}년 파티션 추가 SQL을 생성하시겠습니까? (y/N): ").strip().lower()

        if response in ['y', 'yes']:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f"add_partitions_{args.year}_{database}_{timestamp}.sql"

            print(f"\nSQL 파일 생성 중: {output_file}")

            try:
                generate_all_partitions_sql(needs_partition, args.year, output_file)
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
