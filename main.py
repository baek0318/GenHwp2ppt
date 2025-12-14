#!/usr/bin/env python3
"""
설교 PPT 변환기 - 메인 진입점
HWP 설교 원고를 PPT 프레젠테이션으로 변환합니다.
"""

import sys
import os

# 프로젝트 루트를 path에 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    """메인 함수"""
    # 환경 변수 로드
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass

    # UI 앱 실행
    from src.ui.app import SermonToPPTApp

    print("설교 PPT 변환기를 시작합니다...")
    app = SermonToPPTApp()
    app.mainloop()


def cli_convert(hwp_path: str, output_path: str = None, api_key: str = None):
    """CLI 변환 함수"""
    from src.hwp_parser import HwpParser
    from src.gemini_service import GeminiService
    from src.bible_service import BibleService
    from src.ppt_generator import PPTGenerator

    print(f"HWP 파일 분석 중: {hwp_path}")

    # HWP 파싱
    parser = HwpParser(hwp_path)
    content = parser.parse()

    print(f"  제목: {content.title}")
    print(f"  성경 구절: {len(content.bible_references)}개")
    print(f"  강조 텍스트: {len(content.bold_texts)}개")

    # 성경 구절 조회
    bible_service = BibleService()
    for ref in content.bible_references:
        bible_service.get_verse(ref)

    # AI 분석 (API 키가 있는 경우)
    api_key = api_key or os.environ.get("GEMINI_API_KEY")

    if api_key:
        print("Gemini AI로 설교 구조 분석 중...")
        gemini = GeminiService(api_key)
        sermon = gemini.analyze_sermon(
            content.full_text,
            content.bold_texts,
            content.bible_references,
            content.title
        )
    else:
        print("API 키 없음 - 기본 구조로 생성...")
        from src.gemini_service import SermonStructure, SlideContent

        slides = [
            SlideContent(slide_type="title", title=content.title or "설교",
                        content=content.bible_references[:1]),
        ]

        for ref in content.bible_references[:3]:
            verse = bible_service.get_verse(ref)
            slides.append(SlideContent(
                slide_type="bible", title="본문 말씀",
                content=[verse.text if verse else ref],
                bible_reference=ref
            ))

        for i, bold in enumerate(content.bold_texts[:5], 1):
            slides.append(SlideContent(
                slide_type="point",
                title=f"{i}. {bold[:40]}",
                content=[bold]
            ))

        slides.append(SlideContent(
            slide_type="conclusion", title="아멘", content=["감사합니다"]
        ))

        sermon = SermonStructure(
            main_title=content.title or "설교",
            bible_references=content.bible_references,
            introduction="", main_points=[], conclusion="",
            key_phrases=content.bold_texts[:10],
            slides=slides
        )

    # PPT 생성
    if not output_path:
        output_path = os.path.splitext(hwp_path)[0] + ".pptx"

    print(f"PPT 생성 중: {output_path}")

    generator = PPTGenerator()
    generator.create_presentation(sermon, output_path)

    print(f"완료! {len(sermon.slides)}개 슬라이드 생성됨")
    print(f"저장 위치: {output_path}")

    return output_path


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="설교 PPT 변환기 - HWP 설교 원고를 PPT로 변환합니다."
    )
    parser.add_argument(
        "hwp_file",
        nargs="?",
        help="변환할 HWP 파일 경로 (생략시 GUI 실행)"
    )
    parser.add_argument(
        "-o", "--output",
        help="출력 PPT 파일 경로"
    )
    parser.add_argument(
        "-k", "--api-key",
        help="Gemini API 키"
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="GUI 모드로 실행"
    )

    args = parser.parse_args()

    if args.hwp_file and not args.gui:
        # CLI 모드
        cli_convert(args.hwp_file, args.output, args.api_key)
    else:
        # GUI 모드
        main()
