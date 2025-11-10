# MariaDB 파티션 체크 스크립트

MariaDB 데이터베이스의 파티셔닝된 테이블을 분석하고 특정 년도(기본: 2026년) 파티션이 필요한 테이블을 찾는 Python 스크립트입니다.

## 주요 기능

- 파티셔닝된 모든 테이블 자동 탐지
- 파티셔닝 타입 자동 분석 (일자별/주차별/월별/년별)
- 최신 파티션 정보 확인
- **전년도 파티션이 존재하는 테이블 중** 대상 년도 파티션 필요 여부 판단
- 테이블별 상세 정보 및 요약 리포트 제공
- **🆕 파티션 추가 SQL 자동 생성** - 기존 명명 규칙을 따라 대상 년도 파티션을 추가하는 SQL을 자동으로 생성

### 핵심 로직
스크립트는 **전년도(예: 2025년) 파티션이 존재하는 테이블만** 대상으로 합니다:
- ✅ **보고 대상**: 2025년 파티션 있음 + 2026년 파티션 없음/불충분
- ⏭️ **제외 대상**: 2025년 파티션 없음 (오래된 테이블/사용 중지된 테이블)
- ✅ **정상**: 2025년 파티션 있음 + 2026년 파티션 충분

## 빠른 시작 (권장)

### 1. 초기 설정
```bash
./setup.sh
```

### 2. 대화형 실행
```bash
./run.sh
```

대화형 메뉴를 통해 간편하게 실행할 수 있습니다:
- venv 자동 활성화 및 확인
- 스크립트 선택 (47.properties 전용 / 범용)
- 접속 방법 선택 (properties 파일 / 직접 입력)
- 대상 년도 입력
- 실행 전 명령 확인

## 필수 요구사항

```bash
pip install pymysql
```

## 스크립트 종류

### 0. run.sh (대화형 실행 스크립트) ⭐ 권장
대화형 인터페이스로 모든 스크립트를 쉽게 실행할 수 있습니다.

**사용법:**
```bash
./run.sh
```

**특징:**
- venv 자동 확인 및 활성화
- 색상이 있는 사용자 친화적 메뉴
- 입력 유효성 검사
- 실행 전 명령 확인
- properties 파일 자동 탐지

### 1. check_partitions_47.py
47.properties 파일을 직접 사용하는 스크립트

**사용법:**
```bash
python check_partitions_47.py
```

### 2. check_partitions_generic.py
범용 스크립트 - 다양한 접속 방법 지원

**사용법:**

```bash
# 1. properties 파일 사용
python check_partitions_generic.py --properties 47.properties

# 2. 직접 접속 정보 입력
python check_partitions_generic.py \
  --host 192.168.5.47 \
  --port 3306 \
  --database foodnote_prod \
  --user fnrepl \
  --password a0GcV095wZ

# 3. 다른 년도 체크 (예: 2027년)
python check_partitions_generic.py --properties 47.properties --year 2027

# 4. 짧은 옵션 사용
python check_partitions_generic.py -p 47.properties -y 2027

# 5. 도움말
python check_partitions_generic.py --help
```

## 파라미터 설명 (check_partitions_generic.py)

### 접속 정보 (방법 1: properties 파일)
- `--properties`, `-p`: properties 파일 경로

### 접속 정보 (방법 2: 직접 입력)
- `--host`, `-H`: 데이터베이스 호스트
- `--port`, `-P`: 데이터베이스 포트 (기본값: 3306)
- `--database`, `-d`: 데이터베이스 이름
- `--user`, `-u`: 데이터베이스 사용자
- `--password`, `-pw`: 데이터베이스 비밀번호

### 옵션
- `--year`, `-y`: 체크할 대상 년도 (기본값: 2026)

## 출력 예시

