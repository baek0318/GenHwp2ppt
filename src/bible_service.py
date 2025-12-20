"""
성경 말씀 데이터 가져오기 모듈
Firestore에서 성경 구절을 조회하고 텍스트를 반환합니다.
"""

import os
import re
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

import firebase_admin
from firebase_admin import credentials, firestore
from google.cloud.firestore_v1.base_query import FieldFilter


@dataclass
class BibleVerse:
    """성경 구절"""
    book: str
    chapter: int
    verse_start: int
    verse_end: Optional[int]
    text: str
    version: str = "개역개정"


class BibleService:
    """성경 말씀 서비스 (Firestore 기반)"""

    # 한글 성경 책 이름 -> 책 번호 매핑
    BOOK_NUM_MAP = {
        # 구약 (1-39)
        '창세기': 1, '창': 1,
        '출애굽기': 2, '출': 2,
        '레위기': 3, '레': 3,
        '민수기': 4, '민': 4,
        '신명기': 5, '신': 5,
        '여호수아': 6, '수': 6,
        '사사기': 7, '삿': 7,
        '룻기': 8, '룻': 8,
        '사무엘상': 9, '삼상': 9,
        '사무엘하': 10, '삼하': 10,
        '열왕기상': 11, '왕상': 11,
        '열왕기하': 12, '왕하': 12,
        '역대상': 13, '대상': 13,
        '역대하': 14, '대하': 14,
        '에스라': 15, '스': 15,
        '느헤미야': 16, '느': 16,
        '에스더': 17, '에': 17,
        '욥기': 18, '욥': 18,
        '시편': 19, '시': 19,
        '잠언': 20, '잠': 20,
        '전도서': 21, '전': 21,
        '아가': 22, '아': 22,
        '이사야': 23, '사': 23,
        '예레미야': 24, '렘': 24,
        '예레미야애가': 25, '애': 25,
        '에스겔': 26, '겔': 26,
        '다니엘': 27, '단': 27,
        '호세아': 28, '호': 28,
        '요엘': 29, '욜': 29,
        '아모스': 30, '암': 30,
        '오바댜': 31, '옵': 31,
        '요나': 32, '욘': 32,
        '미가': 33, '미': 33,
        '나훔': 34, '나': 34,
        '하박국': 35, '합': 35,
        '스바냐': 36, '습': 36,
        '학개': 37, '학': 37,
        '스가랴': 38, '슥': 38,
        '말라기': 39, '말': 39,
        # 신약 (40-66)
        '마태복음': 40, '마': 40,
        '마가복음': 41, '막': 41,
        '누가복음': 42, '눅': 42,
        '요한복음': 43, '요': 43,
        '사도행전': 44, '행': 44,
        '로마서': 45, '롬': 45,
        '고린도전서': 46, '고전': 46,
        '고린도후서': 47, '고후': 47,
        '갈라디아서': 48, '갈': 48,
        '에베소서': 49, '엡': 49,
        '빌립보서': 50, '빌': 50,
        '골로새서': 51, '골': 51,
        '데살로니가전서': 52, '살전': 52,
        '데살로니가후서': 53, '살후': 53,
        '디모데전서': 54, '딤전': 54,
        '디모데후서': 55, '딤후': 55,
        '디도서': 56, '딛': 56,
        '빌레몬서': 57, '몬': 57,
        '히브리서': 58, '히': 58,
        '야고보서': 59, '약': 59,
        '베드로전서': 60, '벧전': 60,
        '베드로후서': 61, '벧후': 61,
        '요한일서': 62, '요일': 62,
        '요한이서': 63, '요이': 63,
        '요한삼서': 64, '요삼': 64,
        '유다서': 65, '유': 65,
        '요한계시록': 66, '계': 66,
    }

    # 책 번호 -> 전체 책 이름 역매핑
    BOOK_FULL_NAME = {
        1: '창세기', 2: '출애굽기', 3: '레위기', 4: '민수기', 5: '신명기',
        6: '여호수아', 7: '사사기', 8: '룻기', 9: '사무엘상', 10: '사무엘하',
        11: '열왕기상', 12: '열왕기하', 13: '역대상', 14: '역대하', 15: '에스라',
        16: '느헤미야', 17: '에스더', 18: '욥기', 19: '시편', 20: '잠언',
        21: '전도서', 22: '아가', 23: '이사야', 24: '예레미야', 25: '예레미야애가',
        26: '에스겔', 27: '다니엘', 28: '호세아', 29: '요엘', 30: '아모스',
        31: '오바댜', 32: '요나', 33: '미가', 34: '나훔', 35: '하박국',
        36: '스바냐', 37: '학개', 38: '스가랴', 39: '말라기',
        40: '마태복음', 41: '마가복음', 42: '누가복음', 43: '요한복음', 44: '사도행전',
        45: '로마서', 46: '고린도전서', 47: '고린도후서', 48: '갈라디아서', 49: '에베소서',
        50: '빌립보서', 51: '골로새서', 52: '데살로니가전서', 53: '데살로니가후서',
        54: '디모데전서', 55: '디모데후서', 56: '디도서', 57: '빌레몬서', 58: '히브리서',
        59: '야고보서', 60: '베드로전서', 61: '베드로후서', 62: '요한일서',
        63: '요한이서', 64: '요한삼서', 65: '유다서', 66: '요한계시록',
    }

    _firestore_initialized = False
    _db = None

    def __init__(self, credential_path: Optional[str] = None):
        self.cache: Dict[str, str] = {}
        self._init_firestore(credential_path)

    def _init_firestore(self, credential_path: Optional[str] = None):
        """Firebase/Firestore 초기화"""
        if BibleService._firestore_initialized and BibleService._db is not None:
            self.db = BibleService._db
            return

        try:
            # 이미 초기화되어 있는지 확인
            if not firebase_admin._apps:
                # credential 경로 결정
                if credential_path is None:
                    # 프로젝트 루트에서 Firebase 설정 파일 찾기
                    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                    credential_path = os.path.join(
                        project_root,
                        'genhwp2ppt-firebase-adminsdk-fbsvc-336f103981.json'
                    )

                if os.path.exists(credential_path):
                    cred = credentials.Certificate(credential_path)
                    firebase_admin.initialize_app(cred)
                else:
                    raise FileNotFoundError(f"Firebase credential file not found: {credential_path}")

            BibleService._db = firestore.client()
            BibleService._firestore_initialized = True
            self.db = BibleService._db

        except Exception as e:
            print(f"Firebase 초기화 오류: {e}")
            self.db = None

    def parse_reference(self, reference: str) -> Optional[Tuple[int, int, int, Optional[int]]]:
        """성경 구절 참조 파싱

        Returns:
            Tuple[book_num, chapter, verse_start, verse_end] or None
        """
        # 패턴: 책이름 장:절 또는 책이름 장:절-절
        pattern = r'([가-힣]+)\s*(\d+)\s*[:\s장]\s*(\d+)(?:\s*[-~]\s*(\d+))?'
        match = re.match(pattern, reference.strip())

        if not match:
            return None

        book_name = match.group(1)
        chapter = int(match.group(2))
        verse_start = int(match.group(3))
        verse_end = int(match.group(4)) if match.group(4) else None

        # 책 번호 찾기
        book_num = self.BOOK_NUM_MAP.get(book_name)
        if not book_num:
            return None

        return (book_num, chapter, verse_start, verse_end)

    def get_verse(self, reference: str) -> Optional[BibleVerse]:
        """성경 구절 가져오기"""
        # 캐시 확인
        if reference in self.cache:
            parsed = self.parse_reference(reference)
            if parsed:
                book_num, chapter, verse_start, verse_end = parsed
                return BibleVerse(
                    book=self.BOOK_FULL_NAME.get(book_num, reference.split()[0]),
                    chapter=chapter,
                    verse_start=verse_start,
                    verse_end=verse_end,
                    text=self.cache[reference]
                )

        parsed = self.parse_reference(reference)
        if not parsed:
            return None

        book_num, chapter, verse_start, verse_end = parsed

        # Firestore에서 가져오기
        text = self._fetch_from_firestore(book_num, chapter, verse_start, verse_end)

        if not text:
            text = f"[{reference}]"

        # 캐시 저장
        self.cache[reference] = text

        return BibleVerse(
            book=self.BOOK_FULL_NAME.get(book_num, str(book_num)),
            chapter=chapter,
            verse_start=verse_start,
            verse_end=verse_end,
            text=text
        )

    def _fetch_from_firestore(
        self, book_num: int, chapter: int, verse_start: int, verse_end: Optional[int]
    ) -> Optional[str]:
        """Firestore에서 구절 가져오기"""
        if self.db is None:
            print("Firestore가 초기화되지 않았습니다.")
            return None

        try:
            bible_ref = self.db.collection('bible')

            if verse_end is None:
                # 단일 구절 조회
                query = bible_ref.where(filter=FieldFilter('book', '==', book_num)) \
                                 .where(filter=FieldFilter('chapter', '==', chapter)) \
                                 .where(filter=FieldFilter('paragraph', '==', verse_start)) \
                                 .limit(1)

                docs = query.get()
                for doc in docs:
                    data = doc.to_dict()
                    sentence = data.get('sentence', '')
                    # <태그> 형식의 소제목 제거
                    sentence = re.sub(r'<[^>]+>\s*', '', sentence)
                    return sentence
            else:
                # 범위 구절 조회
                query = bible_ref.where(filter=FieldFilter('book', '==', book_num)) \
                                 .where(filter=FieldFilter('chapter', '==', chapter)) \
                                 .where(filter=FieldFilter('paragraph', '>=', verse_start)) \
                                 .where(filter=FieldFilter('paragraph', '<=', verse_end))

                docs = query.get()
                verses = []
                for doc in docs:
                    data = doc.to_dict()
                    paragraph = data.get('paragraph', 0)
                    sentence = data.get('sentence', '')
                    # <태그> 형식의 소제목 제거
                    sentence = re.sub(r'<[^>]+>\s*', '', sentence)
                    verses.append((paragraph, sentence))

                # 절 번호 순으로 정렬
                verses.sort(key=lambda x: x[0])

                if verses:
                    return '\n'.join([f"{v[0]}. {v[1]}" for v in verses])

        except Exception as e:
            print(f"Firestore 조회 오류: {e}")

        return None

    def get_multiple_verses(self, references: List[str]) -> Dict[str, BibleVerse]:
        """여러 성경 구절 가져오기"""
        results = {}
        for ref in references:
            verse = self.get_verse(ref)
            if verse:
                results[ref] = verse
        return results

    def format_verse_for_ppt(self, verse: BibleVerse) -> str:
        """PPT용 구절 포맷팅"""
        reference = f"{verse.book} {verse.chapter}:{verse.verse_start}"
        if verse.verse_end:
            reference += f"-{verse.verse_end}"

        return f'"{verse.text}"\n\n- {reference} ({verse.version})'


def create_bible_service(credential_path: Optional[str] = None) -> BibleService:
    """성경 서비스 생성 헬퍼 함수"""
    return BibleService(credential_path)


if __name__ == "__main__":
    service = BibleService()

    test_refs = ["요한복음 3:16", "롬 8:28", "빌립보서 4:13", "시 23:1", "창세기 1:1-3"]

    for ref in test_refs:
        verse = service.get_verse(ref)
        if verse:
            print(f"\n{ref}:")
            print(service.format_verse_for_ppt(verse))
        else:
            print(f"\n{ref}: 찾을 수 없음")
