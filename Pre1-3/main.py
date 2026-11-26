import time
import json


# 1. MAC 연산 함수
def mac(pattern, filter_matrix):
    score = 0

    for i in range(len(pattern)):
        for j in range(len(pattern[i])):
            score += pattern[i][j] * filter_matrix[i][j]

    return float(score)


# 2. 라벨 정규화 함수
def normalize_label(label):
    label = label.strip().lower()

    if label == "+" or label == "cross":
        return "Cross"
    elif label == "x":
        return "X"

    # 알 수 없는 라벨은 None으로 돌려준다.
    # UNDECIDED로 돌려주면 동점 판정(UNDECIDED)과 같아져 PASS가 될 수 있다.
    return None


# 3. 모드 선택 함수
def select_mode():
    print("\n=== Mini NPU 시뮬레이터 ===")
    print("1. 직접 입력 모드")
    print("2. JSON 파일 모드")

    return input("실행할 모드를 선택하세요: ")


# 4. 3x3 배열 입력 함수
def input_matrix(title):
    print(f"\n{title} 입력 (3줄, 한 줄에 숫자 3개를 공백으로 구분)")

    matrix = []

    for i in range(3):
        while True:
            row = input(f"{i + 1}번째 줄 입력: ")

            try:
                numbers = [float(value) for value in row.split()]

                if len(numbers) != 3:
                    print("입력 형식 오류: 각 줄에 3개의 숫자를 공백으로 구분해 입력하세요.")
                    continue

                matrix.append(numbers)
                break

            except ValueError:
                print("입력 형식 오류: 숫자로 바꿀 수 없는 값이 있습니다. 다시 입력하세요.")

    return matrix


# 4-1. 저장된 배열 출력 함수 (저장 확인용)
def print_matrix(title, matrix):
    print(f"[{title}]")

    for row in matrix:
        print("  " + " ".join(str(value) for value in row))


# 5. 점수 비교 함수
def compare_scores(score_a, score_b):
    epsilon = 1e-9

    if abs(score_a - score_b) < epsilon:
        return "UNDECIDED"
    elif score_a > score_b:
        return "A"
    else:
        return "B"


# 6. 모드1 실행 함수
def run_mode1():
    # 1) 필터 A, B 입력
    filter_a = input_matrix("필터 A")
    filter_b = input_matrix("필터 B")

    # 2) 저장 확인
    print("\n=== 필터 저장 확인 ===")
    print_matrix("필터 A", filter_a)
    print_matrix("필터 B", filter_b)

    # 3) 패턴 입력
    pattern = input_matrix("패턴")

    # 4) MAC 연산 (10회 반복 평균 시간, 입력·출력은 측정에서 제외)
    repeat = 10
    start_time = time.perf_counter()

    for _ in range(repeat):
        score_a = mac(pattern, filter_a)
        score_b = mac(pattern, filter_b)

    end_time = time.perf_counter()

    elapsed_time = (end_time - start_time) / repeat * 1000

    # 5) 결과 판정
    result = compare_scores(score_a, score_b)

    print("\n=== 모드1 판정 결과 ===")
    print("A 점수:", score_a)
    print("B 점수:", score_b)
    print(f"연산 시간(평균/{repeat}회): {elapsed_time:.6f} ms")

    if result == "UNDECIDED":
        print("판정 결과: 판정 불가 (|A-B| < 1e-9)")
    else:
        print("판정 결과:", result)

    # 6) 성능 분석 (3x3)
    print("\n=== 성능 분석 결과 (3x3) ===")
    print("크기\t평균 시간(ms)\t연산 횟수(N²)")
    average_time = measure_performance(pattern)
    print(f"3x3\t{average_time:.6f}\t9")


# 7. JSON 파일 불러오기
def load_data():
    try:
        with open("data.json", "r", encoding="utf-8") as file:
            data = json.load(file)

        print("\n=== JSON 파일 로드 결과 ===")
        print("최상위 키:", list(data.keys()))
        print("필터 키:", list(data["filters"].keys()))
        print("패턴 키:", list(data["patterns"].keys()))

        return data

    except FileNotFoundError:
        print("오류: data.json 파일을 찾을 수 없습니다.")
        return None
    except json.JSONDecodeError:
        print("오류: JSON 파일 형식이 올바르지 않습니다.")
        return None


# 8. JSON 필터 라벨 정규화
def normalize_filters(data):
    normalized_filters = {}

    for size, labels in data["filters"].items():
        normalized_filters[size] = {}

        for label, matrix in labels.items():
            standard_label = normalize_label(label)

            # 표준 라벨로 바꿀 수 없는 필터는 저장하지 않는다.
            if standard_label is not None:
                normalized_filters[size][standard_label] = matrix

    return normalized_filters


