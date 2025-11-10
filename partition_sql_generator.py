#!/usr/bin/env python3
"""
파티션 추가 SQL 생성 모듈
테이블의 파티셔닝 타입과 기존 명명 규칙에 맞춰 파티션 추가 SQL을 생성합니다.
"""

import re
from datetime import datetime, timedelta


def detect_partition_naming_format(partition_name, partition_type):
    """기존 파티션의 명명 규칙을 감지합니다."""
    if partition_type == 'DAILY':
        if re.match(r'p\d{8}$', partition_name):
            return 'pYYYYMMDD'  # p20251231
        elif re.match(r'p\d{4}_\d{2}_\d{2}$', partition_name):
            return 'pYYYY_MM_DD'  # p2025_12_31
    elif partition_type == 'MONTHLY':
        if re.match(r'p\d{6}$', partition_name):
            return 'pYYYYMM'  # p202512
        elif re.match(r'p\d{4}_\d{2}$', partition_name):
            return 'pYYYY_MM'  # p2025_12
    elif partition_type == 'WEEKLY':
        if re.match(r'p\d{4}w\d{2}$', partition_name, re.IGNORECASE):
            return 'pYYYYwWW'  # p2025w01
        elif re.match(r'p\d{4}_w\d{2}$', partition_name, re.IGNORECASE):
            return 'pYYYY_wWW'  # p2025_w01
    return None


def generate_partition_name(naming_format, date_obj, week_num=None):
    """명명 규칙에 따라 파티션 이름을 생성합니다."""
    if naming_format == 'pYYYYMMDD':
        return f"p{date_obj.strftime('%Y%m%d')}"
    elif naming_format == 'pYYYY_MM_DD':
        return f"p{date_obj.strftime('%Y_%m_%d')}"
    elif naming_format == 'pYYYYMM':
        return f"p{date_obj.strftime('%Y%m')}"
    elif naming_format == 'pYYYY_MM':
        return f"p{date_obj.strftime('%Y_%m')}"
    elif naming_format == 'pYYYYwWW':
        return f"p{date_obj.year}w{week_num:02d}"
    elif naming_format == 'pYYYY_wWW':
        return f"p{date_obj.year}_w{week_num:02d}"
    return None


def generate_partition_value(partition_type, date_obj, uses_to_days=False):
    """파티션의 LESS THAN 값을 생성합니다."""
    if partition_type == 'DAILY':
        # 다음 날짜
        next_date = date_obj + timedelta(days=1)
        if uses_to_days:
            return f"TO_DAYS('{next_date.strftime('%Y-%m-%d')}')"
        else:
            return f"'{next_date.strftime('%Y%m%d')}'"
    elif partition_type == 'MONTHLY':
        # 다음 달 1일
        if date_obj.month == 12:
            next_date = datetime(date_obj.year + 1, 1, 1)
        else:
            next_date = datetime(date_obj.year, date_obj.month + 1, 1)
        if uses_to_days:
            return f"TO_DAYS('{next_date.strftime('%Y-%m-%d')}')"
        else:
            return f"'{next_date.strftime('%Y%m%d')}'"
    elif partition_type == 'WEEKLY':
        # 다음 주 월요일
        next_date = date_obj + timedelta(days=7)
        if uses_to_days:
            return f"TO_DAYS('{next_date.strftime('%Y-%m-%d')}')"
        else:
            return f"'{next_date.strftime('%Y%m%d')}'"
    return None


def generate_daily_partitions_sql(table_name, year, naming_format, latest_date=None, maxvalue_partition='pmax', uses_to_days=False):
    """일자별 파티션 추가 SQL을 생성합니다."""
    sql_lines = []
    sql_lines.append(f"-- {table_name} 테이블에 {year}년 일자별 파티션 추가")
    sql_lines.append(f"ALTER TABLE {table_name}")

    partition_sqls = []

    # 시작 날짜 결정: latest_date가 있으면 그 다음날부터, 없으면 1월 1일부터
    if latest_date and latest_date.year < year:
        # 전년도 데이터가 있으면 해당 년도 1월 1일부터
        start_date = datetime(year, 1, 1)
    elif latest_date and latest_date.year == year:
        # 같은 년도 데이터가 있으면 그 다음날부터
        start_date = latest_date + timedelta(days=1)
    else:
        # 정보가 없으면 1월 1일부터
        start_date = datetime(year, 1, 1)

    # 끝 날짜는 해당 년도 12월 31일
    end_date = datetime(year, 12, 31)

    current_date = start_date
    while current_date <= end_date:
        partition_name = generate_partition_name(naming_format, current_date)
        partition_value = generate_partition_value('DAILY', current_date, uses_to_days)

        partition_sqls.append(f"    PARTITION `{partition_name}` VALUES LESS THAN ({partition_value}) ENGINE = InnoDB")

        current_date = current_date + timedelta(days=1)

    if not partition_sqls:
        return f"-- {table_name}: 추가할 파티션이 없습니다.\n"

    sql_lines.append(f"REORGANIZE PARTITION {maxvalue_partition} INTO (")
    sql_lines.append(",\n".join(partition_sqls) + ",")
    sql_lines.append(f"    PARTITION `{maxvalue_partition}` VALUES LESS THAN MAXVALUE ENGINE = InnoDB")
    sql_lines.append(");")
    sql_lines.append("")

    return "\n".join(sql_lines)


