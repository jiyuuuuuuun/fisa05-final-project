import pandas as pd
import numpy as np
import os
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = os.getenv("DATA_PATH")

if BASE_DIR is None:
    print("오류: .env 파일에 DATA_PATH가 설정되지 않았습니다.")
    exit()

# .env의 DATA_PATH를 사용하도록 경로 수정
INPUT_FILE = os.path.join(BASE_DIR, 'wooricard_selected_1106.parquet')
FINAL_CLEAN_FILE = os.path.join(BASE_DIR, 'wooricard_filtered_AGE_ONLY.parquet')
SUMMARY_TOP_10_CSV_FILE = os.path.join(BASE_DIR, 'summary_stats_top10_AGE_ONLY.csv')

# --- 컬럼 리스트 정의 ---
common_cols = [
    'BAS_YH', 'SEQ', 'AGE', 'SEX_CD', 'MBR_RK', 'LIFE_STAGE', 
    'TOT_USE_AM', 'CRDSL_USE_AM', 'CNF_USE_AM'
]
# 16개 컬럼 리스트
am_cols = [
    'OPTIC_AM', 'LEISURE_S_AM', 'LEISURE_P_AM', 'SANIT_AM',
    'INSU_AM', 'BOOK_AM', 'HOTEL_AM', 'GOODS_AM', 'TRVL_AM',
    'FUEL_AM', 'GROCERY_AM', 'HOS_AM', 'CLOTH_AM', 'RESTRNT_AM', 
    'ACDM_AM', 'MBRSHOP_AM'
]

print("--- 우리카드 '상위 10%' 통계 요약 CSV 생성 시작 (연령대 기준) ---")

try:
    # --- 1단계: 데이터 로드, BAS_YH 필터링, AGE 정제 ---
    print(f"\n[1단계] '{INPUT_FILE}' 로드 및 기본 처리 중...")
    
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(f"원본 파일 '{INPUT_FILE}'을(를) 찾을 수 없습니다.")
        
    df = pd.read_parquet(INPUT_FILE)
    print(f"  > 원본 데이터 shape: {df.shape}")

    # 1-1. BAS_YH 필터링
    filter_conditions = ['2024q2', '2024q4']
    df_filtered = df[df['BAS_YH'].isin(filter_conditions)].copy()
    print(f"  > BAS_YH (q2, q4) 필터링 완료. Shape: {df_filtered.shape}")

    # 1-2. AGE 열 변환 (10단위로 그룹화)
    age_numeric = pd.to_numeric(df_filtered['AGE'].astype(str).str.slice(0, 2), errors='coerce')
    df_filtered['AGE'] = (age_numeric // 10) * 10
    print("  > AGE 10단위 변환 완료.")

    # --- 2단계: 동일 고객(SEQ) 데이터 병합 (q2 + q4) ---
    print("\n[2단계] 동일 고객 (SEQ) 데이터 병합 중...")
    
    # 16개 컬럼에 대해서만 fillna 수행
    df_filtered[am_cols] = df_filtered[am_cols].fillna(0)
    df_filtered = df_filtered.sort_values(by='BAS_YH')

    agg_dict = {}
    for col in am_cols:
        agg_dict[col] = 'sum'
    for col in common_cols:
        if col != 'SEQ':
            agg_dict[col] = 'last' 
    
    df_merged = df_filtered.groupby('SEQ').agg(agg_dict).reset_index()
    print(f"  > 고객 병합 완료. Shape: {df_merged.shape}")

    # --- 3단계: 0원 소비 고객 제거 및 컬럼 순서 정렬 ---
    print("\n[3단계] 0원 소비 고객 제거 및 컬럼 정렬 중...")
    
    df_merged['AM_TOTAL'] = df_merged[am_cols].sum(axis=1) # 16개 컬럼 기준 합계
    df_cleaned = df_merged[df_merged['AM_TOTAL'] != 0].copy()
    df_cleaned = df_cleaned.drop(columns=['AM_TOTAL'])
    print(f"  > 0원 고객 제거 완료. Shape: {df_cleaned.shape}")

    final_column_order = common_cols + am_cols
    # df_cleaned에 존재하는 컬럼만 필터링
    final_column_order_exist = [col for col in final_column_order if col in df_cleaned.columns]
    df_cleaned = df_cleaned[final_column_order_exist]
    
    df_cleaned.to_parquet(FINAL_CLEAN_FILE, index=False)
    print(f"  > 최종 정제 파일 저장 완료: {FINAL_CLEAN_FILE}")


    # --- 4단계: '상위 10%' 통계 요약표 생성 및 CSV 저장 ---
    print("\n[4단계] '상위 10%' 통계 요약표 생성 중 (AGE 기준)...")
    
    # 4-1. 'Long' 형태로 변환
    df_long = df_cleaned.melt(
        id_vars=['SEQ', 'AGE'], 
        value_vars=am_cols, # 16개 컬럼 기준
        var_name='AM_CATEGORY',
        value_name='AMOUNT'
    )
    
    # 4-2. AGE 결측치 처리 및 0원 제외
    df_long['AGE'] = df_long['AGE'].fillna(-1) # -1: '알수없음' 그룹
    df_long_nonzero = df_long[df_long['AMOUNT'] > 0]
    
    # 4-3. 그룹별 통계 계산 (0원제외 인원수, 상위 10% 기준금액)
    
    # .agg()에서 사용할 90% 백분위수 함수 정의
    def q90(x):
        return x.quantile(0.9)

    print("  > 0원 제외 인원수(nonzero_count)와 상위 10% 기준액(top_10_threshold) 계산 중...")
    summary_table = df_long_nonzero.groupby(
        ['AGE', 'AM_CATEGORY']
    )['AMOUNT'].agg(
        nonzero_count='count',          # 0원을 제외한 집계에 사용된 행의 개수
        top_10_threshold_amount=q90     # 상위 10%의 금액 (90% 백분위수)
    ).reset_index()
    
    # 4-4. AGE -1을 다시 NaN으로
    summary_table['AGE'] = summary_table['AGE'].replace(-1, np.nan)
    
    # 4-5. 최종 CSV 저장
    print(f"  > CSV 파일 저장 중: {SUMMARY_TOP_10_CSV_FILE}")
    summary_table.to_csv(SUMMARY_TOP_10_CSV_FILE, index=False, encoding='utf-8-sig')

    print("\n--- 🚀 모든 작업이 성공적으로 완료되었습니다. ---")
    print(f"요청하신 통계 요약 CSV 파일: {SUMMARY_TOP_10_CSV_FILE}")
    print("\n저장된 요약 데이터 샘플 (상위 5개):")
    print(summary_table.head())


except FileNotFoundError as e:
    print(f"\n--- 🚨 파일 오류 ---")
    print(e)
except ImportError as e:
    print(f"\n--- 🚨 라이브러리 오류 ---")
    print(f"{e} 라이브러리가 설치되지 않았습니다.")
    print("터미널에서 'pip install pandas pyarrow python-dotenv'를 실행해주세요.")
except Exception as e:
    print(f"\n--- 🚨 예기치 않은 오류 ---")
    print(e)