# 9. 패턴에 맞는 필터 선택
def get_filter_size(pattern_key):
    parts = pattern_key.split("_")

    # size_{N}_{idx} 형태가 아니면 필터를 찾을 수 없다.
    if len(parts) != 3 or parts[0] != "size" or not parts[1].isdigit():
        return None

    return f"size_{parts[1]}"

# 10. 패턴과 필터 크기 검사
def validate_pattern(pattern, filter_matrix):
    pattern_size = len(pattern)
    filter_size = len(filter_matrix)

    if pattern_size != filter_size:
        return False

    for row in pattern:
        if len(row) != pattern_size:
            return False

    for row in filter_matrix:
        if len(row) != filter_size:
            return False

    return True
    

# 11. 패턴별 점수 계산
def evaluate_pattern(pattern, filters):
    cross_score = mac(pattern, filters["Cross"])
    x_score = mac(pattern, filters["X"])

    result = compare_scores(cross_score, x_score)

    # 모드 2에서는 A/B 대신 Cross/X 사용
    if result == "A":
        result = "Cross"
    elif result == "B":
        result = "X"

    return cross_score, x_score, result


# 12. 성능 분석 함수
def measure_performance(matrix, repeat=10):
    start = time.perf_counter()

    for _ in range(repeat):
        mac(matrix, matrix)

    end = time.perf_counter()

    average_time = (end - start) / repeat * 1000

    return average_time


# 13. 프로그램 시작
def main():
    selected_mode = select_mode()

    if selected_mode == "1":
        run_mode1()

    elif selected_mode == "2":
        data = load_data()

        if data is not None:
            filters = normalize_filters(data)

            print("\n=== 패턴 크기 검사 결과 ===")

            total_count = 0
            pass_count = 0
            fail_count = 0
            fail_cases = []

            for pattern_key, pattern_data in data["patterns"].items():
                filter_size = get_filter_size(pattern_key)
                pattern = pattern_data["input"]
                expected = normalize_label(pattern_data["expected"])

                if expected is None:
                    status = "FAIL"
                    reason = "정답 라벨을 표준 라벨(Cross/X)로 바꿀 수 없습니다."
                    cross_score = "-"
                    x_score = "-"
                    result = "-"

                elif (
                    filter_size not in filters
                    or "Cross" not in filters[filter_size]
                    or "X" not in filters[filter_size]
                ):
                    status = "FAIL"
                    reason = "필터를 찾을 수 없습니다."
                    cross_score = "-"
                    x_score = "-"
                    result = "UNDECIDED"

                else:
                    filter_data = filters[filter_size]

                    if not validate_pattern(pattern, filter_data["Cross"]):
                        status = "FAIL"
                        reason = "패턴과 필터 크기가 다릅니다."
                        cross_score = "-"
                        x_score = "-"
                        result = "UNDECIDED"

                    else:
                        cross_score, x_score, result = evaluate_pattern(
                            pattern, filter_data
                        )

                        if result == "UNDECIDED":
                            status = "FAIL"
                            reason = "동점으로 판정할 수 없습니다."
                        elif result == expected:
                            status = "PASS"
                            reason = "정답과 일치합니다."
                        else:
                            status = "FAIL"
                            reason = "정답과 판정 결과가 다릅니다."

                total_count += 1

                if status == "PASS":
                    pass_count += 1
                else:
                    fail_count += 1
                    fail_cases.append((pattern_key, reason))

                print(f"\n[{pattern_key}]")
                print(f"Cross 점수: {cross_score}")
                print(f"X 점수: {x_score}")
                print(f"실제 판정: {result}")
                if expected is None:
                    print(f"기대 정답: {pattern_data['expected']} (알 수 없는 라벨)")
                else:
                    print(f"기대 정답: {expected}")
                print(f"결과: {status} - {reason}")

            print("\n=== 전체 테스트 결과 요약 ===")
            print(f"전체 테스트: {total_count}개")
            print(f"PASS: {pass_count}개")
            print(f"FAIL: {fail_count}개")

            if fail_cases:
                print("\n=== 실패 패턴 및 사유 ===")
                for pattern_key, reason in fail_cases:
                    print(f"{pattern_key}: {reason}")


            print("\n=== 성능 분석 결과 ===")

            test_matrices = {
                3: [[1, 0, 1], [0, 1, 0], [1, 0, 1]],
                5: filters["size_5"]["Cross"],
                13: filters["size_13"]["Cross"],
                25: filters["size_25"]["Cross"]
            }

            print("크기\t평균 시간(ms)\t연산 횟수(N²)")

            for size, matrix in test_matrices.items():
                average_time = measure_performance(matrix)
                operation_count = size * size

                print(
                    f"{size}x{size}\t"
                    f"{average_time:.6f}\t"
                    f"{operation_count}"
                )

    else:
        print("잘못된 메뉴 선택입니다.")


if __name__ == "__main__":
    main()