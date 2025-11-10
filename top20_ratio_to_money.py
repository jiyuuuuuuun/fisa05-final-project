# 상위 20% 그룹에 속한 사람들이 실제로 지출한 금액(천 원 단위)의 경계값

import pandas as pd
import os
from dotenv import load_dotenv

# --- 1. 설정 ---
load_dotenv()

BASE_DIR = os.getenv("DATA_PATH")

if BASE_DIR is None:
    print("오류: .env 파일에 DATA_PATH가 설정되지 않았습니다.")
    exit()

# [입력] [수정] 비율 파일 대신 '금액' 원본 파일을 사용합니다.
input_file_path = os.path.join(BASE_DIR, 'wooricard_filtered_1106.parquet')

# [출력] [신규] '금액(Amount)' 기준 상위 20% 경계값 CSV 파일
output_file_path = os.path.join(BASE_DIR, '상위20_실제사용금액_경계값_나누기2_1110.csv') # wooricard_AMOUNT_quantiles_by_AGE_Top20.csv


# --- 2. 분석할 컬럼 및 한글 매핑 ---

# 분석할 중분류(소비) 컬럼
sum_cols = [
    'OPTIC_AM', 'LEISURE_S_AM', 'LEISURE_P_AM', 'SANIT_AM',
    'INSU_AM', 'BOOK_AM', 'HOTEL_AM', 'GOODS_AM', 'TRVL_AM',
    'FUEL_AM', 'GROCERY_AM', 'HOS_AM', 'CLOTH_AM', 'RESTRNT_AM',
    'ACDM_AM', 'MBRSHOP_AM'
]

AM_COLS_KR = {
    'OPTIC_AM': '광학', 'LEISURE_S_AM': '레저(스포츠)',
    'LEISURE_P_AM': '레저(문화)', 'SANIT_AM': '위생', 'INSU_AM': '보험',
    'BOOK_AM': '도서', 'HOTEL_AM': '숙박',
    'GOODS_AM': '상품권', 'TRVL_AM': '여행', 'FUEL_AM': '연료',
    'GROCERY_AM': '식료품', 'HOS_AM': '병원/의료', 'CLOTH_AM': '의류/잡화',
    'RESTRNT_AM': '요식', 'ACDM_AM': '학원/교육', 'MBRSHOP_AM': '회원제'
}

print(f"'{input_file_path}' 파일을 읽어 [연령대별] '금액' 경계값을 계산합니다.")


# --- 3. 연령대별 상위 20% 계산 함수 ---

def calculate_top_20_threshold(series):
    """
    Pandas Series(컬럼)를 받아 0을 제외하고
    상위 20% 경계값(80백분위수)을 계산합니다.
    (이 함수는 비율/금액 모두에 동일하게 적용됩니다)
    """
    # 1. 0인 값(비소비자) 제외
    nonzero_values = series[series > 0]
    
    # 2. 0 제외하고 소비자가 없으면 None (NaN) 반환
    if nonzero_values.empty:
        return None
        
    # 3. 상위 20% 경계값 (80 백분위수) 계산
    return nonzero_values.quantile(0.80)


# --- 4. 실행 ---
try:
    # 1. '금액' 파일 읽기
    df = pd.read_parquet(input_file_path)
    print(f"  > 금액 데이터 로드 완료: {len(df)} 행")

    print("\n--- AGE 그룹별, 중분류별 '금액' 상위 20% 경계값 계산 ---")
    
    # 2. .groupby('AGE')를 사용하여 연령대별로 묶은 뒤,
    #    sum_cols의 각 '금액' 컬럼에 대해 함수 적용(agg)
    df_summary_by_age = df.groupby('AGE')[sum_cols].agg(calculate_top_20_threshold)

    # 3. 가독성을 위해 AGE(인덱스) 오름차순 정렬
    df_summary_by_age.sort_index(inplace=True)
    
    # 4. 가독성을 위해 컬럼명을 한글로 변경
    df_summary_by_age.rename(columns=AM_COLS_KR, inplace=True)

    # 4.5. 계산된 모든 경계값(금액)을 2로 나누기
    print("  > 계산된 경계값을 2로 나누는 중...")
    df_summary_by_age = df_summary_by_age / 2

    # 5. 결과 확인
    print("\n--- 요약 통계 결과 (연령대별 Top 20% '금액' 경계) ---")
    print(df_summary_by_age)
    
    # 6. 새 CSV 파일로 저장 (인덱스=AGE를 포함하여 저장)
    df_summary_by_age.to_csv(output_file_path, index=True, encoding='utf-8-sig')
    
    print(f"\n--- 모든 작업이 완료되었습니다. ---")
    print(f"연령대별 '금액' 요약 통계 파일이 '{output_file_path}'에 저장되었습니다.")

except FileNotFoundError:
    print(f"오류 (FileNotFoundError): '{input_file_path}' 파일을 찾을 수 없습니다.")
except KeyError as e:
    print(f"오류 (KeyError): {e}")
    print("파일에 'AGE' 또는 'sum_cols' 컬럼이 없습니다.")
except Exception as e:
    print(f"예상치 못한 오류 발생: {e}")