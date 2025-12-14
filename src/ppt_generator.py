"""
PPT 생성 모듈
설교 구조를 바탕으로 파워포인트 프레젠테이션을 생성합니다.
"""

import os
from typing import List, Optional
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

from .gemini_service import SermonStructure, SlideContent


class PPTTheme:
    """PPT 테마 설정"""

    def __init__(
        self,
        name: str = "default",
        bg_color: str = "1a1a2e",
        title_color: str = "ffffff",
        text_color: str = "e0e0e0",
        accent_color: str = "4a90d9",
        font_family: str = "맑은 고딕"
    ):
        self.name = name
        self.bg_color = bg_color
        self.title_color = title_color
        self.text_color = text_color
        self.accent_color = accent_color
        self.font_family = font_family

    @staticmethod
    def get_themes():
        """사용 가능한 테마 목록"""
        return {
            "dark": PPTTheme(
                name="dark",
                bg_color="1a1a2e",
                title_color="ffffff",
                text_color="e0e0e0",
                accent_color="4a90d9",
            ),
            "light": PPTTheme(
                name="light",
                bg_color="ffffff",
                title_color="1a1a2e",
                text_color="333333",
                accent_color="2c5aa0",
            ),
            "warm": PPTTheme(
                name="warm",
                bg_color="2d1b0e",
                title_color="f5e6d3",
                text_color="e8d4c4",
                accent_color="d4a574",
            ),
            "nature": PPTTheme(
                name="nature",
                bg_color="1a2f1a",
                title_color="e8f5e8",
                text_color="c8e6c8",
                accent_color="4caf50",
            ),
            "royal": PPTTheme(
                name="royal",
                bg_color="1a1a3e",
                title_color="ffd700",
                text_color="e0e0ff",
                accent_color="9370db",
            ),
        }


