# 비율로 바꾼 소비내역 이용하여
# 각 나이대별로 
# 각 중분류별로 0인 값을 제외하고 상위20%의 경계값 보기
import pandas as pd
import os
from dotenv import load_dotenv

# --- 1. 설정 ---
load_dotenv()

BASE_DIR = os.getenv("DATA_PATH")

if BASE_DIR is None:
    print("오류: .env 파일에 DATA_PATH가 설정되지 않았습니다.")
    exit()

# 비율이 계산된 파일
input_file_path = os.path.join(BASE_DIR, 'wooricard_ratios_1107.parquet')

# 연령대별 상위 20% 경계값 CSV 파일
output_file_path = os.path.join(BASE_DIR, '상위20_비율_경계값_1110.csv') # wooricard_ratio_quantiles_by_AGE_Top20_1110.csv


# --- 2. 분석할 컬럼 및 한글 매핑 ---

# 비율을 계산할 중분류(소비) 컬럼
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

print(f"'{input_file_path}' 파일을 읽어 [연령대별] 비율 경계값을 계산합니다.")


# --- 3. 연령대별 상위 20% 계산 함수 ---

def calculate_top_20_threshold(series):
    """
    Pandas Series(컬럼)를 받아 0을 제외하고
    상위 20% 경계값(80백분위수)을 계산합니다.
    """
    # 1. 0인 값(비소비자) 제외
    nonzero_ratios = series[series > 0]
    
    # 2. 0 제외하고 소비자가 없으면 None (NaN) 반환
    if nonzero_ratios.empty:
        return None
        
    # 3. 상위 20% 경계값 (80 백분위수) 계산
    return nonzero_ratios.quantile(0.80)


# --- 4. 실행 ---
try:
    # 1. 비율 파일 읽기
    df = pd.read_parquet(input_file_path)
    print(f"  > 데이터 로드 완료: {len(df)} 행")

    print("\n--- AGE 그룹별, 중분류별 상위 20% 경계값 계산 ---")
    
    # 2. .groupby('AGE')를 사용하여 연령대별로 묶은 뒤,
    #    sum_cols의 각 컬럼에 대해 calculate_top_20_threshold 함수를 적용(agg)
    df_summary_by_age = df.groupby('AGE')[sum_cols].agg(calculate_top_20_threshold)

    # 3. 가독성을 위해 AGE(인덱스) 오름차순 정렬
    df_summary_by_age.sort_index(inplace=True)
    
    # 4. 가독성을 위해 컬럼명을 한글로 변경
    df_summary_by_age.rename(columns=AM_COLS_KR, inplace=True)

    # 4.5. 계산된 모든 경계값(중분류)을 2로 나누기: 상위20% 1년치에 대한 데이터라 치고 계산을 했으므로 계산된 값에서 나누기2
    print("  > 계산된 경계값을 2로 나누는 중...")
    df_summary_by_age = df_summary_by_age / 2

    # 5. 결과 확인
    print("\n--- 요약 통계 결과 (연령대별 Top 20% 경계) ---")
    print(df_summary_by_age)
    
    # 6. 새 CSV 파일로 저장 (인덱스=AGE를 포함하여 저장)
    df_summary_by_age.to_csv(output_file_path, index=True, encoding='utf-8-sig')
    
    print(f"\n--- 모든 작업이 완료되었습니다. ---")
    print(f"연령대별 요약 통계 파일이 '{output_file_path}'에 저장되었습니다.")

except FileNotFoundError:
    print(f"오류 (FileNotFoundError): '{input_file_path}' 파일을 찾을 수 없습니다.")
    print("이전 단계의 비율 계산 코드가 정상적으로 실행되었는지 확인해주세요.")
except KeyError as e:
    print(f"오류 (KeyError): {e}")
    print("파일에 'AGE' 또는 'sum_cols' 컬럼이 없습니다.")
except Exception as e:
    print(f"예상치 못한 오류 발생: {e}")