import pandas as pd
import os 
from dotenv import load_dotenv

# .env 파일 로드
load_dotenv()

BASE_DIR = os.getenv("DATA_PATH") 

if BASE_DIR is None:
    print("오류: .env 파일에 DATA_PATH가 설정되지 않았습니다.")
    exit()

# 원본 파일 경로
file_path = os.path.join(BASE_DIR, '카드데이터.parquet')

# 저장할 새 파일 경로
new_file_name = 'wooricard_selected_1106.parquet'
new_file_path = os.path.join(BASE_DIR, new_file_name)


# 3. 남기고 싶은 컬럼 리스트
columns_to_keep = [
    # 기본정보
    'BAS_YH',
    'SEQ',
    'AGE',
    'SEX_CD',
    'MBR_RK',
    'LIFE_STAGE',
    'TOT_USE_AM',
    'CRDSL_USE_AM',
    'CNF_USE_AM', 
    
    # 중분류
    # 'FUNITR_AM': '가구',
    # 'APPLNC_AM': '가전제품',
    # 'HLTHFS_AM': '건강식품,
    # 'BLDMNG_AM': '건물및시설관리',
    # 'ARCHIT_AM': '건축/자재',
    'OPTIC_AM',
    # 'AGRICTR_AM': '농업',
    'LEISURE_S_AM',
    'LEISURE_P_AM',
    # 'CULTURE_AM': '문화/취미',
    'SANIT_AM',
    'INSU_AM',
    # 'OFFCOM_AM': '사무/통신기기,
    'BOOK_AM',
    # 'RPR_AM': '수리서비스',
    'HOTEL_AM',
    'GOODS_AM',
    'TRVL_AM',
    'FUEL_AM',
    # 'SVC_AM': '용역서비스',
    # 'DISTBNP_AM': '유통업비영리',
    # 'DISTBP_AM': '유통업영리',
    'GROCERY_AM',
    'HOS_AM',
    'CLOTH_AM',
    'RESTRNT_AM',
    # 'AUTOMNT_AM': '자동차정비/유지',
    # 'AUTOSL_AM': '자동차판매',
    # 'KITWR_AM': '주방용품',
    # 'FABRIC_AM': '직물',
    'ACDM_AM',
    'MBRSHOP_AM'
]

try:
    # 4. 원본 파일 읽기
    df = pd.read_parquet(file_path)
    
    # 5. 리스트에 있는 컬럼들만 선택
    df_selected = df[columns_to_keep]
    
    # 6. 결과 확인
    print("선택된 컬럼으로 구성된 DataFrame:")
    print(df_selected.head())

    # 7. 새 Parquet 파일로 저장
    df_selected.to_parquet(new_file_path, index=False)
    
    print(f"\n성공: 파일이 '{new_file_path}' 경로에 저장되었습니다.")

except KeyError as e:
    print(f"오류 (KeyError): {e}")
    print("원본 DataFrame에 해당 컬럼이 없습니다. 컬럼명을 다시 확인해주세요.")
except FileNotFoundError:
    print(f"오류 (FileNotFoundError): '{file_path}' 파일을 찾을 수 없습니다.")
except Exception as e:
    print(f"예상치 못한 오류 발생: {e}")