class PPTGenerator:
    """PPT 생성기"""

    def __init__(self, theme: PPTTheme = None):
        self.theme = theme or PPTTheme.get_themes()["dark"]
        self.prs: Optional[Presentation] = None

    def set_theme(self, theme_name: str):
        """테마 설정"""
        themes = PPTTheme.get_themes()
        if theme_name in themes:
            self.theme = themes[theme_name]

    def create_presentation(self, sermon: SermonStructure, output_path: str) -> str:
        """설교 구조로 PPT 생성"""
        self.prs = Presentation()

        # 슬라이드 크기 설정 (16:9)
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)

        # 슬라이드 생성
        for slide_content in sermon.slides:
            self._create_slide(slide_content)

        # 파일 저장
        self.prs.save(output_path)
        return output_path

    def _create_slide(self, content: SlideContent):
        """슬라이드 생성"""
        # 빈 레이아웃 사용
        blank_layout = self.prs.slide_layouts[6]
        slide = self.prs.slides.add_slide(blank_layout)

        # 배경색 설정
        self._set_background(slide)

        # 슬라이드 타입에 따라 레이아웃 적용
        if content.slide_type == "title":
            self._create_title_slide(slide, content)
        elif content.slide_type == "bible":
            self._create_bible_slide(slide, content)
        elif content.slide_type == "point":
            self._create_point_slide(slide, content)
        elif content.slide_type == "conclusion":
            self._create_conclusion_slide(slide, content)
        else:
            self._create_content_slide(slide, content)

    def _set_background(self, slide):
        """배경색 설정"""
        background = slide.background
        fill = background.fill
        fill.solid()
        fill.fore_color.rgb = RGBColor.from_string(self.theme.bg_color)

    def _hex_to_rgb(self, hex_color: str) -> RGBColor:
        """HEX 색상을 RGB로 변환"""
        return RGBColor.from_string(hex_color)

    def _create_title_slide(self, slide, content: SlideContent):
        """타이틀 슬라이드 생성"""
        # 메인 제목
        title_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(2.5), Inches(12.333), Inches(1.5)
        )
        title_frame = title_box.text_frame
        title_frame.word_wrap = True

        p = title_frame.paragraphs[0]
        p.text = content.title
        p.font.size = Pt(54)
        p.font.bold = True
        p.font.color.rgb = self._hex_to_rgb(self.theme.title_color)
        p.font.name = self.theme.font_family
        p.alignment = PP_ALIGN.CENTER

        # 부제목 (성경 구절 등)
        if content.content:
            subtitle_box = slide.shapes.add_textbox(
                Inches(0.5), Inches(4.5), Inches(12.333), Inches(1)
            )
            subtitle_frame = subtitle_box.text_frame
            subtitle_frame.word_wrap = True

            p = subtitle_frame.paragraphs[0]
            p.text = content.content[0] if content.content else ""
            p.font.size = Pt(28)
            p.font.color.rgb = self._hex_to_rgb(self.theme.accent_color)
            p.font.name = self.theme.font_family
            p.alignment = PP_ALIGN.CENTER

        # 장식선
        self._add_decorative_line(slide, Inches(4), Inches(4.2), Inches(5.333))

    def _create_bible_slide(self, slide, content: SlideContent):
        """성경 구절 슬라이드 생성"""
        # 구절 참조
        if content.bible_reference:
            ref_box = slide.shapes.add_textbox(
                Inches(0.5), Inches(1), Inches(12.333), Inches(0.8)
            )
            ref_frame = ref_box.text_frame

            p = ref_frame.paragraphs[0]
            p.text = content.bible_reference
            p.font.size = Pt(24)
            p.font.color.rgb = self._hex_to_rgb(self.theme.accent_color)
            p.font.name = self.theme.font_family
            p.alignment = PP_ALIGN.CENTER

        # 성경 본문
        content_box = slide.shapes.add_textbox(
            Inches(1), Inches(2), Inches(11.333), Inches(4.5)
        )
        content_frame = content_box.text_frame
        content_frame.word_wrap = True

        for i, text in enumerate(content.content):
            if i == 0:
                p = content_frame.paragraphs[0]
            else:
                p = content_frame.add_paragraph()

            # 따옴표 추가
            if not text.startswith('"') and not text.startswith('"'):
                p.text = f'"{text}"'
            else:
                p.text = text

            p.font.size = Pt(32)
            p.font.italic = True
            p.font.color.rgb = self._hex_to_rgb(self.theme.title_color)
            p.font.name = self.theme.font_family
            p.alignment = PP_ALIGN.CENTER
            p.space_after = Pt(20)

    def _create_point_slide(self, slide, content: SlideContent):
        """포인트 슬라이드 생성"""
        # 포인트 제목
        title_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(0.8), Inches(12.333), Inches(1.2)
        )
        title_frame = title_box.text_frame
        title_frame.word_wrap = True

        p = title_frame.paragraphs[0]
        p.text = content.title
        p.font.size = Pt(40)
        p.font.bold = True
        p.font.color.rgb = self._hex_to_rgb(self.theme.title_color)
        p.font.name = self.theme.font_family
        p.alignment = PP_ALIGN.LEFT

        # 장식선
        self._add_decorative_line(slide, Inches(0.5), Inches(2), Inches(2))

        # 내용
        if content.content:
            content_box = slide.shapes.add_textbox(
                Inches(0.8), Inches(2.5), Inches(11.733), Inches(4.5)
            )
            content_frame = content_box.text_frame
            content_frame.word_wrap = True

            for i, text in enumerate(content.content):
                if i == 0:
                    p = content_frame.paragraphs[0]
                else:
                    p = content_frame.add_paragraph()

                p.text = f"• {text}" if not text.startswith("•") else text
                p.font.size = Pt(28)
                p.font.color.rgb = self._hex_to_rgb(self.theme.text_color)
                p.font.name = self.theme.font_family
                p.space_before = Pt(15)
                p.space_after = Pt(15)

    def _create_content_slide(self, slide, content: SlideContent):
        """일반 콘텐츠 슬라이드 생성"""
        # 제목
        if content.title:
            title_box = slide.shapes.add_textbox(
                Inches(0.5), Inches(0.8), Inches(12.333), Inches(1)
            )
            title_frame = title_box.text_frame

            p = title_frame.paragraphs[0]
            p.text = content.title
            p.font.size = Pt(36)
            p.font.bold = True
            p.font.color.rgb = self._hex_to_rgb(self.theme.title_color)
            p.font.name = self.theme.font_family

        # 내용
        if content.content:
            content_box = slide.shapes.add_textbox(
                Inches(0.5), Inches(2), Inches(12.333), Inches(5)
            )
            content_frame = content_box.text_frame
            content_frame.word_wrap = True

            for i, text in enumerate(content.content):
                if i == 0:
                    p = content_frame.paragraphs[0]
                else:
                    p = content_frame.add_paragraph()

                p.text = text
                p.font.size = Pt(26)
                p.font.color.rgb = self._hex_to_rgb(self.theme.text_color)
                p.font.name = self.theme.font_family
                p.space_after = Pt(15)

    def _create_conclusion_slide(self, slide, content: SlideContent):
        """결론 슬라이드 생성"""
        # 제목
        title_box = slide.shapes.add_textbox(
            Inches(0.5), Inches(2.5), Inches(12.333), Inches(1.2)
        )
        title_frame = title_box.text_frame

        p = title_frame.paragraphs[0]
        p.text = content.title
        p.font.size = Pt(48)
        p.font.bold = True
        p.font.color.rgb = self._hex_to_rgb(self.theme.accent_color)
        p.font.name = self.theme.font_family
        p.alignment = PP_ALIGN.CENTER

        # 내용
        if content.content:
            content_box = slide.shapes.add_textbox(
                Inches(0.5), Inches(4), Inches(12.333), Inches(2.5)
            )
            content_frame = content_box.text_frame
            content_frame.word_wrap = True

            for i, text in enumerate(content.content):
                if i == 0:
                    p = content_frame.paragraphs[0]
                else:
                    p = content_frame.add_paragraph()

                p.text = text
                p.font.size = Pt(32)
                p.font.color.rgb = self._hex_to_rgb(self.theme.title_color)
                p.font.name = self.theme.font_family
                p.alignment = PP_ALIGN.CENTER
                p.space_after = Pt(10)

    def _add_decorative_line(self, slide, left, top, width):
        """장식선 추가"""
        line = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            left, top, width, Pt(4)
        )
        line.fill.solid()
        line.fill.fore_color.rgb = self._hex_to_rgb(self.theme.accent_color)
        line.line.fill.background()

    def create_simple_presentation(
        self,
        title: str,
        bible_references: List[str],
        key_points: List[str],
        output_path: str
    ) -> str:
        """간단한 PPT 생성 (Gemini 없이)"""
        self.prs = Presentation()
        self.prs.slide_width = Inches(13.333)
        self.prs.slide_height = Inches(7.5)

        # 타이틀 슬라이드
        self._create_slide(SlideContent(
            slide_type="title",
            title=title,
            content=[bible_references[0] if bible_references else ""],
        ))

        # 성경 구절 슬라이드들
        for ref in bible_references[:3]:
            self._create_slide(SlideContent(
                slide_type="bible",
                title="본문 말씀",
                content=[ref],
                bible_reference=ref,
            ))

        # 포인트 슬라이드들
        for i, point in enumerate(key_points[:7], 1):
            self._create_slide(SlideContent(
                slide_type="point",
                title=f"{i}. {point[:50]}",
                content=[point] if len(point) <= 100 else [point[:100] + "..."],
            ))

        # 결론 슬라이드
        self._create_slide(SlideContent(
            slide_type="conclusion",
            title="아멘",
            content=["감사합니다"],
        ))

        self.prs.save(output_path)
        return output_path


