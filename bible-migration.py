import firebase_admin
from firebase_admin import credentials
from firebase_admin import firestore
import re
import os

# ---------------- 설정 부분 ----------------
# 다운로드 받은 서비스 계정 키 파일의 경로를 입력하세요.
SERVICE_ACCOUNT_KEY_PATH = 'genhwp2ppt-firebase-adminsdk-fbsvc-336f103981.json'

# 업로드할 SQL 파일명
SQL_FILE_NAME = '/Users/edward.baek/Downloads/bible2+1.sql'

# Firestore 컬렉션 이름 (원하는 이름으로 변경 가능)
COLLECTION_NAME = 'bible'

# [수정됨] 업로드를 시작할 IDX 번호 (이 값 이상인 데이터만 업로드됩니다)
# 예: 100번에서 에러가 났다면 100으로 설정하세요. 처음부터 하려면 0 또는 1로 설정.
START_FROM_IDX = 22002


# ------------------------------------------

def initialize_firebase():
    """Firebase 앱을 초기화하고 Firestore 클라이언트를 반환합니다."""
    if not firebase_admin._apps:
        cred = credentials.Certificate(SERVICE_ACCOUNT_KEY_PATH)
        firebase_admin.initialize_app(cred)
    return firestore.client()


def parse_and_upload(db, file_path, start_idx):
    """SQL 파일을 읽어 start_idx 이상인 데이터만 Firestore에 업로드합니다."""

    # 정규표현식: (idx, cate, book, chapter, paragraph, 'sentence', 'testament', 'long_label', 'short_label')
    pattern = re.compile(
        r"\(\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*'([^']*)',\s*'([^']*)',\s*'([^']*)',\s*'([^']*)'\s*\)")

    batch = db.batch()
    count = 0  # 현재 배치에 담긴 개수
    total_count = 0  # 업로드 성공한 총 개수
    skipped_count = 0  # 건너뛴 개수

    print(f"'{file_path}' 파일을 읽는 중...")
    print(f"IDX {start_idx}번부터 업로드를 시작합니다.\n")

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

            matches = pattern.finditer(content)

            for match in matches:
                # 현재 데이터의 idx 추출
                current_idx = int(match.group(1))

                # [수정됨] 시작 idx보다 작으면 건너뛰기
                if current_idx < start_idx:
                    skipped_count += 1
                    continue

                # 데이터 매핑
                doc_data = {
                    'idx': current_idx,
                    'cate': int(match.group(2)),
                    'book': int(match.group(3)),
                    'chapter': int(match.group(4)),
                    'paragraph': int(match.group(5)),
                    'sentence': match.group(6),
                    'testament': match.group(7),
                    'long_label': match.group(8),
                    'short_label': match.group(9)
                }

                # 배치에 추가
                doc_ref = db.collection(COLLECTION_NAME).document(str(current_idx))
                batch.set(doc_ref, doc_data)

                count += 1
                total_count += 1

                # 500개 단위로 커밋
                if count == 500:
                    batch.commit()
                    print(f"현재 idx {current_idx}까지 업로드 완료... (총 {total_count}개 추가됨)")
                    batch = db.batch()
                    count = 0

            # 남은 데이터 커밋
            if count > 0:
                batch.commit()
                print(f"마지막 배치 업로드 완료.")

        print(f"\n작업 종료:")
        print(f"- 건너뛴 데이터: {skipped_count}개 (idx < {start_idx})")
        print(f"- 업로드된 데이터: {total_count}개")
        print(f"- 저장된 컬렉션: {COLLECTION_NAME}")

    except FileNotFoundError:
        print(f"오류: '{file_path}' 파일을 찾을 수 없습니다.")
    except Exception as e:
        print(f"오류 발생: {e}")


if __name__ == '__main__':
    if not os.path.exists(SERVICE_ACCOUNT_KEY_PATH):
        print(f"오류: 서비스 계정 키 파일('{SERVICE_ACCOUNT_KEY_PATH}')이 없습니다.")
    else:
        db_client = initialize_firebase()
        parse_and_upload(db_client, SQL_FILE_NAME, START_FROM_IDX)