```
====================================================================================================
데이터베이스: foodnote_prod
대상 년도: 2026
파티셔닝된 테이블 수: 15
====================================================================================================

[테이블: user_activity_log]
  총 파티션 수: 730
  파티셔닝 타입: DAILY
  최근 파티션 (최대 5개):
    - p20251227 (타입: DAILY, 행수: 15,234)
    - p20251228 (타입: DAILY, 행수: 16,891)
    - p20251229 (타입: DAILY, 행수: 14,567)
    - p20251230 (타입: DAILY, 행수: 17,234)
    - p20251231 (타입: DAILY, 행수: 18,456)
  최신 파티션: p20251231 (2025-12-31)
  2025년 파티션: 있음
  2026년 파티션: 없음
  ⚠️  2026년 파티션 필요! (2025년 파티션 존재, 2026년 파티션 없음)

[테이블: sales_summary]
  총 파티션 수: 36
  파티셔닝 타입: MONTHLY
  최근 파티션 (최대 5개):
    - p202508 (타입: MONTHLY, 행수: 234,567)
    - p202509 (타입: MONTHLY, 행수: 245,678)
    - p202510 (타입: MONTHLY, 행수: 256,789)
    - p202511 (타입: MONTHLY, 행수: 267,890)
    - p202512 (타입: MONTHLY, 행수: 278,901)
  최신 파티션: p202512 (2025-12)
  2025년 파티션: 있음
  2026년 파티션: 없음
  ⚠️  2026년 파티션 필요! (2025년 파티션 존재, 2026년 파티션 없음)

[테이블: old_archived_data]
  총 파티션 수: 365
  파티셔닝 타입: DAILY
  최근 파티션 (최대 5개):
    - p20241227 (타입: DAILY, 행수: 1,234)
    - p20241228 (타입: DAILY, 행수: 1,456)
    - p20241229 (타입: DAILY, 행수: 1,123)
    - p20241230 (타입: DAILY, 행수: 987)
    - p20241231 (타입: DAILY, 행수: 876)
  최신 파티션: p20241231 (2024-12-31)
  2025년 파티션: 없음
  2026년 파티션: 없음
  ℹ️  2025년 파티션 없음 (점검 대상 아님)

====================================================================================================
2026년 파티션이 필요한 테이블 요약 (2025년 파티션 존재 기준)
====================================================================================================

총 2개 테이블에 2026년 파티션 설정 필요:

※ 2025년 파티션이 있고 2026년 파티션이 없거나 불충분한 테이블

[일자별 파티셔닝] (1개)
  - user_activity_log
    최신: p20251231 (최대년도: 2025)
    이유: 2025년 파티션 존재, 2026년 파티션 없음

[월별 파티셔닝] (1개)
  - sales_summary
    최신: p202512 (최대년도: 2025)
    이유: 2025년 파티션 존재, 2026년 파티션 없음

====================================================================================================
```

## 지원하는 파티션 명명 규칙

### 일자별 (DAILY)
- `p20251231` (YYYYMMDD 형식)
- `p2025_12_31` (YYYY_MM_DD 형식)

### 주차별 (WEEKLY)
- `p2025w01` (YYYYwWW 형식)
- `p2025_w01` (YYYY_wWW 형식)

### 월별 (MONTHLY)
- `p202512` (YYYYMM 형식)
- `p2025_12` (YYYY_MM 형식)

### 년별 (YEARLY)
- `p2025` (YYYY 형식)
- `p_2025` (p_YYYY 형식)

## 주의사항

1. 데이터베이스 접속 권한이 필요합니다 (최소한 `INFORMATION_SCHEMA.PARTITIONS` 조회 권한)
2. 파티션 명명 규칙이 위의 형식을 따르지 않으면 정확한 분석이 어려울 수 있습니다
3. 주차별 파티셔닝의 경우 정확한 주차 계산이 복잡하므로 대략적인 판단을 수행합니다

## 🆕 파티션 추가 SQL 자동 생성

스크립트 실행 후 2026년 파티션이 필요한 테이블이 발견되면, 대화형으로 SQL 파일 생성 여부를 물어봅니다.

### 실행 흐름

```
====================================================================================================
2026년 파티션이 필요한 테이블 요약 (2025년 파티션 존재 기준)
====================================================================================================

총 6개 테이블에 2026년 파티션 설정 필요:
...

====================================================================================================
파티션 추가 SQL 생성
====================================================================================================

2026년 파티션 추가 SQL을 생성하시겠습니까? (y/N): y

SQL 파일 생성 중: add_partitions_2026_foodnote_prod_20251107_143022.sql
✓ SQL 파일이 생성되었습니다: add_partitions_2026_foodnote_prod_20251107_143022.sql

주의사항:
  1. 프로덕션 환경에 적용하기 전에 반드시 테스트 환경에서 검증하세요.
  2. ALTER TABLE 작업은 테이블 잠금을 유발할 수 있습니다.
  3. 대용량 테이블의 경우 작업 시간이 오래 걸릴 수 있습니다.
  4. 피크 시간대를 피해서 실행하는 것을 권장합니다.

실행 방법:
  mysql -h 192.168.5.47 -P 3306 -u fnrepl -p foodnote_prod < add_partitions_2026_foodnote_prod_20251107_143022.sql
```

### 생성되는 SQL 예시

**일자별 파티셔닝 테이블 (365일 또는 366일)**
```sql
-- tj_j_web_review_queue 테이블에 2026년 일자별 파티션 추가
ALTER TABLE tj_j_web_review_queue
REORGANIZE PARTITION pmax INTO (
    PARTITION `p20260101` VALUES LESS THAN ('20260102') ENGINE = InnoDB,
    PARTITION `p20260102` VALUES LESS THAN ('20260103') ENGINE = InnoDB,
    PARTITION `p20260103` VALUES LESS THAN ('20260104') ENGINE = InnoDB,
    ...
    PARTITION `p20261231` VALUES LESS THAN ('20270101') ENGINE = InnoDB,
    PARTITION `pmax` VALUES LESS THAN MAXVALUE ENGINE = InnoDB
);
```