def generate_monthly_partitions_sql(table_name, year, naming_format, latest_date=None, maxvalue_partition='pmax', uses_to_days=False):
    """월별 파티션 추가 SQL을 생성합니다."""
    sql_lines = []
    sql_lines.append(f"-- {table_name} 테이블에 {year}년 월별 파티션 추가")
    sql_lines.append(f"ALTER TABLE {table_name}")

    partition_sqls = []

    # 시작 월 결정
    if latest_date and latest_date.year < year:
        # 전년도 데이터가 있으면 1월부터
        start_month = 1
    elif latest_date and latest_date.year == year:
        # 같은 년도 데이터가 있으면 그 다음달부터
        start_month = latest_date.month + 1
    else:
        # 정보가 없으면 1월부터
        start_month = 1

    for month in range(start_month, 13):
        current_date = datetime(year, month, 1)
        partition_name = generate_partition_name(naming_format, current_date)
        partition_value = generate_partition_value('MONTHLY', current_date, uses_to_days)

        partition_sqls.append(f"    PARTITION `{partition_name}` VALUES LESS THAN ({partition_value}) ENGINE = InnoDB")

    if not partition_sqls:
        return f"-- {table_name}: 추가할 파티션이 없습니다.\n"

    sql_lines.append(f"REORGANIZE PARTITION {maxvalue_partition} INTO (")
    sql_lines.append(",\n".join(partition_sqls) + ",")
    sql_lines.append(f"    PARTITION `{maxvalue_partition}` VALUES LESS THAN MAXVALUE ENGINE = InnoDB")
    sql_lines.append(");")
    sql_lines.append("")

    return "\n".join(sql_lines)


def generate_weekly_partitions_sql(table_name, year, naming_format, latest_date=None, maxvalue_partition='pmax', uses_to_days=False):
    """주차별 파티션 추가 SQL을 생성합니다."""
    sql_lines = []
    sql_lines.append(f"-- {table_name} 테이블에 {year}년 주차별 파티션 추가")
    sql_lines.append(f"ALTER TABLE {table_name}")

    partition_sqls = []

    # 연도의 첫 월요일 찾기
    start_date = datetime(year, 1, 1)
    # 첫 번째 월요일로 이동
    days_until_monday = (7 - start_date.weekday()) % 7
    if days_until_monday > 0:
        start_date = start_date + timedelta(days=days_until_monday)

    # latest_date가 있으면 그 다음 주부터 시작
    if latest_date and latest_date.year == year:
        # latest_date 다음 주 월요일 찾기
        days_until_next_monday = (7 - latest_date.weekday()) % 7
        if days_until_next_monday == 0:
            days_until_next_monday = 7
        start_date = latest_date + timedelta(days=days_until_next_monday)

    # 해당 년도의 주차 수 계산 (최대 53주)
    week_num = 1
    current_date = start_date

    while current_date.year == year:
        partition_name = generate_partition_name(naming_format, current_date, week_num)
        partition_value = generate_partition_value('WEEKLY', current_date, uses_to_days)

        partition_sqls.append(f"    PARTITION `{partition_name}` VALUES LESS THAN ({partition_value}) ENGINE = InnoDB")

        current_date = current_date + timedelta(days=7)
        week_num += 1

        # 안전장치: 최대 53주
        if week_num > 53:
            break

    if not partition_sqls:
        return f"-- {table_name}: 추가할 파티션이 없습니다.\n"

    sql_lines.append(f"REORGANIZE PARTITION {maxvalue_partition} INTO (")
    sql_lines.append(",\n".join(partition_sqls) + ",")
    sql_lines.append(f"    PARTITION `{maxvalue_partition}` VALUES LESS THAN MAXVALUE ENGINE = InnoDB")
    sql_lines.append(");")
    sql_lines.append("")

    return "\n".join(sql_lines)


