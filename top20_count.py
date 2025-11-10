# 중분류별로 전체 사람수 대비 상위20%에 드는 사람의 수 count
import pandas as pd
import os
from dotenv import load_dotenv

# --- 1. 설정 ---
load_dotenv()

BASE_DIR = os.getenv("DATA_PATH")

if BASE_DIR is None:
    print("오류: .env 파일에 DATA_PATH가 설정되지 않았습니다.")
    exit()

# [입력 1] 비율이 계산된 전체 데이터
input_ratio_file = os.path.join(BASE_DIR, 'wooricard_ratios_1107.parquet')

# [입력 2] 연령대별 상위 20% 경계값 (이전 스크립트에서 생성)
input_threshold_file = os.path.join(BASE_DIR, '상위20_비율_경계값_1110.csv') # wooricard_ratio_quantiles_by_AGE_Top20_1110.csv

# [출력] 연령대별 상위 20% '인원 수' 및 '비율' CSV
output_file_path = os.path.join(BASE_DIR, '상위20_사람수_1110.csv') # wooricard_ratio_counts_by_AGE_Top20_1110.csv


# --- 2. 분석할 컬럼 및 한글 매핑 ---

# 분석할 중분류(AM) 컬럼 리스트 (16개)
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

print(f"'{input_ratio_file}' 및 '{input_threshold_file}' 파일을 읽어 인원 수를 계산합니다.")


# --- 3. 실행 ---
try:
    # 1. [입력 1] 비율 데이터 로드
    df_ratios = pd.read_parquet(input_ratio_file)
    print(f"  > 비율 데이터 로드 완료: {len(df_ratios)} 행")

    # 2. [입력 2] 경계값(Threshold) 데이터 로드
    # (AGE를 인덱스로 불러옴)
    df_thresholds = pd.read_csv(input_threshold_file, index_col='AGE')
    print(f"  > 경계값 데이터 로드 완료.")

    # 3. 분석할 연령대 그룹 추출
    age_groups = sorted(df_ratios['AGE'].unique())
    print(f"  > 분석 대상 연령대: {age_groups}")

    # 4. 결과를 저장할 리스트
    count_results = []

    print("\n--- 연령대별/중분류별 총 소비자 수 및 상위 20% 인원 수 계산 ---")

    # 5. 연령대별 루프
    for age in age_groups:
        
        # 6. 중분류(영어 컬럼명)별 루프
        for col_en in sum_cols:
            
            col_kr = AM_COLS_KR[col_en]
            
            # 7. (1) 0 제외 총 소비자 수 계산
            # 현재 연령대 + 현재 카테고리 비율 > 0 인 사람 필터링
            df_group_nonzero = df_ratios[
                (df_ratios['AGE'] == age) & (df_ratios[col_en] > 0)
            ]
            total_nonzero_count = len(df_group_nonzero)
            
            top20_count = 0
            top20_ratio = None
            
            # (2) 총 소비자가 1명 이상일 때만 상위 20% 계산
            if total_nonzero_count > 0:
                try:
                    # (3) 경계값 파일(df_thresholds)에서 현재 연령/카테고리의 경계값 조회
                    threshold = df_thresholds.loc[age, col_kr]
                    
                    # 경계값이 존재할 때 (NaN이 아닐 때)
                    if pd.notna(threshold):
                        # (4) 0 제외 소비자 중, 경계값(threshold) 이상인 사람 수 계산
                        top20_count = len(df_group_nonzero[df_group_nonzero[col_en] >= threshold])
                        top20_ratio = top20_count / total_nonzero_count
                        
                except KeyError:
                    # df_thresholds에 해당 age/col_kr 조합이 없을 경우
                    print(f"  > 경고: 경계값 파일에서 {age}대 {col_kr} 값을 찾을 수 없습니다.")
                    pass
            
            # 8. 최종 결과 리스트에 추가
            count_results.append({
                '연령대': int(age),
                '중분류': col_kr,
                '총소비자수(0제외)': total_nonzero_count,
                '상위20%_인원수': top20_count,
                '상위20%_비율': top20_ratio
            })

    # 9. 최종 DataFrame 생성
    df_final_counts = pd.DataFrame(count_results)
    
    # 10. 결과 확인
    print("\n--- 최종 인원 수 계산 결과 (상위 10행) ---")
    print(df_final_counts.head(10))
    
    # 11. 새 CSV 파일로 저장
    df_final_counts.to_csv(output_file_path, index=False, encoding='utf-8-sig')
    
    print(f"\n--- 모든 작업이 완료되었습니다. ---")
    print(f"연령대별 인원 수 통계 파일이 '{output_file_path}'에 저장되었습니다.")

except FileNotFoundError as e:
    print(f"오류 (FileNotFoundError): {e}")
    print("오류: 필요한 입력 파일(ratio 또는 threshold)을 찾을 수 없습니다.")
except KeyError as e:
    print(f"오류 (KeyError): {e}")
    print("오류: 파일에 'AGE' 또는 필요한 중분류 컬럼이 없습니다.")
except Exception as e:
    print(f"예상치 못한 오류 발생: {e}")