def create_ppt_generator(theme_name: str = "dark") -> PPTGenerator:
    """PPT 생성기 생성 헬퍼 함수"""
    generator = PPTGenerator()
    generator.set_theme(theme_name)
    return generator


if __name__ == "__main__":
    # 테스트
    generator = create_ppt_generator("dark")

    test_slides = [
        SlideContent(
            slide_type="title",
            title="믿음의 기초",
            content=["요한복음 3:16"],
        ),
        SlideContent(
            slide_type="bible",
            title="본문 말씀",
            content=["하나님이 세상을 이처럼 사랑하사 독생자를 주셨으니..."],
            bible_reference="요한복음 3:16",
        ),
        SlideContent(
            slide_type="point",
            title="1. 하나님의 사랑",
            content=["무조건적인 사랑", "희생적인 사랑", "영원한 사랑"],
        ),
    ]

    from dataclasses import dataclass
    from typing import List, Dict

    sermon = SermonStructure(
        main_title="믿음의 기초",
        bible_references=["요한복음 3:16"],
        introduction="오늘 말씀을 통해...",
        main_points=[],
        conclusion="아멘",
        key_phrases=["사랑", "믿음", "영생"],
        slides=test_slides,
    )

    output = generator.create_presentation(sermon, "test_output.pptx")
    print(f"테스트 PPT 생성: {output}")
