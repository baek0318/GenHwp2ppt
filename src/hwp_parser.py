"""
HWP 파일 파싱 모듈
설교 원고에서 텍스트와 강조(볼드) 텍스트를 추출합니다.
"""

import os
import re
import struct
import zlib
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class TextSegment:
    """텍스트 세그먼트"""
    text: str
    is_bold: bool = False
    is_italic: bool = False
    is_underline: bool = False
    font_size: int = 10


@dataclass
class ParsedContent:
    """파싱된 HWP 콘텐츠"""
    full_text: str
    bold_texts: List[str]
    title: str
    bible_references: List[str]
    paragraphs: List[str]


class HwpParser:
    """HWP 파일 파서"""

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.text_segments: List[TextSegment] = []

    def parse(self) -> ParsedContent:
        """HWP 파일을 파싱합니다."""
        try:
            # pyhwpx 시도
            return self._parse_with_pyhwpx()
        except ImportError:
            pass
        except Exception:
            pass

        try:
            # olefile로 직접 파싱 시도
            return self._parse_with_olefile()
        except Exception:
            pass

        # 텍스트 추출 시도 (HWP5 형식)
        return self._parse_hwp5_direct()

    def _parse_with_pyhwpx(self) -> ParsedContent:
        """pyhwpx 라이브러리를 사용한 파싱"""
        from pyhwpx import Hwp

        hwp = Hwp(self.file_path)

        full_text = ""
        bold_texts = []
        paragraphs = []

        # 문단별로 텍스트 추출
        for para in hwp.paragraphs:
            para_text = para.text if hasattr(para, 'text') else str(para)
            paragraphs.append(para_text)
            full_text += para_text + "\n"

            # 볼드 텍스트 찾기 (pyhwpx 스타일 정보 활용)
            if hasattr(para, 'runs'):
                for run in para.runs:
                    if hasattr(run, 'bold') and run.bold:
                        bold_texts.append(run.text)

        # 성경 구절 참조 추출
        bible_refs = self._extract_bible_references(full_text)

        # 제목 추출 (첫 번째 문단 또는 가장 큰 텍스트)
        title = paragraphs[0] if paragraphs else "설교"

        return ParsedContent(
            full_text=full_text,
            bold_texts=bold_texts,
            title=title.strip(),
            bible_references=bible_refs,
            paragraphs=paragraphs
        )

    def _parse_with_olefile(self) -> ParsedContent:
        """olefile을 사용한 직접 파싱"""
        import olefile

        ole = olefile.OleFileIO(self.file_path)

        full_text = ""
        bold_texts = []
        paragraphs = []

        # HWP 문서 구조에서 텍스트 추출
        if ole.exists('PrvText'):
            # 미리보기 텍스트 (UTF-16LE 인코딩)
            prv_text = ole.openstream('PrvText').read()
            full_text = prv_text.decode('utf-16le', errors='ignore')
            paragraphs = [p.strip() for p in full_text.split('\n') if p.strip()]

        # BodyText 섹션에서 상세 정보 추출
        for entry in ole.listdir():
            entry_path = '/'.join(entry)
            if entry_path.startswith('BodyText/Section'):
                try:
                    section_data = ole.openstream(entry_path).read()
                    section_text, section_bold = self._parse_section_data(section_data)
                    if section_text:
                        full_text = section_text
                        paragraphs = [p.strip() for p in section_text.split('\n') if p.strip()]
                    bold_texts.extend(section_bold)
                except Exception:
                    continue

        ole.close()

        # 성경 구절 참조 추출
        bible_refs = self._extract_bible_references(full_text)

        # 제목 추출
        title = paragraphs[0] if paragraphs else "설교"

        # 볼드 텍스트가 없으면 패턴으로 추출
        if not bold_texts:
            bold_texts = self._extract_emphasized_by_pattern(full_text)

        return ParsedContent(
            full_text=full_text,
            bold_texts=bold_texts,
            title=title.strip()[:100],
            bible_references=bible_refs,
            paragraphs=paragraphs
        )

    def _parse_hwp5_direct(self) -> ParsedContent:
        """HWP5 형식 직접 파싱"""
        import olefile

        full_text = ""
        bold_texts = []
        paragraphs = []

        try:
            ole = olefile.OleFileIO(self.file_path)

            # FileHeader 확인
            if ole.exists('FileHeader'):
                header = ole.openstream('FileHeader').read()
                # 압축 여부 확인 (offset 36, bit 0)
                is_compressed = (header[36] & 0x01) == 0x01 if len(header) > 36 else False
            else:
                is_compressed = True

            # BodyText 섹션 파싱
            section_num = 0
            while ole.exists(f'BodyText/Section{section_num}'):
                stream_path = f'BodyText/Section{section_num}'
                data = ole.openstream(stream_path).read()

                if is_compressed:
                    try:
                        data = zlib.decompress(data, -15)
                    except Exception:
                        pass

                text, bolds = self._parse_hwp_body_text(data)
                full_text += text + "\n"
                bold_texts.extend(bolds)
                section_num += 1

            # PrvText 폴백
            if not full_text.strip() and ole.exists('PrvText'):
                prv_text = ole.openstream('PrvText').read()
                full_text = prv_text.decode('utf-16le', errors='ignore')

            ole.close()

        except Exception as e:
            # 최종 폴백: 바이너리에서 텍스트 추출
            with open(self.file_path, 'rb') as f:
                data = f.read()
            full_text = self._extract_text_from_binary(data)

        paragraphs = [p.strip() for p in full_text.split('\n') if p.strip()]

        # 볼드 텍스트가 없으면 패턴으로 추출
        if not bold_texts:
            bold_texts = self._extract_emphasized_by_pattern(full_text)

        bible_refs = self._extract_bible_references(full_text)
        title = paragraphs[0] if paragraphs else "설교"

        return ParsedContent(
            full_text=full_text,
            bold_texts=bold_texts,
            title=title.strip()[:100],
            bible_references=bible_refs,
            paragraphs=paragraphs
        )

    def _parse_section_data(self, data: bytes) -> Tuple[str, List[str]]:
        """섹션 데이터 파싱"""
        text = ""
        bold_texts = []

        try:
            # zlib 압축 해제 시도
            try:
                decompressed = zlib.decompress(data, -15)
                data = decompressed
            except Exception:
                pass

            text, bold_texts = self._parse_hwp_body_text(data)

        except Exception:
            pass

        return text, bold_texts

    def _parse_hwp_body_text(self, data: bytes) -> Tuple[str, List[str]]:
        """HWP 바디 텍스트 레코드 파싱"""
        text_parts = []
        bold_texts = []

        offset = 0
        current_bold = False

        while offset < len(data) - 4:
            try:
                # 레코드 헤더 읽기 (4바이트)
                header = struct.unpack('<I', data[offset:offset+4])[0]
                tag_id = header & 0x3FF
                level = (header >> 10) & 0x3FF
                size = (header >> 20) & 0xFFF

                if size == 0xFFF:
                    # 확장 크기
                    if offset + 8 > len(data):
                        break
                    size = struct.unpack('<I', data[offset+4:offset+8])[0]
                    offset += 8
                else:
                    offset += 4

                if offset + size > len(data):
                    break

                record_data = data[offset:offset+size]
                offset += size

                # HWPTAG_PARA_TEXT (67)
                if tag_id == 67:
                    para_text = self._decode_para_text(record_data)
                    if para_text:
                        text_parts.append(para_text)
                        if current_bold:
                            bold_texts.append(para_text)

                # HWPTAG_CHAR_SHAPE (72) - 문자 속성
                elif tag_id == 72:
                    if len(record_data) >= 4:
                        # 볼드 여부 확인 (속성 비트)
                        attr = struct.unpack('<I', record_data[0:4])[0]
                        current_bold = (attr & 0x01) == 0x01

            except Exception:
                offset += 1
                continue

        return '\n'.join(text_parts), bold_texts

    def _decode_para_text(self, data: bytes) -> str:
        """문단 텍스트 디코딩"""
        text = ""
        i = 0

        while i < len(data) - 1:
            char_code = struct.unpack('<H', data[i:i+2])[0]

            if char_code == 0:
                break
            elif char_code < 32:
                # 컨트롤 문자
                if char_code == 10:  # 줄바꿈
                    text += '\n'
                elif char_code == 13:  # 캐리지 리턴
                    pass
                elif char_code in [1, 2, 3, 11, 12, 14, 15, 16, 17, 18, 21, 22, 23]:
                    # 확장 컨트롤 - 추가 바이트 스킵
                    i += 14  # 확장 컨트롤은 추가로 14바이트
            else:
                try:
                    text += chr(char_code)
                except Exception:
                    pass

            i += 2

        return text.strip()

    def _extract_text_from_binary(self, data: bytes) -> str:
        """바이너리에서 텍스트 추출 (폴백)"""
        text = ""

        # UTF-16LE로 디코딩 시도
        try:
            # 연속된 유니코드 문자 찾기
            i = 0
            while i < len(data) - 1:
                char_code = struct.unpack('<H', data[i:i+2])[0]
                if 0x20 <= char_code <= 0xFFFF and char_code not in range(0xD800, 0xE000):
                    try:
                        char = chr(char_code)
                        if char.isprintable() or char in '\n\t':
                            text += char
                    except Exception:
                        pass
                i += 2
        except Exception:
            pass

        return text

    def _extract_bible_references(self, text: str) -> List[str]:
        """성경 구절 참조 추출"""
        bible_refs = []

        # 한글 성경 책 이름 패턴
        bible_books = [
            '창세기', '출애굽기', '레위기', '민수기', '신명기',
            '여호수아', '사사기', '룻기', '사무엘상', '사무엘하',
            '열왕기상', '열왕기하', '역대상', '역대하', '에스라',
            '느헤미야', '에스더', '욥기', '시편', '잠언',
            '전도서', '아가', '이사야', '예레미야', '예레미야애가',
            '에스겔', '다니엘', '호세아', '요엘', '아모스',
            '오바댜', '요나', '미가', '나훔', '하박국',
            '스바냐', '학개', '스가랴', '말라기',
            '마태복음', '마가복음', '누가복음', '요한복음', '사도행전',
            '로마서', '고린도전서', '고린도후서', '갈라디아서', '에베소서',
            '빌립보서', '골로새서', '데살로니가전서', '데살로니가후서',
            '디모데전서', '디모데후서', '디도서', '빌레몬서', '히브리서',
            '야고보서', '베드로전서', '베드로후서', '요한일서', '요한이서',
            '요한삼서', '유다서', '요한계시록',
            # 축약형
            '창', '출', '레', '민', '신', '수', '삿', '룻', '삼상', '삼하',
            '왕상', '왕하', '대상', '대하', '스', '느', '에', '욥', '시', '잠',
            '전', '아', '사', '렘', '애', '겔', '단', '호', '욜', '암',
            '옵', '욘', '미', '나', '합', '습', '학', '슥', '말',
            '마', '막', '눅', '요', '행', '롬', '고전', '고후', '갈', '엡',
            '빌', '골', '살전', '살후', '딤전', '딤후', '딛', '몬', '히',
            '약', '벧전', '벧후', '요일', '요이', '요삼', '유', '계'
        ]

        # 정규식 패턴 생성
        books_pattern = '|'.join(re.escape(book) for book in bible_books)

        # 패턴: 책이름 장:절 또는 책이름 장:절-절
        pattern = rf'({books_pattern})\s*(\d+)\s*[:\s장]\s*(\d+)(?:\s*[-~]\s*(\d+))?(?:\s*절)?'

        matches = re.findall(pattern, text)

        for match in matches:
            book, chapter, verse_start, verse_end = match
            if verse_end:
                ref = f"{book} {chapter}:{verse_start}-{verse_end}"
            else:
                ref = f"{book} {chapter}:{verse_start}"
            if ref not in bible_refs:
                bible_refs.append(ref)

        return bible_refs

    def _extract_emphasized_by_pattern(self, text: str) -> List[str]:
        """패턴으로 강조 텍스트 추출"""
        emphasized = []

        # 따옴표 안의 텍스트
        quotes = re.findall(r'["""]([^"""]+)["""]', text)
        emphasized.extend(quotes)

        # 괄호 안의 중요 문구
        parens = re.findall(r'[「『]([^」』]+)[」』]', text)
        emphasized.extend(parens)

        # 숫자로 시작하는 포인트 (1. 2. 3. 등)
        points = re.findall(r'^\s*[①②③④⑤⑥⑦⑧⑨⑩\d]+[.)]\s*(.+?)$', text, re.MULTILINE)
        emphasized.extend(points)

        # 대문자나 특수 기호로 강조된 부분
        special = re.findall(r'[★●◆■□▶►]\s*(.+?)(?=[★●◆■□▶►\n]|$)', text)
        emphasized.extend(special)

        return [e.strip() for e in emphasized if e.strip() and len(e.strip()) > 2]


def extract_hwp_content(file_path: str) -> ParsedContent:
    """HWP 파일에서 콘텐츠 추출 헬퍼 함수"""
    parser = HwpParser(file_path)
    return parser.parse()


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        result = extract_hwp_content(sys.argv[1])
        print(f"제목: {result.title}")
        print(f"성경 구절: {result.bible_references}")
        print(f"볼드 텍스트 수: {len(result.bold_texts)}")
        print("\n볼드 텍스트:")
        for bt in result.bold_texts[:10]:
            print(f"  - {bt}")
