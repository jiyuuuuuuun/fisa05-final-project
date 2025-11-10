# 개인 중분류 소비금액 비율로 바꿔 나타내기
import pandas as pd
import os
from dotenv import load_dotenv

# --- 1. 설정 ---
load_dotenv()

BASE_DIR = os.getenv("DATA_PATH")

if BASE_DIR is None:
    print("오류: .env 파일에 DATA_PATH가 설정되지 않았습니다.")
    exit()

input_file_path = os.path.join(BASE_DIR, 'wooricard_filtered_1106.parquet')
output_file_path = os.path.join(BASE_DIR, 'wooricard_ratios_1107.parquet')


# --- 2. 컬럼 정의 (비율 계산 대상) ---
# 비율 계산에서 제외할 기본 정보 컬럼
common_cols = [
    'BAS_YH', 'SEQ', 'AGE', 'SEX_CD', 'MBR_RK', 'LIFE_STAGE',
    'TOT_USE_AM', 'CRDSL_USE_AM', 'CNF_USE_AM'
]

# 비율을 계산할 중분류(소비) 컬럼
sum_cols = [
    'OPTIC_AM', 'LEISURE_S_AM', 'LEISURE_P_AM', 'SANIT_AM',
    'INSU_AM', 'BOOK_AM', 'HOTEL_AM', 'GOODS_AM', 'TRVL_AM',
    'FUEL_AM', 'GROCERY_AM', 'HOS_AM', 'CLOTH_AM', 'RESTRNT_AM',
    'ACDM_AM', 'MBRSHOP_AM'
]

print(f"'{input_file_path}' 파일을 읽어 비율을 계산합니다.")


# --- 3. 실행 ---
try:
    # 1. 필터링된 파일 읽기
    df = pd.read_parquet(input_file_path)
    print(f"  > 데이터 로드 완료: {len(df)} 행")

    # 2. 중분류(sum_cols)의 행별 합계 계산
    print("  > 행별 소비 합계(AM_TOTAL) 계산 중...")
    # AM_TOTAL 열을 임시로 생성
    df['AM_TOTAL'] = df[sum_cols].sum(axis=1)

    # 3. 비율 계산
    print("  > 중분류별 소비 비율 계산 중...")
    
    # sum_cols의 각 컬럼을 AM_TOTAL로 나눔
    df_ratios = df[sum_cols].div(df['AM_TOTAL'], axis=0)

    # 4. 기본 정보(common_cols)와 비율(df_ratios) 데이터 합치기
    print("  > 최종 데이터 프레임 생성 중...")
    df_final = pd.concat([df[common_cols], df_ratios], axis=1)


    print("\n--- 비율 계산 결과 (상위 5행) ---")
    print(df_final.head())
    
    df_final.to_parquet(output_file_path, index=False)
    
    print(f"\n--- 모든 작업이 완료되었습니다. ---")
    print(f"비율이 계산된 파일이 '{output_file_path}'에 저장되었습니다.")

except FileNotFoundError:
    print(f"오류 (FileNotFoundError): '{input_file_path}' 파일을 찾을 수 없습니다.")
except KeyError as e:
    print(f"오류 (KeyError): {e}")
    print("파일에 필요한 컬럼이 없습니다. 컬럼 리스트를 확인해주세요.")
except Exception as e:
    print(f"예상치 못한 오류 발생: {e}")