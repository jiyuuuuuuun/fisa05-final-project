import pandas as pd
import numpy as np
import os
from dotenv import load_dotenv

load_dotenv()
BASE_DIR = os.getenv("DATA_PATH") 

if BASE_DIR is None:
    print("오류: .env 파일에 DATA_PATH가 설정되지 않았습니다.")
    exit()

FINAL_CLEAN_FILE = os.path.join(BASE_DIR, 'wooricard_filtered_AGE_ONLY.parquet')
CORRELATION_CSV_FILE = os.path.join(BASE_DIR, 'category_to_keyword_correlation_LONG_Top3.csv')


# --- 16개 중분류(AM) 컬럼 리스트 ---
am_cols = [
    'OPTIC_AM', 'LEISURE_S_AM', 'LEISURE_P_AM', 'SANIT_AM',
    'INSU_AM', 'BOOK_AM', 'HOTEL_AM', 'GOODS_AM', 'TRVL_AM',
    'FUEL_AM', 'GROCERY_AM', 'HOS_AM', 'CLOTH_AM', 'RESTRNT_AM', 
    'ACDM_AM', 'MBRSHOP_AM'
]

# --- 29개 건강 키워드 매핑 ---
keyword_mapping = {
    # 뇌/정신 건강
    '인지기능/기억력': ['ACDM_AM'], '긴장': ['LEISURE_P_AM', 'HOTEL_AM', 'TRVL_AM'],
    '수면의 질': ['HOS_AM'], '피로': ['HOS_AM', 'LEISURE_S_AM'],
    # 특정 부위
    '치아': ['HOS_AM'], '눈': ['OPTIC_AM', 'HOS_AM'],
    '피부': ['HOS_AM', 'SANIT_AM'], '간': ['HOS_AM'],
    '위': ['HOS_AM', 'GROCERY_AM', 'RESTRNT_AM'],
    '장': ['HOS_AM', 'GROCERY_AM', 'RESTRNT_AM'],
    # 신체/대사
    '체지방': ['GROCERY_AM', 'MBRSHOP_AM', 'ACDM_AM'],
    '칼슘흡수': ['HOS_AM'], '혈당': ['HOS_AM', 'GROCERY_AM'],
    '혈중 중성지방': ['HOS_AM'], '콜레스테롤': ['HOS_AM'],
    '혈압': ['HOS_AM'], '혈행': ['HOS_AM'],
    # 성별/특화
    '갱년기 여성': ['HOS_AM'], '갱년기 남성': ['HOS_AM'],
    '월경 전 불편한 상태': ['HOS_AM', 'SANIT_AM'],
    '전립선': ['HOS_AM'], '배뇨': ['HOS_AM', 'SANIT_AM'],
    '요로': ['HOS_AM', 'SANIT_AM'],
    # 면역/운동
    '면역': ['HOS_AM'], '항산화': [], # 매핑 항목 없음
    '관절': ['HOS_AM', 'LEISURE_S_AM', 'MBRSHOP_AM'],
    '뼈': ['HOS_AM', 'LEISURE_S_AM'],
    '근력': ['LEISURE_S_AM', 'MBRSHOP_AM', 'ACDM_AM'],
    '운동수행능력': ['LEISURE_S_AM', 'MBRSHOP_AM', 'ACDM_AM'],
}

print("--- '실제 금액' - 16개 중분류 상관관계 분석 (Top 3)---")

try:
    # --- 1단계: 정제된 데이터 로드 ---
    print(f"\n[1단계] 정제된 데이터 로드 중...")
    if not os.path.exists(FINAL_CLEAN_FILE):
        raise FileNotFoundError(f"'{FINAL_CLEAN_FILE}' 파일이 없습니다. 이전 통합 스크립트를 먼저 실행해야 합니다.")
        
    df = pd.read_parquet(FINAL_CLEAN_FILE)
    df[am_cols] = df[am_cols].fillna(0)

    # --- 2단계: "최종 키워드 금액" 합산 ---
    print("\n[2단계] 최종 건강 키워드별 '금액' 합산 중...")
    
    keyword_am_cols = [] 
    
    for keyword, mapped_am_cols in keyword_mapping.items():
        keyword_am_col = f"{keyword}_AM"
        keyword_am_cols.append(keyword_am_col)
        
        cols_to_sum = [col for col in mapped_am_cols if col in df.columns]
        
        if cols_to_sum:
            df[keyword_am_col] = df[cols_to_sum].sum(axis=1)
        else:
            df[keyword_am_col] = 0
            
    print(f"  > 2단계 완료: 29개 키워드 금액 컬럼 생성.")


    # --- 3단계: 상관관계 분석 및 'Top 3' CSV 저장 ---
    print("\n[3단계] 상관관계 분석 및 'Top 3' CSV 저장 중...")
    
    # 16개 카테고리(am_cols)와 29개 키워드(keyword_am_cols) 간의 상관관계
    corr_matrix = df[am_cols + keyword_am_cols].corr().fillna(0)
    
    # 카테고리(행) vs 키워드(열) 부분만 추출
    corr_matrix_filtered = corr_matrix.loc[am_cols, keyword_am_cols]
    
    # Top 3 결과를 '세로형'으로 저장할 리스트
    correlation_results_long = []

    # 16개 중분류(카테고리)별로 루프
    for am_category_name in am_cols:
                
        # 해당 카테고리와 키워드 금액 간의 상관관계 Top 3 추출
        top_3_keywords_series = corr_matrix_filtered.loc[am_category_name].nlargest(3)
        
        # Top 3를 '세로형'으로 리스트에 추가
        for keyword_am, correlation in top_3_keywords_series.items():
            correlation_results_long.append({
                'AM_CATEGORY': am_category_name,
                'KEYWORD': keyword_am.replace('_AM', ''),
                'Correlation': correlation
            })

    # 리스트를 DataFrame으로 변환 (총 16 * 3 = 48 행)
    df_final_csv = pd.DataFrame(correlation_results_long)
    
    # CSV 파일로 저장
    df_final_csv.to_csv(CORRELATION_CSV_FILE, index=False, encoding='utf-8-sig')

    print("\n--- 🚀 모든 작업이 성공적으로 완료되었습니다. ---")
    print(f"요청하신 상관관계 (세로형 Top 3) CSV 파일: {CORRELATION_CSV_FILE}")
    print("\n저장된 상관관계 요약 (샘플):")
    # AM_CATEGORY 기준으로 정렬하여 샘플 출력
    print(df_final_csv.sort_values(by=['AM_CATEGORY', 'Correlation'], ascending=[True, False]).head(10))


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