def generate_partition_sql(table_info, year):
    """테이블 정보를 바탕으로 파티션 추가 SQL을 생성합니다."""
    table_name = table_info['table']
    partition_type = table_info['type']
    latest_partition = table_info['latest_partition']
    latest_date = table_info.get('latest_date')  # 최신 파티션 날짜
    maxvalue_partition = table_info.get('maxvalue_partition', 'pmax')  # MAXVALUE 파티션 이름
    uses_to_days = table_info.get('uses_to_days', False)  # TO_DAYS 함수 사용 여부

    # 명명 규칙 감지
    naming_format = detect_partition_naming_format(latest_partition, partition_type)

    if not naming_format:
        return f"-- {table_name}: 파티션 명명 규칙을 감지할 수 없습니다. (최신 파티션: {latest_partition})\n"

    # MAXVALUE 파티션이 없으면 경고
    if not maxvalue_partition:
        return f"-- {table_name}: MAXVALUE 파티션을 찾을 수 없습니다. REORGANIZE 방식을 사용할 수 없습니다.\n"

    # 파티션 타입에 따라 SQL 생성
    if partition_type == 'DAILY':
        return generate_daily_partitions_sql(table_name, year, naming_format, latest_date, maxvalue_partition, uses_to_days)
    elif partition_type == 'MONTHLY':
        return generate_monthly_partitions_sql(table_name, year, naming_format, latest_date, maxvalue_partition, uses_to_days)
    elif partition_type == 'WEEKLY':
        return generate_weekly_partitions_sql(table_name, year, naming_format, latest_date, maxvalue_partition, uses_to_days)
    else:
        return f"-- {table_name}: 지원하지 않는 파티션 타입입니다. ({partition_type})\n"


def generate_all_partitions_sql(tables_list, year, output_file=None):
    """여러 테이블의 파티션 추가 SQL을 생성합니다."""
    sql_content = []

    # 헤더
    sql_content.append("/*")
    sql_content.append(f" * {year}년 파티션 추가 SQL")
    sql_content.append(f" * 생성 일시: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    sql_content.append(f" * 대상 테이블 수: {len(tables_list)}")
    sql_content.append(" *")
    sql_content.append(" * 주의사항:")
    sql_content.append(" * 1. 프로덕션 환경에 적용하기 전에 반드시 테스트 환경에서 검증하세요.")
    sql_content.append(" * 2. ALTER TABLE 작업은 테이블 잠금을 유발할 수 있습니다.")
    sql_content.append(" * 3. 대용량 테이블의 경우 작업 시간이 오래 걸릴 수 있습니다.")
    sql_content.append(" * 4. 피크 시간대를 피해서 실행하는 것을 권장합니다.")
    sql_content.append(" */")
    sql_content.append("")
    sql_content.append("-- 실행 전 현재 파티션 상태 백업 권장")
    sql_content.append("-- SHOW CREATE TABLE table_name;")
    sql_content.append("")
    sql_content.append("-- " + "=" * 100)
    sql_content.append("")

    # 타입별로 그룹화
    daily_tables = [t for t in tables_list if t['type'] == 'DAILY']
    monthly_tables = [t for t in tables_list if t['type'] == 'MONTHLY']
    weekly_tables = [t for t in tables_list if t['type'] == 'WEEKLY']

    # 일자별 파티션
    if daily_tables:
        sql_content.append("-- ============================================")
        sql_content.append("-- 일자별 파티셔닝 테이블")
        sql_content.append("-- ============================================")
        sql_content.append("")
        for table_info in daily_tables:
            sql_content.append(generate_partition_sql(table_info, year))

    # 월별 파티션
    if monthly_tables:
        sql_content.append("-- ============================================")
        sql_content.append("-- 월별 파티셔닝 테이블")
        sql_content.append("-- ============================================")
        sql_content.append("")
        for table_info in monthly_tables:
            sql_content.append(generate_partition_sql(table_info, year))

    # 주차별 파티션
    if weekly_tables:
        sql_content.append("-- ============================================")
        sql_content.append("-- 주차별 파티셔닝 테이블")
        sql_content.append("-- ============================================")
        sql_content.append("")
        for table_info in weekly_tables:
            sql_content.append(generate_partition_sql(table_info, year))

    # 푸터
    sql_content.append("-- " + "=" * 100)
    sql_content.append("-- SQL 생성 완료")
    sql_content.append("")

    full_sql = "\n".join(sql_content)

    # 파일로 저장
    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(full_sql)

    return full_sql


if __name__ == '__main__':
    # 테스트 코드
    test_tables = [
        {
            'table': 'tj_j_web_review_queue',
            'type': 'DAILY',
            'latest_partition': 'p20251231',
            'latest_date': datetime(2025, 12, 31)
        },
        {
            'table': 'tj_a_sale_d_menu',
            'type': 'MONTHLY',
            'latest_partition': 'p202512',
            'latest_date': datetime(2025, 12, 1)
        }
    ]

    sql = generate_all_partitions_sql(test_tables, 2026, 'test_partitions_2026.sql')
    print(sql)
