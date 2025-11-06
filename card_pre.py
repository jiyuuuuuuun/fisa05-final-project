import pandas as pd
import os 
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.getenv("DATA_PATH") 

if BASE_DIR is None:
    print("오류: .env 파일에 DATA_PATH가 설정되지 않았습니다.")
    exit()

input_file = os.path.join(BASE_DIR, 'wooricard_filtered_1106.parquet')
output_file = os.path.join(BASE_DIR, 'wooricard_filtered_1106.parquet')


# 1. 재배치할 순서대로 컬럼 리스트 정의
common_cols = [
    'BAS_YH', 'SEQ', 'AGE', 'SEX_CD', 'MBR_RK', 'LIFE_STAGE', 
    'TOT_USE_AM', 'CRDSL_USE_AM', 'CNF_USE_AM'
]

sum_cols = [
    'OPTIC_AM', 'LEISURE_S_AM', 'LEISURE_P_AM', 'SANIT_AM',
    'INSU_AM', 'BOOK_AM', 'HOTEL_AM', 'GOODS_AM', 'TRVL_AM',
    'FUEL_AM', 'GROCERY_AM', 'HOS_AM', 'CLOTH_AM', 'RESTRNT_AM', 
    'ACDM_AM', 'MBRSHOP_AM'
]

# 두 리스트를 합쳐 최종 순서 정의
new_column_order = common_cols + sum_cols

try:
    df = pd.read_parquet(input_file)
    print(f"파일을 성공적으로 불러왔습니다: {input_file}")
    
    # --- 1. 컬럼 순서 재배치 ---
    df_reordered = df[new_column_order]

    # --- 2. 덮어씌워 저장 ---
    df_reordered.to_parquet(output_file, index=False)
    
    print(f"재배치된 파일이 다음 경로에 덮어쓰기 저장되었습니다: {output_file}")


except FileNotFoundError:
    print(f"오류: '{input_file}'을 찾을 수 없습니다.")
    print("이전 단계의 코드가 정상적으로 실행되어 파일이 생성되었는지 확인해주세요.")
except KeyError:
    print("오류: 요청하신 컬럼 리스트에 오타가 있거나, 원본 파일에 해당 컬럼이 없습니다.")
    print("컬럼 이름을 다시 확인해주세요.")
except Exception as e:
    print(f"데이터 처리 중 오류가 발생했습니다: {e}")