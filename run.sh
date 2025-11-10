#!/bin/bash

# MariaDB 파티션 체커 대화형 실행 스크립트

set -e

# 색상 정의
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 헤더 출력
print_header() {
    echo ""
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}  MariaDB 파티션 체커${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

# 에러 메시지
print_error() {
    echo -e "${RED}[ERROR] $1${NC}"
}

# 성공 메시지
print_success() {
    echo -e "${GREEN}[SUCCESS] $1${NC}"
}

# 경고 메시지
print_warning() {
    echo -e "${YELLOW}[WARNING] $1${NC}"
}

# 정보 메시지
print_info() {
    echo -e "${BLUE}[INFO] $1${NC}"
}

# venv 확인 및 활성화
check_and_activate_venv() {
    if [ ! -d "venv" ]; then
        print_error "venv 폴더가 존재하지 않습니다."
        echo ""
        read -p "setup.sh를 실행하여 환경을 설정하시겠습니까? (y/N): " answer
        if [ "$answer" = "y" ] || [ "$answer" = "Y" ]; then
            if [ -f "setup.sh" ]; then
                ./setup.sh
            else
                print_error "setup.sh 파일이 존재하지 않습니다."
                exit 1
            fi
        else
            print_error "venv 환경이 필요합니다. setup.sh를 먼저 실행해주세요."
            exit 1
        fi
    fi

    # venv 활성화
    if [ -z "$VIRTUAL_ENV" ]; then
        print_info "venv 활성화 중..."
        source venv/bin/activate
        print_success "venv 활성화 완료"
    else
        print_success "venv 이미 활성화됨: $VIRTUAL_ENV"
    fi
    echo ""
}

# 스크립트 선택
select_script() {
    echo "실행할 스크립트를 선택하세요:"
    echo ""
    echo "  1) check_partitions_47.py (47.properties 파일 사용)"
    echo "  2) check_partitions_generic.py (범용 스크립트)"
    echo "  0) 종료"
    echo ""
    read -p "선택 [1]: " script_choice

    # 기본값 설정
    script_choice=${script_choice:-1}

    echo ""
    echo "$script_choice"
}

# 년도 입력
input_year() {
    local current_year=$(date +%Y)
    local next_year=$((current_year + 1))

    echo "체크할 대상 년도를 입력하세요."
    echo ""
    read -p "년도 [$next_year]: " target_year

    # 기본값 설정
    target_year=${target_year:-$next_year}

    # 년도 유효성 검사
    if ! [[ "$target_year" =~ ^[0-9]{4}$ ]]; then
        print_error "유효하지 않은 년도입니다."
        exit 1
    fi

    echo ""
    echo "$target_year"
}

# properties 파일 선택
select_properties_file() {
    echo "properties 파일을 선택하세요:"
    echo ""

    # properties 파일 찾기
    properties_files=($(find . -maxdepth 1 -name "*.properties" -type f))

    if [ ${#properties_files[@]} -eq 0 ]; then
        print_error "properties 파일을 찾을 수 없습니다."
        return 1
    fi

    for i in "${!properties_files[@]}"; do
        echo "  $((i+1))) ${properties_files[$i]}"
    done
    echo "  0) 직접 입력"
    echo ""

    read -p "선택 [1]: " file_choice
    file_choice=${file_choice:-1}

    echo ""

    if [ "$file_choice" = "0" ]; then
        read -p "properties 파일 경로: " custom_file
        echo "$custom_file"
    else
        index=$((file_choice - 1))
        if [ $index -ge 0 ] && [ $index -lt ${#properties_files[@]} ]; then
            echo "${properties_files[$index]}"
        else
            print_error "잘못된 선택입니다."
            return 1
        fi
    fi
}

# 직접 접속 정보 입력
input_connection_info() {
    echo "데이터베이스 접속 정보를 입력하세요:"
    echo ""

    read -p "호스트 [localhost]: " host
    host=${host:-localhost}

    read -p "포트 [3306]: " port
    port=${port:-3306}

    read -p "데이터베이스명: " database
    if [ -z "$database" ]; then
        print_error "데이터베이스명은 필수입니다."
        exit 1
    fi

    read -p "사용자명: " user
    if [ -z "$user" ]; then
        print_error "사용자명은 필수입니다."
        exit 1
    fi

    read -sp "비밀번호: " password
    echo ""
    if [ -z "$password" ]; then
        print_error "비밀번호는 필수입니다."
        exit 1
    fi

    echo ""
    echo "$host|$port|$database|$user|$password"
}

# 실행 확인 및 실행
confirm_and_run() {
    local command="$1"

    echo -e "${YELLOW}========================================${NC}"
    echo "다음 명령을 실행합니다:"
    echo ""
    echo -e "${GREEN}$command${NC}"
    echo ""
    echo -e "${YELLOW}========================================${NC}"
    echo ""

    read -p "실행하시겠습니까? (Y/n): " confirm
    confirm=${confirm:-Y}

    if [ "$confirm" = "y" ] || [ "$confirm" = "Y" ]; then
        echo ""
        print_info "실행 중..."
        echo ""
        echo "========================================"
        echo ""

        # 명령 실행
        eval "$command"

        echo ""
        echo "========================================"
        echo ""
        print_success "실행 완료!"

        # 결과 확인
        echo ""
        read -p "Enter 키를 눌러 계속..." dummy
    else
        print_warning "실행이 취소되었습니다."
    fi
}

# 메인 함수
main() {
    print_header

    # venv 확인 및 활성화
    check_and_activate_venv

    # 스크립트 선택
    script_choice=$(select_script)

    if [ "$script_choice" = "0" ]; then
        print_info "종료합니다."
        exit 0
    fi

    case $script_choice in
        1)
            # check_partitions_47.py 실행
            if [ ! -f "check_partitions_47.py" ]; then
                print_error "check_partitions_47.py 파일이 존재하지 않습니다."
                exit 1
            fi

            if [ ! -f "47.properties" ]; then
                print_error "47.properties 파일이 존재하지 않습니다."
                exit 1
            fi

            command="python check_partitions_47.py"
            confirm_and_run "$command"
            ;;

        2)
            # check_partitions_generic.py 실행
            if [ ! -f "check_partitions_generic.py" ]; then
                print_error "check_partitions_generic.py 파일이 존재하지 않습니다."
                exit 1
            fi

            # 접속 방법 선택
            echo "접속 방법을 선택하세요:"
            echo ""
            echo "  1) properties 파일 사용"
            echo "  2) 직접 접속 정보 입력"
            echo ""
            read -p "선택 [1]: " connection_method
            connection_method=${connection_method:-1}
            echo ""

            # 년도 입력
            target_year=$(input_year)

            case $connection_method in
                1)
                    # properties 파일 사용
                    properties_file=$(select_properties_file)
                    if [ $? -ne 0 ]; then
                        exit 1
                    fi

                    if [ ! -f "$properties_file" ]; then
                        print_error "파일이 존재하지 않습니다: $properties_file"
                        exit 1
                    fi

                    command="python check_partitions_generic.py --properties \"$properties_file\" --year $target_year"
                    confirm_and_run "$command"
                    ;;

                2)
                    # 직접 입력
                    connection_info=$(input_connection_info)
                    IFS='|' read -r host port database user password <<< "$connection_info"

                    command="python check_partitions_generic.py --host \"$host\" --port $port --database \"$database\" --user \"$user\" --password \"$password\" --year $target_year"
                    confirm_and_run "$command"
                    ;;

                *)
                    print_error "잘못된 선택입니다."
                    exit 1
                    ;;
            esac
            ;;

        *)
            print_error "잘못된 선택입니다."
            exit 1
            ;;
    esac

    echo ""
    print_success "모든 작업이 완료되었습니다."
    echo ""
}

# 스크립트 실행
main
