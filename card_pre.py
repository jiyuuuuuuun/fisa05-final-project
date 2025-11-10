## 중분류 16개만 남기기, nan값은 0으로 처리, 중분류의 모든 값이 0인 행은 제거
## 분기는 2024q2, 2024q4 -> 1년치
## 같은 고객번호 하나로 합치기 + 기본정보가 바뀐다면 최근정보꺼로 사용
## 연령대 20, 30으로 업데이트
import pandas as pd
import os 
import numpy as np  # [추가] AGE 변환을 위해 numpy import
from dotenv import load_dotenv

# --- 1. 설정 ---
load_dotenv()

BASE_DIR = os.getenv("DATA_PATH") 

if BASE_DIR is None:
    print("오류: .env 파일에 DATA_PATH가 설정되지 않았습니다.")
    exit()

input_file_path = os.path.join(BASE_DIR, '카드데이터.parquet')
output_file_path = os.path.join(BASE_DIR, 'wooricard_filtered_1106.parquet')


# --- 2. 남기고 싶은 컬럼 리스트 (기본정보9, 중분류16)---

# 최종 파일 순서 정의
common_cols = [
    'BAS_YH', 'SEQ', 'AGE', 'SEX_CD', 'MBR_RK', 'LIFE_STAGE', 
    'TOT_USE_AM', 'CRDSL_USE_AM', 'CNF_USE_AM'
]
sum_cols = [ # 16개
    'OPTIC_AM', 'LEISURE_S_AM', 'LEISURE_P_AM', 'SANIT_AM',
    'INSU_AM', 'BOOK_AM', 'HOTEL_AM', 'GOODS_AM', 'TRVL_AM',
    'FUEL_AM', 'GROCERY_AM', 'HOS_AM', 'CLOTH_AM', 'RESTRNT_AM', 
    'ACDM_AM', 'MBRSHOP_AM'
]
# 최종 순서
final_column_order = common_cols + sum_cols
print(f"총 {len(final_column_order)}개 컬럼을 선택 및 재배치/집계합니다.")


# 집계를 위한 컬럼 재정의
group_key = 'SEQ'
time_key = 'BAS_YH'

# 'sum' (합계)으로 집계할 소비 컬럼
amount_cols_sum = [
    'TOT_USE_AM', 'CRDSL_USE_AM', 'CNF_USE_AM' # 공통 합계 3개
] + sum_cols # 중분류 16개 = 총 19개

# 'last' (최신값)로 집계할 기본정보 컬럼
info_cols_last = [
    'AGE', 'SEX_CD', 'MBR_RK', 'LIFE_STAGE' # 기본정보 4개
]
info_cols_last.append(time_key) # BAS_YH도 최신값 사용 (총 5개)


# --- 3. 실행 ---
try:
    # 1. 원본 파일 읽기
    print(f"원본 파일 로드 중: {input_file_path}")
    # [최적화] 처음부터 필요한 컬럼(final_column_order)만 읽어옵니다.
    df_original = pd.read_parquet(input_file_path, columns=final_column_order) 
    print(f"  > 원본 데이터: {len(df_original)} 행")

    # 2. 분기(BAS_YH) 필터링
    print("분기(BAS_YH) 필터링 중 (2024q2, 2024q4만 선택)...")
    valid_quarters = ['2024q2', '2024q4']
    df_filtered_quarter = df_original[df_original['BAS_YH'].isin(valid_quarters)]
    print(f"  > 분기 필터링 후: {len(df_filtered_quarter)} 행")
    
    # 3. NaN 값을 0으로 변환
    print("NaN을 0으로 변환 중...")
    df_filled = df_filtered_quarter.fillna(0)

    # 4. 모든 중분류(sum_cols) 값이 0인 행 제거
    print(f"모든 중분류({len(sum_cols)}개) 소비금액이 0인 행을 제거합니다...")
    
    keep_condition = df_filled[sum_cols].sum(axis=1) > 0
    # .copy()를 사용하여 SettingWithCopyWarning 방지
    df_processed = df_filled[keep_condition].copy()
    
    print(f"  > 필터링 전: {len(df_filled)} 행")
    print(f"  > 필터링 후: {len(df_processed)} 행")
    print(f"  > (제거된 행: {len(df_filled) - len(df_processed)} 행)")

    # 4.5. AGE 컬럼 10세 단위로 재범주화
    print("AGE 컬럼을 10세 단위(20-80대) 및 기타(0)로 재범주화합니다...")
    
    # 문자는 NaN -> 0으로 변환됨
    df_processed['AGE'] = pd.to_numeric(df_processed['AGE'], errors='coerce')
    df_processed['AGE'] = df_processed['AGE'].fillna(0).astype(int)
    
    # 20대(20) 이상 90대(90) 미만인 경우 True
    # (원본 데이터의 20, 25, 30, 35 ... 85 등을 포함)
    condition = (df_processed['AGE'] >= 20) & (df_processed['AGE'] < 90)
    
    # True일 때 (20-80대): (AGE // 10) * 10  (예: 25 -> 20, 39 -> 30)
    # False일 때 (10대이하, 90대이상): 0 (기타)
    df_processed['AGE'] = np.where(
        condition, 
        (df_processed['AGE'] // 10) * 10,  # 20, 30, ... 80
        0                                  # 0 (기타)
    )
    
    print(f"  > AGE 고유값 (변환 후): {sorted(df_processed['AGE'].unique())}")


    # 5. [신규] 고객별(SEQ) 데이터 집계
    print(f"\n고객별({group_key}) 데이터 집계 (1년치 합산)...")
    
    # 5-1. 정렬 (최신 정보 'last'를 위해)
    # ('2024q2'가 '2024q4'보다 먼저 오도록)
    print(f"  > 최신 정보 사용을 위해 {time_key} 기준으로 정렬...")
    df_processed.sort_values(by=[group_key, time_key], inplace=True)

    # 5-2. 집계 딕셔너리 생성
    agg_dict = {}
    # (1) 소비 컬럼은 'sum'
    for col in amount_cols_sum:
        agg_dict[col] = 'sum'
    # (2) 기본정보 컬럼은 'last'
    for col in info_cols_last:
        agg_dict[col] = 'last'
    
    # 5-3. Groupby 및 집계 실행
    print("  > Groupby 및 집계(sum, last) 실행...")
    df_agg = df_processed.groupby(group_key).agg(agg_dict).reset_index()
    
    print(f"  > 집계 완료. 최종 {len(df_agg)} 행 (고유 고객 수)")

    # 6. [신규] 최종 컬럼 순서 재배치
    # 사용자가 요청한 final_column_order 순서로 정렬
    df_final = df_agg[final_column_order]

    # 7. 새 Parquet 파일로 저장
    print(f"\n결과를 새 파일로 저장 중: {output_file_path}")
    df_final.to_parquet(output_file_path, index=False)
    
    print("\n--- 모든 작업이 완료되었습니다. ---")
    print(f"'{output_file_path}' 파일이 성공적으로 생성되었습니다.")

except FileNotFoundError:
    print(f"오류 (FileNotFoundError): '{input_file_path}' 원본 파일을 찾을 수 없습니다.")
except KeyError as e:
    print(f"오류 (KeyError): {e}")
    print("원본 파일에 필요한 컬럼이 없습니다. 컬럼 리스트(BAS_YH 포함)를 확인해주세요.")
except Exception as e:
    print(f"예상치 못한 오류 발생: {e}")