**월별 파티셔닝 테이블 (12개월)**
```sql
-- tj_a_sale_d_menu 테이블에 2026년 월별 파티션 추가
ALTER TABLE tj_a_sale_d_menu
REORGANIZE PARTITION pmax INTO (
    PARTITION `p202601` VALUES LESS THAN ('20260201') ENGINE = InnoDB,
    PARTITION `p202602` VALUES LESS THAN ('20260301') ENGINE = InnoDB,
    PARTITION `p202603` VALUES LESS THAN ('20260401') ENGINE = InnoDB,
    ...
    PARTITION `p202612` VALUES LESS THAN ('20270101') ENGINE = InnoDB,
    PARTITION `pmax` VALUES LESS THAN MAXVALUE ENGINE = InnoDB
);
```

**주차별 파티셔닝 테이블 (52-53주)**
```sql
-- tj_weekly_stats 테이블에 2026년 주차별 파티션 추가
ALTER TABLE tj_weekly_stats
REORGANIZE PARTITION pmax INTO (
    PARTITION `p2026w01` VALUES LESS THAN ('20260112') ENGINE = InnoDB,
    PARTITION `p2026w02` VALUES LESS THAN ('20260119') ENGINE = InnoDB,
    ...
    PARTITION `p2026w52` VALUES LESS THAN ('20270104') ENGINE = InnoDB,
    PARTITION `pmax` VALUES LESS THAN MAXVALUE ENGINE = InnoDB
);
```

### pmax 파티션 재구성 방식

모든 테이블에는 마지막에 `pmax` 파티션 (VALUES LESS THAN MAXVALUE)이 존재합니다. 스크립트는 `ADD PARTITION` 대신 `REORGANIZE PARTITION pmax INTO (...)` 방식을 사용하여:

1. 기존 `pmax` 파티션을 여러 개의 구체적인 연도별 파티션으로 분할
2. 마지막에 새로운 `pmax` 파티션을 재생성

이 방식의 장점:
- ✅ 기존 파티션과 충돌하지 않음
- ✅ MAXVALUE 파티션이 항상 마지막에 유지됨
- ✅ 데이터 손실 없이 안전하게 파티션 재구성

### 명명 규칙 자동 감지

스크립트는 기존 파티션의 명명 규칙을 자동으로 감지하여 동일한 형식으로 생성합니다:

| 파티션 타입 | 지원 형식 | 예시 |
|------------|----------|------|
| 일자별 | `pYYYYMMDD` | p20260101 |
|  | `pYYYY_MM_DD` | p2026_01_01 |
| 월별 | `pYYYYMM` | p202601 |
|  | `pYYYY_MM` | p2026_01 |
| 주차별 | `pYYYYwWW` | p2026w01 |
|  | `pYYYY_wWW` | p2026_w01 |

### SQL 실행 방법

```bash
# 1. 생성된 SQL 파일 확인
cat add_partitions_2026_foodnote_prod_20251107_143022.sql

# 2. 테스트 환경에서 먼저 실행 (권장)
mysql -h test-server -P 3306 -u testuser -p test_database < add_partitions_2026_foodnote_prod_20251107_143022.sql

# 3. 프로덕션 환경 실행 (피크 시간 회피)
mysql -h 192.168.5.47 -P 3306 -u fnrepl -p foodnote_prod < add_partitions_2026_foodnote_prod_20251107_143022.sql

# 4. 실행 후 파티션 확인
mysql -h 192.168.5.47 -P 3306 -u fnrepl -p foodnote_prod -e "SELECT PARTITION_NAME FROM INFORMATION_SCHEMA.PARTITIONS WHERE TABLE_NAME='tj_a_sale_d_menu' AND PARTITION_NAME LIKE 'p2026%' ORDER BY PARTITION_NAME;"
```

## 활용 예시

### 정기 점검 (매년 11-12월)
```bash
# 다음 해 파티션 체크 및 SQL 생성
python check_partitions_generic.py -p 47.properties -y 2026
```

### 다중 년도 체크
```bash
# 2026, 2027, 2028년 순차 체크
for year in 2026 2027 2028; do
  echo "=== Checking year $year ==="
  python check_partitions_generic.py -p 47.properties -y $year
done
```

### 여러 데이터베이스 체크
```bash
# 다른 데이터베이스들 체크
python check_partitions_generic.py -H 192.168.5.47 -d foodnote_prod -u fnrepl -pw xxx -y 2026
python check_partitions_generic.py -H 192.168.5.47 -d foodnote_dev -u fnrepl -pw xxx -y 2026
python check_partitions_generic.py -H 192.168.5.47 -d foodnote_test -u fnrepl -pw xxx -y 2026
```

## 라이센스

MIT License
