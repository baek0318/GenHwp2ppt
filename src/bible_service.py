"""
성경 말씀 데이터 가져오기 모듈
성경 구절을 조회하고 텍스트를 반환합니다.
"""

import re
import requests
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass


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
    """성경 말씀 서비스"""

    # 한글 성경 책 이름 매핑
    BOOK_MAP = {
        # 구약
        '창세기': 'gen', '창': 'gen',
        '출애굽기': 'exo', '출': 'exo',
        '레위기': 'lev', '레': 'lev',
        '민수기': 'num', '민': 'num',
        '신명기': 'deu', '신': 'deu',
        '여호수아': 'jos', '수': 'jos',
        '사사기': 'jdg', '삿': 'jdg',
        '룻기': 'rut', '룻': 'rut',
        '사무엘상': '1sa', '삼상': '1sa',
        '사무엘하': '2sa', '삼하': '2sa',
        '열왕기상': '1ki', '왕상': '1ki',
        '열왕기하': '2ki', '왕하': '2ki',
        '역대상': '1ch', '대상': '1ch',
        '역대하': '2ch', '대하': '2ch',
        '에스라': 'ezr', '스': 'ezr',
        '느헤미야': 'neh', '느': 'neh',
        '에스더': 'est', '에': 'est',
        '욥기': 'job', '욥': 'job',
        '시편': 'psa', '시': 'psa',
        '잠언': 'pro', '잠': 'pro',
        '전도서': 'ecc', '전': 'ecc',
        '아가': 'sng', '아': 'sng',
        '이사야': 'isa', '사': 'isa',
        '예레미야': 'jer', '렘': 'jer',
        '예레미야애가': 'lam', '애': 'lam',
        '에스겔': 'ezk', '겔': 'ezk',
        '다니엘': 'dan', '단': 'dan',
        '호세아': 'hos', '호': 'hos',
        '요엘': 'jol', '욜': 'jol',
        '아모스': 'amo', '암': 'amo',
        '오바댜': 'oba', '옵': 'oba',
        '요나': 'jon', '욘': 'jon',
        '미가': 'mic', '미': 'mic',
        '나훔': 'nam', '나': 'nam',
        '하박국': 'hab', '합': 'hab',
        '스바냐': 'zep', '습': 'zep',
        '학개': 'hag', '학': 'hag',
        '스가랴': 'zec', '슥': 'zec',
        '말라기': 'mal', '말': 'mal',
        # 신약
        '마태복음': 'mat', '마': 'mat',
        '마가복음': 'mrk', '막': 'mrk',
        '누가복음': 'luk', '눅': 'luk',
        '요한복음': 'jhn', '요': 'jhn',
        '사도행전': 'act', '행': 'act',
        '로마서': 'rom', '롬': 'rom',
        '고린도전서': '1co', '고전': '1co',
        '고린도후서': '2co', '고후': '2co',
        '갈라디아서': 'gal', '갈': 'gal',
        '에베소서': 'eph', '엡': 'eph',
        '빌립보서': 'php', '빌': 'php',
        '골로새서': 'col', '골': 'col',
        '데살로니가전서': '1th', '살전': '1th',
        '데살로니가후서': '2th', '살후': '2th',
        '디모데전서': '1ti', '딤전': '1ti',
        '디모데후서': '2ti', '딤후': '2ti',
        '디도서': 'tit', '딛': 'tit',
        '빌레몬서': 'phm', '몬': 'phm',
        '히브리서': 'heb', '히': 'heb',
        '야고보서': 'jas', '약': 'jas',
        '베드로전서': '1pe', '벧전': '1pe',
        '베드로후서': '2pe', '벧후': '2pe',
        '요한일서': '1jn', '요일': '1jn',
        '요한이서': '2jn', '요이': '2jn',
        '요한삼서': '3jn', '요삼': '3jn',
        '유다서': 'jud', '유': 'jud',
        '요한계시록': 'rev', '계': 'rev',
    }

    # 전체 책 이름 역매핑
    BOOK_FULL_NAME = {
        'gen': '창세기', 'exo': '출애굽기', 'lev': '레위기', 'num': '민수기', 'deu': '신명기',
        'jos': '여호수아', 'jdg': '사사기', 'rut': '룻기', '1sa': '사무엘상', '2sa': '사무엘하',
        '1ki': '열왕기상', '2ki': '열왕기하', '1ch': '역대상', '2ch': '역대하', 'ezr': '에스라',
        'neh': '느헤미야', 'est': '에스더', 'job': '욥기', 'psa': '시편', 'pro': '잠언',
        'ecc': '전도서', 'sng': '아가', 'isa': '이사야', 'jer': '예레미야', 'lam': '예레미야애가',
        'ezk': '에스겔', 'dan': '다니엘', 'hos': '호세아', 'jol': '요엘', 'amo': '아모스',
        'oba': '오바댜', 'jon': '요나', 'mic': '미가', 'nam': '나훔', 'hab': '하박국',
        'zep': '스바냐', 'hag': '학개', 'zec': '스가랴', 'mal': '말라기',
        'mat': '마태복음', 'mrk': '마가복음', 'luk': '누가복음', 'jhn': '요한복음', 'act': '사도행전',
        'rom': '로마서', '1co': '고린도전서', '2co': '고린도후서', 'gal': '갈라디아서', 'eph': '에베소서',
        'php': '빌립보서', 'col': '골로새서', '1th': '데살로니가전서', '2th': '데살로니가후서',
        '1ti': '디모데전서', '2ti': '디모데후서', 'tit': '디도서', 'phm': '빌레몬서', 'heb': '히브리서',
        'jas': '야고보서', '1pe': '베드로전서', '2pe': '베드로후서', '1jn': '요한일서',
        '2jn': '요한이서', '3jn': '요한삼서', 'jud': '유다서', 'rev': '요한계시록',
    }

    # 내장 성경 데이터 (일부 유명 구절)
    BUILT_IN_VERSES = {
        ('jhn', 3, 16): "하나님이 세상을 이처럼 사랑하사 독생자를 주셨으니 이는 그를 믿는 자마다 멸망하지 않고 영생을 얻게 하려 하심이라",
        ('rom', 8, 28): "우리가 알거니와 하나님을 사랑하는 자 곧 그의 뜻대로 부르심을 입은 자들에게는 모든 것이 합력하여 선을 이루느니라",
        ('php', 4, 13): "내게 능력 주시는 자 안에서 내가 모든 것을 할 수 있느니라",
        ('jer', 29, 11): "여호와의 말씀이니라 너희를 향한 나의 생각을 내가 아나니 평안이요 재앙이 아니니라 너희에게 미래와 희망을 주는 것이니라",
        ('psa', 23, 1): "여호와는 나의 목자시니 내게 부족함이 없으리로다",
        ('isa', 41, 10): "두려워하지 말라 내가 너와 함께 함이라 놀라지 말라 나는 네 하나님이 됨이라 내가 너를 굳세게 하리라 참으로 너를 도와 주리라 참으로 나의 의로운 오른손으로 너를 붙들리라",
        ('mat', 11, 28): "수고하고 무거운 짐 진 자들아 다 내게로 오라 내가 너희를 쉬게 하리라",
        ('jhn', 14, 6): "예수께서 이르시되 내가 곧 길이요 진리요 생명이니 나로 말미암지 않고는 아버지께로 올 자가 없느니라",
        ('rom', 3, 23): "모든 사람이 죄를 범하였으매 하나님의 영광에 이르지 못하더니",
        ('eph', 2, 8): "너희는 그 은혜에 의하여 믿음으로 말미암아 구원을 받았으니 이것은 너희에게서 난 것이 아니요 하나님의 선물이라",
        ('gal', 5, 22): "오직 성령의 열매는 사랑과 희락과 화평과 오래 참음과 자비와 양선과 충성과",
        ('heb', 11, 1): "믿음은 바라는 것들의 실상이요 보이지 않는 것들의 증거니",
        ('1co', 13, 4): "사랑은 오래 참고 사랑은 온유하며 시기하지 아니하며 사랑은 자랑하지 아니하며 교만하지 아니하며",
        ('1co', 13, 13): "그런즉 믿음, 소망, 사랑, 이 세 가지는 항상 있을 것인데 그 중의 제일은 사랑이라",
        ('pro', 3, 5): "너는 마음을 다하여 여호와를 신뢰하고 네 명철을 의지하지 말라",
        ('pro', 3, 6): "너는 범사에 그를 인정하라 그리하면 네 길을 지도하시리라",
        ('psa', 119, 105): "주의 말씀은 내 발에 등이요 내 길에 빛이니이다",
        ('mat', 6, 33): "그런즉 너희는 먼저 그의 나라와 그의 의를 구하라 그리하면 이 모든 것을 너희에게 더하시리라",
        ('jhn', 1, 1): "태초에 말씀이 계시니라 이 말씀이 하나님과 함께 계셨으니 이 말씀은 곧 하나님이시니라",
        ('jhn', 1, 14): "말씀이 육신이 되어 우리 가운데 거하시매 우리가 그의 영광을 보니 아버지의 독생자의 영광이요 은혜와 진리가 충만하더라",
    }

    def __init__(self):
        self.cache: Dict[str, str] = {}

    def parse_reference(self, reference: str) -> Optional[Tuple[str, int, int, Optional[int]]]:
        """성경 구절 참조 파싱"""
        # 패턴: 책이름 장:절 또는 책이름 장:절-절
        pattern = r'([가-힣]+)\s*(\d+)\s*[:\s장]\s*(\d+)(?:\s*[-~]\s*(\d+))?'
        match = re.match(pattern, reference.strip())

        if not match:
            return None

        book_name = match.group(1)
        chapter = int(match.group(2))
        verse_start = int(match.group(3))
        verse_end = int(match.group(4)) if match.group(4) else None

        # 책 코드 찾기
        book_code = self.BOOK_MAP.get(book_name)
        if not book_code:
            return None

        return (book_code, chapter, verse_start, verse_end)

    def get_verse(self, reference: str) -> Optional[BibleVerse]:
        """성경 구절 가져오기"""
        # 캐시 확인
        if reference in self.cache:
            parsed = self.parse_reference(reference)
            if parsed:
                book_code, chapter, verse_start, verse_end = parsed
                return BibleVerse(
                    book=self.BOOK_FULL_NAME.get(book_code, reference.split()[0]),
                    chapter=chapter,
                    verse_start=verse_start,
                    verse_end=verse_end,
                    text=self.cache[reference]
                )

        parsed = self.parse_reference(reference)
        if not parsed:
            return None

        book_code, chapter, verse_start, verse_end = parsed

        # 내장 데이터에서 찾기
        text = self._get_from_builtin(book_code, chapter, verse_start, verse_end)

        # API에서 가져오기 시도
        if not text:
            text = self._fetch_from_api(book_code, chapter, verse_start, verse_end)

        if not text:
            text = f"[{reference}]"

        # 캐시 저장
        self.cache[reference] = text

        return BibleVerse(
            book=self.BOOK_FULL_NAME.get(book_code, book_code),
            chapter=chapter,
            verse_start=verse_start,
            verse_end=verse_end,
            text=text
        )

    def _get_from_builtin(
        self, book_code: str, chapter: int, verse_start: int, verse_end: Optional[int]
    ) -> Optional[str]:
        """내장 데이터에서 구절 가져오기"""
        if verse_end is None:
            key = (book_code, chapter, verse_start)
            return self.BUILT_IN_VERSES.get(key)

        # 범위인 경우 개별 구절 조합
        verses = []
        for v in range(verse_start, verse_end + 1):
            key = (book_code, chapter, v)
            if key in self.BUILT_IN_VERSES:
                verses.append(f"{v}. {self.BUILT_IN_VERSES[key]}")

        return '\n'.join(verses) if verses else None

    def _fetch_from_api(
        self, book_code: str, chapter: int, verse_start: int, verse_end: Optional[int]
    ) -> Optional[str]:
        """외부 API에서 구절 가져오기"""
        try:
            # Bible API 호출 시도 (여러 API 소스)
            apis = [
                self._fetch_from_getbible,
            ]

            for api_func in apis:
                result = api_func(book_code, chapter, verse_start, verse_end)
                if result:
                    return result

        except Exception:
            pass

        return None

    def _fetch_from_getbible(
        self, book_code: str, chapter: int, verse_start: int, verse_end: Optional[int]
    ) -> Optional[str]:
        """GetBible API에서 가져오기"""
        try:
            verse_range = f"{verse_start}" if verse_end is None else f"{verse_start}-{verse_end}"
            url = f"https://getbible.net/v2/korean/{book_code}/{chapter}/{verse_range}.json"

            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                data = response.json()

                if 'verses' in data:
                    verses = []
                    for v in data['verses']:
                        verse_num = v.get('verse', '')
                        text = v.get('text', '')
                        verses.append(f"{verse_num}. {text}")
                    return '\n'.join(verses)
                elif 'text' in data:
                    return data['text']

        except Exception:
            pass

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


def create_bible_service() -> BibleService:
    """성경 서비스 생성 헬퍼 함수"""
    return BibleService()


if __name__ == "__main__":
    service = BibleService()

    test_refs = ["요한복음 3:16", "롬 8:28", "빌립보서 4:13", "시 23:1"]

    for ref in test_refs:
        verse = service.get_verse(ref)
        if verse:
            print(f"\n{ref}:")
            print(service.format_verse_for_ppt(verse))
        else:
            print(f"\n{ref}: 찾을 수 없음")
