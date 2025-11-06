import pandas as pd
import altair as alt
import os
from dotenv import load_dotenv

# --- 1. 설정 ---

load_dotenv()

BASE_DIR = os.getenv("DATA_PATH")

if BASE_DIR is None:
    print("오류: .env 파일에 DATA_PATH가 설정되지 않았습니다.")
    exit()

input_file = os.path.join(BASE_DIR, 'wooricard_filtered_1106.parquet')
output_dir = os.path.join(BASE_DIR, 'html_charts')
output_filename = "all_charts_AGE_ONLY_Top10.html"
output_filepath = os.path.join(output_dir, output_filename)


# 분석할 중분류(AM) 컬럼 리스트 (16개)
sum_cols = [
    'OPTIC_AM', 'LEISURE_S_AM', 'LEISURE_P_AM', 'SANIT_AM',
    'INSU_AM', 'BOOK_AM', 'HOTEL_AM', 'GOODS_AM', 'TRVL_AM',
    'FUEL_AM', 'GROCERY_AM', 'HOS_AM', 'CLOTH_AM', 'RESTRNT_AM', 
    'ACDM_AM', 'MBRSHOP_AM'
]

# 차트 제목에 사용할 한글 매핑
AM_COLS_KR = {
    'OPTIC_AM': '광학', 'LEISURE_S_AM': '레저(스포츠)',
    'LEISURE_P_AM': '레저(문화)', 'SANIT_AM': '위생', 'INSU_AM': '보험',
    'BOOK_AM': '도서', 'HOTEL_AM': '숙박',
    'GOODS_AM': '상품권', 'TRVL_AM': '여행', 'FUEL_AM': '연료',
    'GROCERY_AM': '식료품', 'HOS_AM': '병원/의료', 'CLOTH_AM': '의류/잡화',
    'RESTRNT_AM': '요식', 'ACDM_AM': '학원/교육', 'MBRSHOP_AM': '회원제'
}


# --- 2. 분석 함수 (Top 10% 분석) ---

def analyze_top_10(df, col_name, age_val):
    """
    특정 그룹(연령)의 상위 10% (0원 제외)를 분석
    (성별 구분 없이, AGE로만 필터링)
    """
    
    age_str = f"{int(age_val)}대"
    col_kr = AM_COLS_KR.get(col_name, col_name)
    
    print(f"  > [분석] {age_str} - '{col_kr}'")
    
    # 1. 필터링 (AGE로만 필터링)
    df_group = df[df['AGE'] == age_val]
    if df_group.empty:
        print("     > 결과: 이 그룹에 해당하는 데이터 없음.")
        return None

    # 2. 0원 제외
    df_group_nonzero = df_group[df_group[col_name] > 0]
    if df_group_nonzero.empty:
        print(f"     > 결과: {col_kr} 사용액이 0보다 큰 고객 없음.")
        return None
        
    # 3. 상위 10% 계산
    total_nonzero_count = len(df_group_nonzero)
    if total_nonzero_count < 2:
        print(f"     > 결과: 0원 제외 사용자 1명. (통계 제외)")
        return None

    quantile_90 = df_group_nonzero[col_name].quantile(0.90)
    top_10_series = df_group_nonzero[df_group_nonzero[col_name] >= quantile_90][col_name]
    
    if top_10_series.empty or top_10_series.isnull().all():
        print(f"     > 결과: 상위 10% 데이터 추출 실패.")
        return None

    top_10_count = len(top_10_series)

    # 4. 요약 통계 출력
    print(f"     > 0원제외: {total_nonzero_count}명, 상위10%: {top_10_count}명 (기준: {quantile_90:,.0f}천원)")
    
    return top_10_series


# --- 3. HTML 차트 생성 함수 ---

