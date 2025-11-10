# MariaDB 파티션 관리 도구

MariaDB/MySQL 데이터베이스의 파티셔닝된 테이블을 분석하고, 자동으로 파티션 추가 SQL을 생성하는 도구입니다.

## 목차

1. [개요](#개요)
2. [주요 기능](#주요-기능)
3. [시스템 요구사항](#시스템-요구사항)
4. [설치 및 설정](#설치-및-설정)
5. [사용 방법](#사용-방법)
6. [스크립트 설명](#스크립트-설명)
7. [파티션 명명 규칙](#파티션-명명-규칙)
8. [생성되는 SQL 구조](#생성되는-sql-구조)
9. [문제 해결](#문제-해결)
10. [주의사항](#주의사항)

---

## 개요

이 도구는 다음과 같은 상황에서 사용됩니다:

- 파티셔닝된 테이블이 많아서 수동으로 관리하기 어려운 경우
- 연도가 바뀔 때마다 모든 파티션 테이블에 새로운 파티션을 추가해야 하는 경우
- 각 테이블마다 다른 파티셔닝 규칙(일별/주별/월별)을 사용하는 경우
- 각 테이블마다 다른 파티션 표현식(TO_DAYS 함수, 직접 문자열 비교)을 사용하는 경우

이 도구는 자동으로:
1. 데이터베이스의 모든 파티셔닝 테이블을 스캔
2. 각 테이블의 파티셔닝 타입(일별/주별/월별) 자동 감지
3. 각 테이블의 파티션 명명 규칙 자동 감지
4. 각 테이블의 파티션 표현식 형식 자동 감지
5. 2025년 파티션이 있지만 2026년 파티션이 없는 테이블 식별
6. 각 테이블에 맞는 정확한 형식의 파티션 추가 SQL 자동 생성

---

## 주요 기능

### 1. 자동 파티션 분석
- **파티셔닝 타입 자동 감지**: 파티션 이름 패턴 분석으로 일별/주별/월별 자동 판별
- **명명 규칙 자동 감지**: 다양한 형식 지원
  - 일별: `p20260101`, `p2026_01_01`
  - 월별: `p202601`, `p2026_01`
  - 주별: `p2026w01`, `p2026_w01`
- **파티션 표현식 자동 감지**:
  - `TO_DAYS()` 함수 사용 여부 자동 판별
  - MAXVALUE 파티션 이름 자동 감지 (pmax, p_max, partition_max 등)

### 2. 지능형 필터링
- 2025년 파티션이 있는 테이블만 대상으로 함
- 오래된/사용하지 않는 테이블 자동 제외
- 이미 2026년 파티션이 충분한 테이블 제외

### 3. SQL 자동 생성
- 각 테이블의 기존 구조를 완벽하게 모방
- REORGANIZE PARTITION 방식 사용 (MAXVALUE 파티션 재구성)
- 파티션 값의 순서 보장 (strictly increasing)
- 테이블별 ENGINE 설정 유지

### 4. 사용자 친화적 인터페이스
- 대화형 메뉴 시스템
- 색상 코딩된 출력
- 상세한 진행 상황 표시
- 결과 요약 제공

---

## 시스템 요구사항

- Python 3.6 이상
- MariaDB/MySQL 데이터베이스 접근 권한
- 필수 Python 패키지: pymysql

---

## 설치 및 설정

### 1. 저장소 클론 및 이동

```bash
cd /home/hcji/Github/foodnote_db_manager
```

### 2. 가상 환경 설정 및 의존성 설치

자동 설치 스크립트 사용:

```bash
chmod +x setup.sh
./setup.sh
```

또는 수동 설치:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. 데이터베이스 접속 정보 설정

`47.properties` 파일 생성 (또는 수정):

```properties
db.url=jdbc:mysql://192.168.5.47:3306/foodnote_prod
db.user=your_username
db.password=your_password
```

**보안 주의**: properties 파일에 민감한 정보가 포함되어 있으므로 `.gitignore`에 추가하세요.

---

## 사용 방법

### 방법 1: 대화형 메뉴 사용 (권장)

```bash
chmod +x run.sh
./run.sh
```

메뉴에서 옵션 선택:
1. **47.properties 사용**: 미리 설정된 접속 정보로 실행
2. **Generic 스크립트 사용**: 매개변수를 직접 입력
3. **종료**

### 방법 2: 직접 스크립트 실행

#### 47.properties 사용:

```bash
source venv/bin/activate
python check_partitions_47.py
```

실행 후 프롬프트에서 SQL 생성 여부 선택:
```
2026년 파티션 추가 SQL을 생성하시겠습니까? (y/N): y
```

#### Generic 스크립트 (매개변수 지정):

```bash
python check_partitions_generic.py --properties 47.properties --year 2026
```

또는:

```bash
python check_partitions_generic.py \
  --host 192.168.5.47 \
  --port 3306 \
  --database foodnote_prod \
  --user your_username \
  --password your_password \
  --year 2026
```

### 방법 3: 특정 테이블 파티션 구조 확인

```bash
python check_partition_syntax.py <table_name>
```

예시:
```bash
python check_partition_syntax.py tj_j_web_review_queue
```

---

## 스크립트 설명

### check_partitions_47.py

**용도**: 47.properties 파일을 사용하여 파티션 상태 확인

**주요 기능**:
- properties 파일에서 DB 접속 정보 자동 읽기
- 모든 파티셔닝 테이블 분석
- 2026년 파티션 필요 여부 판별
- 대화형 SQL 생성 옵션 제공

**출력**:
- 테이블별 파티션 상태 상세 정보
- 파티셔닝 타입 (DAILY/WEEKLY/MONTHLY)
- 최신 파티션 정보
- 2025/2026년 파티션 존재 여부
- MAXVALUE 파티션 이름
- TO_DAYS 사용 여부

### check_partitions_generic.py

**용도**: 명령행 매개변수로 유연하게 실행

**매개변수**:
- `--properties`: properties 파일 경로
- `--host`: DB 호스트
- `--port`: DB 포트
- `--database`: 데이터베이스 이름
- `--user`: 사용자명
- `--password`: 비밀번호
- `--year`: 체크할 연도 (기본값: 2026)

**예시**:
```bash
# Properties 파일 사용
python check_partitions_generic.py --properties 47.properties

# 직접 매개변수 지정
python check_partitions_generic.py \
  --host 192.168.5.47 \
  --database foodnote_prod \
  --user admin \
  --password secret \
  --year 2026
```

### partition_sql_generator.py

**용도**: 파티션 추가 SQL 생성 (라이브러리 모듈)

**주요 함수**:

#### `detect_partition_naming_format(partition_name, partition_type)`
파티션 이름에서 명명 규칙 추출
- 반환값: `'pYYYYMMDD'`, `'pYYYY_MM_DD'`, `'pYYYYMM'`, 등

#### `generate_partition_name(naming_format, date_obj, week_num=None)`
명명 규칙에 따라 파티션 이름 생성

#### `generate_partition_value(partition_type, date_obj, uses_to_days=False)`
파티션의 LESS THAN 값 생성
- `uses_to_days=True`: `TO_DAYS('2026-01-02')`
- `uses_to_days=False`: `'20260102'`

#### `generate_all_partitions_sql(tables_list, year, output_file=None)`
여러 테이블의 파티션 추가 SQL을 한 번에 생성

**독립 실행**:
```bash
python partition_sql_generator.py
```
(테스트 데이터로 샘플 SQL 생성)

### check_partition_syntax.py

**용도**: 특정 테이블의 CREATE TABLE 문 확인

**사용법**:
```bash
python check_partition_syntax.py <table_name>
```

**출력**:
- 전체 CREATE TABLE 문
- 파티션 정의 섹션 (PARTITION BY RANGE ...)

**용도**:
- 파티션 표현식 확인
- MAXVALUE 파티션 이름 확인
- SQL 생성 문제 디버깅

### run.sh

**용도**: 대화형 메뉴 시스템

**기능**:
- venv 자동 활성화
- properties 파일 존재 확인
- 색상 코딩된 메뉴
- 입력 유효성 검사
- 오류 처리

### setup.sh

**용도**: 초기 환경 설정 자동화

**수행 작업**:
1. Python 3 설치 확인
2. venv 생성
3. pip 업그레이드
4. 의존성 설치
5. 사용 안내 출력

### clean_generated_sql.sh

**용도**: 생성된 SQL 파일 정리

**사용법**:
```bash
chmod +x clean_generated_sql.sh
./clean_generated_sql.sh
```

**동작**:
- `add_partitions_*.sql` 패턴의 파일 검색
- 사용자 확인 후 삭제

---

## 파티션 명명 규칙

이 도구가 자동으로 감지하는 명명 규칙:

### 일별 파티션 (DAILY)

| 형식 | 예시 | 설명 |
|------|------|------|
| `pYYYYMMDD` | `p20260101` | 날짜를 연속된 숫자로 표현 |
| `pYYYY_MM_DD` | `p2026_01_01` | 언더스코어로 구분 |

### 월별 파티션 (MONTHLY)

| 형식 | 예시 | 설명 |
|------|------|------|
| `pYYYYMM` | `p202601` | 년월을 연속된 숫자로 표현 |
| `pYYYY_MM` | `p2026_01` | 언더스코어로 구분 |

### 주별 파티션 (WEEKLY)

| 형식 | 예시 | 설명 |
|------|------|------|
| `pYYYYwWW` | `p2026w01` | 주차 번호 (w 소문자) |
| `pYYYY_wWW` | `p2026_w01` | 언더스코어로 구분 |

---

## 생성되는 SQL 구조

### 케이스 1: TO_DAYS 함수 사용 테이블

**기존 테이블 정의**:
```sql
PARTITION BY RANGE (to_days(`WRK_DT`))
(
  PARTITION p20251227 VALUES LESS THAN (TO_DAYS('2025-12-28')) ENGINE = InnoDB,
  PARTITION p20251228 VALUES LESS THAN (TO_DAYS('2025-12-29')) ENGINE = InnoDB,
  ...
  PARTITION pmax VALUES LESS THAN MAXVALUE ENGINE = InnoDB
)
```

**생성되는 SQL**:
```sql
-- tj_example_table 테이블에 2026년 일자별 파티션 추가
ALTER TABLE tj_example_table
REORGANIZE PARTITION pmax INTO (
    PARTITION `p20260101` VALUES LESS THAN (TO_DAYS('2026-01-02')) ENGINE = InnoDB,
    PARTITION `p20260102` VALUES LESS THAN (TO_DAYS('2026-01-03')) ENGINE = InnoDB,
    PARTITION `p20260103` VALUES LESS THAN (TO_DAYS('2026-01-04')) ENGINE = InnoDB,
    ...
    PARTITION `p20261231` VALUES LESS THAN (TO_DAYS('2027-01-01')) ENGINE = InnoDB,
    PARTITION `pmax` VALUES LESS THAN MAXVALUE ENGINE = InnoDB
);
```

### 케이스 2: 직접 문자열 비교 테이블

**기존 테이블 정의**:
```sql
PARTITION BY RANGE (`WRK_DT`)
(
  PARTITION p20251227 VALUES LESS THAN ('20251228') ENGINE = InnoDB,
  PARTITION p20251228 VALUES LESS THAN ('20251229') ENGINE = InnoDB,
  ...
  PARTITION pmax VALUES LESS THAN MAXVALUE ENGINE = InnoDB
)
```

**생성되는 SQL**:
```sql
-- tj_example_table 테이블에 2026년 일자별 파티션 추가
ALTER TABLE tj_example_table
REORGANIZE PARTITION pmax INTO (
    PARTITION `p20260101` VALUES LESS THAN ('20260102') ENGINE = InnoDB,
    PARTITION `p20260102` VALUES LESS THAN ('20260103') ENGINE = InnoDB,
    PARTITION `p20260103` VALUES LESS THAN ('20260104') ENGINE = InnoDB,
    ...
    PARTITION `p20261231` VALUES LESS THAN ('20270101') ENGINE = InnoDB,
    PARTITION `pmax` VALUES LESS THAN MAXVALUE ENGINE = InnoDB
);
```

### 케이스 3: 월별 파티션

```sql
-- tj_monthly_table 테이블에 2026년 월별 파티션 추가
ALTER TABLE tj_monthly_table
REORGANIZE PARTITION pmax INTO (
    PARTITION `p202601` VALUES LESS THAN ('20260201') ENGINE = InnoDB,
    PARTITION `p202602` VALUES LESS THAN ('20260301') ENGINE = InnoDB,
    ...
    PARTITION `p202612` VALUES LESS THAN ('20270101') ENGINE = InnoDB,
    PARTITION `pmax` VALUES LESS THAN MAXVALUE ENGINE = InnoDB
);
```

### 케이스 4: 주별 파티션

```sql
-- tj_weekly_table 테이블에 2026년 주차별 파티션 추가
ALTER TABLE tj_weekly_table
REORGANIZE PARTITION pmax INTO (
    PARTITION `p2026w01` VALUES LESS THAN ('20260112') ENGINE = InnoDB,
    PARTITION `p2026w02` VALUES LESS THAN ('20260119') ENGINE = InnoDB,
    ...
    PARTITION `p2026w52` VALUES LESS THAN ('20270105') ENGINE = InnoDB,
    PARTITION `pmax` VALUES LESS THAN MAXVALUE ENGINE = InnoDB
);
```

---

## 문제 해결

### Q1: "ERROR 1064: SQL syntax error"

**원인**: 생성된 SQL이 데이터베이스 버전과 호환되지 않음

**해결책**:
1. `check_partition_syntax.py`로 실제 테이블 구조 확인
2. 파티션 표현식이 올바르게 감지되었는지 확인
3. 필요시 수동으로 SQL 수정

### Q2: "ERROR 1493: VALUES LESS THAN value must be strictly increasing"

**원인**: 파티션 값이 기존 파티션보다 작거나 같음

**해결책**:
- 이미 해결됨: 스크립트가 자동으로 최신 파티션 날짜를 감지하고 그 이후부터 생성
- 만약 발생한다면: 수동으로 `latest_date` 확인 후 SQL 수정

### Q3: "pymysql.err.OperationalError: (2003, 'Can't connect to MySQL server')"

**원인**: 데이터베이스 접속 실패

**해결책**:
1. 네트워크 연결 확인
2. 호스트/포트 정보 확인
3. 방화벽 설정 확인
4. 사용자 권한 확인

### Q4: 특정 테이블의 SQL이 생성되지 않음

**원인**:
- 2025년 파티션이 없는 경우
- 이미 2026년 파티션이 충분한 경우
- MAXVALUE 파티션이 없는 경우

**해결책**:
1. 출력 메시지 확인:
   - "2025년 파티션 없음 (점검 대상 아님)"
   - "2026년 파티션 충분"
2. 필요시 수동으로 해당 테이블 확인

### Q5: "파티션 명명 규칙을 감지할 수 없습니다"

**원인**: 지원하지 않는 명명 규칙 사용

**해결책**:
1. `check_partition_syntax.py`로 실제 파티션 이름 확인
2. `partition_sql_generator.py`의 `detect_partition_naming_format()` 함수에 새 패턴 추가

예시:
```python
def detect_partition_naming_format(partition_name, partition_type):
    if partition_type == 'DAILY':
        # 기존 패턴
        if re.match(r'p\d{8}$', partition_name):
            return 'pYYYYMMDD'
        # 새 패턴 추가
        elif re.match(r'part_\d{8}$', partition_name):
            return 'part_YYYYMMDD'
    # ...
```

### Q6: 생성된 SQL 파일이 너무 큼

**원인**: 일별 파티션의 경우 365개 파티션 생성

**해결책**:
- 정상 동작입니다
- 필요시 SQL 파일을 여러 개로 분할하여 실행
- 또는 월별/주별 파티셔닝 고려

---

## 주의사항

### ⚠️ 프로덕션 환경 적용 전 필수 확인사항

1. **테스트 환경에서 먼저 검증**
   ```bash
   # 테스트 DB에서 먼저 실행
   mysql -h test-host -u user -p test_db < add_partitions_2026_foodnote_prod_20250110_143022.sql
   ```

2. **ALTER TABLE은 테이블 잠금 유발**
   - 대용량 테이블의 경우 수 분~수 시간 소요 가능
   - 해당 시간 동안 테이블 쓰기 차단됨
   - 피크 시간대를 피해서 실행

3. **백업 필수**
   ```bash
   # 테이블 구조 백업
   mysqldump -h host -u user -p --no-data database_name table_name > backup.sql

   # 또는 CREATE TABLE 문 저장
   mysql -h host -u user -p -e "SHOW CREATE TABLE database_name.table_name" > table_backup.sql
   ```

4. **단계별 실행 권장**
   - 한 번에 모든 테이블 실행하지 말고
   - 소규모 테이블부터 시작
   - 각 테이블 실행 후 결과 확인

5. **실행 시간 추정**
   ```sql
   -- 테이블 크기 확인
   SELECT
       table_name,
       ROUND(((data_length + index_length) / 1024 / 1024), 2) AS size_mb
   FROM information_schema.TABLES
   WHERE table_schema = 'foodnote_prod'
       AND table_name = 'your_table_name';
   ```

6. **롤백 계획 수립**
   - 문제 발생 시 원복 방법 준비
   - 백업된 CREATE TABLE 문 보관

### 📋 실행 체크리스트

- [ ] 테스트 환경에서 검증 완료
- [ ] 프로덕션 데이터베이스 백업 완료
- [ ] 영향받는 테이블의 크기 확인
- [ ] 예상 실행 시간 계산
- [ ] 피크 시간대 아님을 확인
- [ ] 애플리케이션 영향도 분석 완료
- [ ] 롤백 계획 수립
- [ ] 모니터링 준비 (slow query log, process list 등)

### 🔍 실행 후 검증

```sql
-- 파티션 추가 확인
SELECT
    PARTITION_NAME,
    PARTITION_DESCRIPTION,
    TABLE_ROWS
FROM INFORMATION_SCHEMA.PARTITIONS
WHERE TABLE_SCHEMA = 'foodnote_prod'
    AND TABLE_NAME = 'your_table_name'
ORDER BY PARTITION_ORDINAL_POSITION DESC
LIMIT 10;

-- MAXVALUE 파티션 존재 확인
SELECT
    PARTITION_NAME,
    PARTITION_DESCRIPTION
FROM INFORMATION_SCHEMA.PARTITIONS
WHERE TABLE_SCHEMA = 'foodnote_prod'
    AND TABLE_NAME = 'your_table_name'
    AND PARTITION_DESCRIPTION = 'MAXVALUE';
```

---

## SQL 실행 방법

### 방법 1: mysql 클라이언트 사용

```bash
mysql -h 192.168.5.47 -P 3306 -u your_user -p foodnote_prod < add_partitions_2026_foodnote_prod_20250110_143022.sql
```

### 방법 2: 대화형 실행

```bash
mysql -h 192.168.5.47 -P 3306 -u your_user -p foodnote_prod

# MySQL 프롬프트에서
source add_partitions_2026_foodnote_prod_20250110_143022.sql
```

### 방법 3: 테이블별로 분할 실행

생성된 SQL 파일을 편집기로 열어서 테이블별로 복사하여 개별 실행:

```sql
-- 첫 번째 테이블만 실행
ALTER TABLE tj_table1
REORGANIZE PARTITION pmax INTO (
    ...
);

-- 결과 확인 후 다음 테이블 실행
ALTER TABLE tj_table2
...
```

---

## 파일 구조

```
foodnote_db_manager/
├── README.md                           # 이 파일
├── README_partition_checker.md         # 상세 기술 문서
├── requirements.txt                    # Python 의존성
├── setup.sh                            # 초기 설정 스크립트
├── run.sh                              # 대화형 실행 스크립트
├── clean_generated_sql.sh              # SQL 파일 정리 스크립트
├── 47.properties                       # DB 접속 정보 (gitignore 권장)
├── check_partitions_47.py              # 메인 체크 스크립트 (47.properties)
├── check_partitions_generic.py         # 범용 체크 스크립트
├── partition_sql_generator.py          # SQL 생성 모듈
├── check_partition_syntax.py           # 테이블 구조 확인 유틸리티
└── add_partitions_2026_*.sql           # 생성된 SQL 파일들 (실행 후 생성)
```

---

## 개발 정보

### 기술 스택
- **언어**: Python 3.6+
- **데이터베이스**: MariaDB/MySQL
- **라이브러리**: pymysql

### 핵심 로직

1. **파티션 타입 감지**:
   ```python
   def analyze_partition_type(partition_name):
       if re.match(r'p\d{8}', partition_name):
           return 'DAILY'
       elif re.match(r'p\d{4}w\d{2}', partition_name, re.IGNORECASE):
           return 'WEEKLY'
       elif re.match(r'p\d{6}', partition_name):
           return 'MONTHLY'
   ```

2. **TO_DAYS 사용 여부 감지**:
   ```python
   partition_expr = table_partition_expressions.get(table_name, '')
   uses_to_days = 'to_days' in partition_expr.lower()
   ```

3. **MAXVALUE 파티션 감지**:
   ```python
   if 'MAXVALUE' in str(partition['description']).upper():
       maxvalue_partition_name = partition['name']
   ```

### 확장 가능성

새로운 파티션 타입 추가:
1. `analyze_partition_type()`: 패턴 추가
2. `detect_partition_naming_format()`: 명명 규칙 추가
3. `generate_partition_value()`: 값 생성 로직 추가
4. `generate_XXX_partitions_sql()`: 새 함수 작성

---

## 라이선스

내부 도구 - 프로젝트 라이선스 정책 준수

---

## 문의 및 지원

- 버그 리포트: 개발팀에 문의
- 기능 요청: 개발팀에 문의

---

## 변경 이력

### 2025-01-10
- 초기 버전 완성
- TO_DAYS 함수 자동 감지 기능 추가
- MAXVALUE 파티션 이름 자동 감지 기능 추가
- REORGANIZE PARTITION 방식으로 변경
- 2025년 파티션 존재 여부 필터링 추가
- 대화형 실행 스크립트 추가
- 포괄적인 문서화 완료