def create_placeholder_chart(col_name, age_val):
    """ 데이터가 없을 때 표시할 빈 차트(Placeholder) 생성 """
    age_str = f"{int(age_val)}대"
    col_kr = AM_COLS_KR.get(col_name, col_name)
    title_str = f"{age_str} - {col_kr}"
    
    source = pd.DataFrame({'x': [0.5], 'y': [0.5], 'text': ['데이터 없음']})
    
    chart = alt.Chart(source).mark_text(
        text='데이터 없음', fontSize=14, align='center', baseline='middle', color='grey'
    ).encode(
        x=alt.X('x', axis=None), y=alt.Y('y', axis=None)
    ).properties(
        width=200, height=150, title=title_str
    )
    return chart

def create_histogram_chart(data_series, col_name, age_val):
    """
    데이터를 받아 차트 '객체'를 반환 (파일로 저장 X)
    """
    
    if data_series is None or data_series.empty:
        return create_placeholder_chart(col_name, age_val)

    age_str = f"{int(age_val)}대"
    col_kr = AM_COLS_KR.get(col_name, col_name)
    title_str = f"{age_str} - {col_kr} (상위 10%)"
    
    plot_df = pd.DataFrame({col_name: data_series})

    try:
        chart = alt.Chart(plot_df).mark_bar().encode(
            x=alt.X(f"{col_name}:Q", bin=alt.Bin(maxbins=20), title="금액 (천원)"),
            y=alt.Y('count()', title="고객 수"),
            tooltip=[
                alt.Tooltip(f"{col_name}:Q", bin=True, title="금액 (천원)"), 
                alt.Tooltip('count()', title="고객 수")
            ]
        ).properties(
            title=title_str,
            width=200,  
            height=150 
        ).interactive()

        return chart

    except Exception as e:
        print(f"  > !! 차트 생성 실패: {title_str} ({e})")
        return create_placeholder_chart(col_name, age_val)


# --- 4. 메인 실행 ---

def main_process_combined_age_only():
    try:
        os.makedirs(output_dir, exist_ok=True)
        print(f"모든 HTML 차트는 다음 폴더에 저장됩니다: {output_dir}")

        print(f"데이터 로드 중: {input_file}")
        
        if not os.path.exists(input_file):
            print(f"오류: '{input_file}'을(를) 찾을 수 없습니다.")
            return

        df = pd.read_parquet(input_file)
        
        age_groups = sorted(df['AGE'].dropna().unique())
        age_groups = [age for age in age_groups if age >= 0]
        
        print(f"분석 대상 연령대: {[int(a) for a in age_groups]}")
        
        print(f"\n======================================")
        print(f" 통합 차트 생성 시작 (연령대 기준 / 상위 10%) ... ")
        print(f"======================================")
        
        all_rows = [] 

        # 중분류(카테고리) 루프 (세로줄)
        for col in sum_cols:
            col_kr = AM_COLS_KR.get(col, col)
            print(f"  > [처리 중] 카테고리: {col_kr}")
            
            charts_in_this_row = [] 

            # 연령대 루프 (가로줄)
            for age in age_groups:
                
                # (1) Top 10 데이터 분석
                top_10_data = analyze_top_10(df, col, age)
                
                # (2) 차트 생성
                chart = create_histogram_chart(top_10_data, col, age)
                
                charts_in_this_row.append(chart)
            
            combined_row = alt.hconcat(*charts_in_this_row)
            all_rows.append(combined_row)
        
        if not all_rows:
            print("생성된 차트가 없습니다.")
            return

        final_chart = alt.vconcat(*all_rows)
        
        # (5) 최종 통합 HTML 파일로 저장
        print(f"  > 최종 통합 HTML 파일 저장 중... {output_filepath}")
        final_chart.save(output_filepath)
        print(f"  > 저장 완료: {output_filepath}")

        print("\n--- 모든 작업이 완료되었습니다. ---")

    except FileNotFoundError:
        print(f"오류: '{input_file}'을 찾을 수 없습니다. 파일 경로를 확인하세요.")
    except ImportError:
        print("오류: 'altair' 라이브러리가 필요합니다. 'pip install altair python-dotenv'를 실행하세요.")
    except Exception as e:
        print(f"데이터 처리 중 예기치 않은 오류가 발생했습니다: {e}")


if __name__ == "__main__":
    main_process_combined_age_only()