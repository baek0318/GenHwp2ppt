"""
설교 PPT 변환 데스크탑 앱 UI
CustomTkinter를 사용한 모던 UI
"""

import os
import sys
import platform
import threading
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Optional, Callable

import customtkinter as ctk

# 부모 디렉토리를 path에 추가
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.hwp_parser import HwpParser, ParsedContent
from src.gemini_service import GeminiService, SermonStructure
from src.bible_service import BibleService
from src.ppt_generator import PPTGenerator, PPTTheme

# 전역 테마 설정 (CTk 인스턴스 생성 전에 설정해야 함)
ctk.set_appearance_mode("light")  # "System", "Light", "Dark"
ctk.set_default_color_theme("blue")  # "blue", "green", "dark-blue"

# 플랫폼별 폰트 설정
if platform.system() == "Darwin":  # macOS
    DEFAULT_FONT_FAMILY = "AppleGothic"
elif platform.system() == "Windows":
    DEFAULT_FONT_FAMILY = "맑은 고딕"
else:  # Linux
    DEFAULT_FONT_FAMILY = "NanumGothic"


def create_font(size: int = 14, weight: str = "normal") -> ctk.CTkFont:
    """CTkFont 객체 생성 헬퍼 함수"""
    return ctk.CTkFont(family=DEFAULT_FONT_FAMILY, size=size, weight=weight)


class SettingsWindow(ctk.CTkToplevel):
    """설정 창 (모달)"""

    def __init__(self, parent, api_key: str, on_save: Callable):
        super().__init__(parent)

        self.title("설정")
        self.geometry("500x300")
        self.resizable(False, False)

        # 모달 창으로 설정
        self.transient(parent)
        self.grab_set()

        self.on_save = on_save

        # 폰트 정의
        self._label_font = create_font(size=14)
        self._small_font = create_font(size=11)

        # API 키 입력
        ctk.CTkLabel(
            self, text="Gemini API 키:", font=self._label_font
        ).pack(pady=(20, 5), padx=20, anchor="w")

        self.api_key_entry = ctk.CTkEntry(
            self, width=460, height=40, show="*",
            font=create_font(size=12)
        )
        self.api_key_entry.pack(pady=5, padx=20)
        self.api_key_entry.insert(0, api_key)

        # API 키 보기 토글
        self.show_key_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            self, text="API 키 표시",
            variable=self.show_key_var,
            command=self._toggle_show_key,
            font=create_font(size=12)
        ).pack(pady=5, padx=20, anchor="w")

        # 안내 문구
        ctk.CTkLabel(
            self,
            text="* Gemini API 키는 Google AI Studio에서 발급받을 수 있습니다.\n  https://makersuite.google.com/app/apikey",
            font=self._small_font,
            text_color=("gray50", "gray70")  # (light_mode, dark_mode)
        ).pack(pady=10, padx=20, anchor="w")

        # 저장 버튼
        ctk.CTkButton(
            self, text="저장", width=200, height=40,
            font=create_font(size=14, weight="bold"),
            command=self._save_settings
        ).pack(pady=20)

        # 창 중앙 정렬
        self.after(10, self._center_window)

    def _center_window(self):
        """부모 창 기준 중앙 정렬"""
        self.update_idletasks()
        parent = self.master
        x = parent.winfo_x() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

    def _toggle_show_key(self):
        if self.show_key_var.get():
            self.api_key_entry.configure(show="")
        else:
            self.api_key_entry.configure(show="*")

    def _save_settings(self):
        api_key = self.api_key_entry.get().strip()
        self.on_save(api_key)
        self.grab_release()
        self.destroy()


class SermonToPPTApp(ctk.CTk):
    """설교 PPT 변환 메인 앱"""

    def __init__(self):
        super().__init__()

        # 앱 설정
        self.title("설교 PPT 변환기")
        self.geometry("900x700")
        self.minsize(800, 600)

        # 폰트 정의 (CTkFont 객체 사용 - 동적 스케일링 지원)
        self._title_font = create_font(size=28, weight="bold")
        self._heading_font = create_font(size=14, weight="bold")
        self._label_font = create_font(size=14)
        self._body_font = create_font(size=12)
        self._small_font = create_font(size=11)
        self._button_font = create_font(size=14)
        self._button_bold_font = create_font(size=14, weight="bold")

        # 상태 변수
        self.hwp_file_path: Optional[str] = None
        self.parsed_content: Optional[ParsedContent] = None
        self.sermon_structure: Optional[SermonStructure] = None
        self.api_key = self._load_api_key()

        # 서비스 초기화 (Lazy loading for BibleService)
        self.bible_service: Optional[BibleService] = None
        self.ppt_generator = PPTGenerator()

        # UI 구성
        self._setup_ui()

    def _get_bible_service(self) -> BibleService:
        """BibleService Lazy Loading"""
        if self.bible_service is None:
            self.bible_service = BibleService()
        return self.bible_service

    def _load_api_key(self) -> str:
        """API 키 로드"""
        # 환경 변수에서 먼저 확인
        api_key = os.environ.get("GEMINI_API_KEY", "")
        if api_key:
            return api_key

        # 설정 파일에서 확인
        config_path = Path.home() / ".sermon_ppt_config"
        if config_path.exists():
            return config_path.read_text().strip()

        return ""

    def _save_api_key(self, api_key: str):
        """API 키 저장"""
        self.api_key = api_key
        config_path = Path.home() / ".sermon_ppt_config"
        config_path.write_text(api_key)

    def _setup_ui(self):
        """UI 구성"""
        # 메인 컨테이너
        self.main_frame = ctk.CTkFrame(self)
        self.main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # 헤더
        self._setup_header()

        # 파일 선택 영역
        self._setup_file_section()

        # 옵션 영역
        self._setup_options_section()

        # 미리보기 영역
        self._setup_preview_section()

        # 버튼 영역
        self._setup_buttons_section()

        # 상태바
        self._setup_status_bar()

    def _setup_header(self):
        """헤더 설정"""
        header_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        header_frame.pack(fill="x", pady=(0, 20))

        # 제목
        ctk.CTkLabel(
            header_frame,
            text="설교 PPT 변환기",
            font=self._title_font
        ).pack(side="left")

        # 설정 버튼
        ctk.CTkButton(
            header_frame,
            text="⚙ 설정",
            width=80,
            font=self._body_font,
            command=self._open_settings
        ).pack(side="right")

    def _setup_file_section(self):
        """파일 선택 영역"""
        file_frame = ctk.CTkFrame(self.main_frame)
        file_frame.pack(fill="x", pady=10)

        ctk.CTkLabel(
            file_frame, text="HWP 파일:", font=self._label_font
        ).pack(side="left", padx=10, pady=15)

        self.file_path_label = ctk.CTkLabel(
            file_frame,
            text="파일을 선택해주세요",
            font=self._body_font,
            text_color=("gray50", "gray70")  # (light_mode, dark_mode)
        )
        self.file_path_label.pack(side="left", padx=10, expand=True, fill="x")

        ctk.CTkButton(
            file_frame,
            text="📂 파일 선택",
            width=120,
            font=self._body_font,
            command=self._select_file
        ).pack(side="right", padx=10, pady=10)

    def _setup_options_section(self):
        """옵션 영역"""
        options_frame = ctk.CTkFrame(self.main_frame)
        options_frame.pack(fill="x", pady=10)

        # 테마 선택
        theme_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        theme_frame.pack(fill="x", padx=10, pady=10)

        ctk.CTkLabel(
            theme_frame, text="PPT 테마:", font=self._label_font
        ).pack(side="left", padx=(0, 10))

        self.theme_var = ctk.StringVar(value="dark")
        themes = ["dark", "light", "warm", "nature", "royal"]
        theme_names = ["다크", "라이트", "따뜻한", "자연", "로얄"]

        for theme, name in zip(themes, theme_names):
            ctk.CTkRadioButton(
                theme_frame,
                text=name,
                variable=self.theme_var,
                value=theme,
                font=self._body_font
            ).pack(side="left", padx=10)

        # AI 분석 옵션
        ai_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        ai_frame.pack(fill="x", padx=10, pady=10)

        self.use_ai_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            ai_frame,
            text="Gemini AI로 설교 구조 분석 (권장)",
            variable=self.use_ai_var,
            font=self._body_font
        ).pack(side="left")

        self.fetch_bible_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            ai_frame,
            text="성경 구절 자동 조회",
            variable=self.fetch_bible_var,
            font=self._body_font
        ).pack(side="left", padx=(30, 0))

    def _setup_preview_section(self):
        """미리보기 영역"""
        preview_frame = ctk.CTkFrame(self.main_frame)
        preview_frame.pack(fill="both", expand=True, pady=10)

        ctk.CTkLabel(
            preview_frame,
            text="분석 결과 미리보기",
            font=self._heading_font
        ).pack(anchor="w", padx=10, pady=(10, 5))

        self.preview_text = ctk.CTkTextbox(
            preview_frame,
            font=self._body_font,
            wrap="word",
            activate_scrollbars=True
        )
        self.preview_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.preview_text.insert("1.0", "HWP 파일을 선택하면 분석 결과가 여기에 표시됩니다.")
        self.preview_text.configure(state="disabled")

    def _setup_buttons_section(self):
        """버튼 영역"""
        button_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        button_frame.pack(fill="x", pady=10)

        # 분석 버튼
        self.analyze_btn = ctk.CTkButton(
            button_frame,
            text="🔍 분석하기",
            width=150,
            height=45,
            font=self._button_font,
            command=self._analyze_file
        )
        self.analyze_btn.pack(side="left", padx=5)

        # PPT 생성 버튼 (테마 호환 색상 튜플 사용)
        self.generate_btn = ctk.CTkButton(
            button_frame,
            text="📊 PPT 생성",
            width=150,
            height=45,
            font=self._button_bold_font,
            fg_color=("#28a745", "#218838"),  # (light_mode, dark_mode)
            hover_color=("#218838", "#1e7e34"),
            command=self._generate_ppt
        )
        self.generate_btn.pack(side="left", padx=5)
        self.generate_btn.configure(state="disabled")

        # 진행 표시
        self.progress_bar = ctk.CTkProgressBar(button_frame, width=300, mode="determinate")
        self.progress_bar.pack(side="right", padx=10)
        self.progress_bar.set(0)

    def _setup_status_bar(self):
        """상태바"""
        self.status_label = ctk.CTkLabel(
            self.main_frame,
            text="준비됨",
            font=self._small_font,
            text_color=("gray50", "gray70")  # (light_mode, dark_mode)
        )
        self.status_label.pack(anchor="w", pady=(5, 0))

    def _open_settings(self):
        """설정 창 열기"""
        SettingsWindow(self, self.api_key, self._save_api_key)

    def _select_file(self):
        """파일 선택"""
        file_path = filedialog.askopenfilename(
            title="HWP 파일 선택",
            filetypes=[
                ("HWP 파일", "*.hwp"),
                ("HWPX 파일", "*.hwpx"),
                ("모든 파일", "*.*")
            ]
        )

        if file_path:
            self.hwp_file_path = file_path
            self.file_path_label.configure(
                text=os.path.basename(file_path),
                text_color=("gray14", "gray84")  # (light_mode, dark_mode) - 기본 텍스트 색상
            )
            self._update_status(f"파일 선택됨: {os.path.basename(file_path)}")
            self.generate_btn.configure(state="disabled")
            self.parsed_content = None
            self.sermon_structure = None

    def _analyze_file(self):
        """파일 분석"""
        if not self.hwp_file_path:
            messagebox.showwarning("경고", "먼저 HWP 파일을 선택해주세요.")
            return

        if self.use_ai_var.get() and not self.api_key:
            messagebox.showwarning(
                "경고",
                "AI 분석을 사용하려면 설정에서 Gemini API 키를 입력해주세요."
            )
            return

        # 비동기 처리
        self._update_status("분석 중...")
        self.analyze_btn.configure(state="disabled")
        self.progress_bar.set(0)

        thread = threading.Thread(target=self._analyze_file_thread)
        thread.start()

    def _analyze_file_thread(self):
        """파일 분석 스레드"""
        try:
            # HWP 파싱
            self._update_progress(0.2)
            self._update_status("HWP 파일 파싱 중...")

            parser = HwpParser(self.hwp_file_path)
            self.parsed_content = parser.parse()

            self._update_progress(0.4)

            # 성경 구절 조회
            if self.fetch_bible_var.get() and self.parsed_content.bible_references:
                self._update_status("성경 구절 조회 중...")
                bible_service = self._get_bible_service()
                for ref in self.parsed_content.bible_references:
                    bible_service.get_verse(ref)

            self._update_progress(0.6)

            # AI 분석
            if self.use_ai_var.get() and self.api_key:
                self._update_status("AI 분석 중...")
                gemini = GeminiService(self.api_key)
                self.sermon_structure = gemini.analyze_sermon(
                    self.parsed_content.full_text,
                    self.parsed_content.bold_texts,
                    self.parsed_content.bible_references,
                    self.parsed_content.title
                )
            else:
                # AI 없이 기본 구조 생성
                self.sermon_structure = self._create_basic_structure()

            self._update_progress(1.0)

            # UI 업데이트
            self.after(0, self._update_preview)
            self.after(0, lambda: self.generate_btn.configure(state="normal"))
            self.after(0, lambda: self._update_status("분석 완료!"))

        except Exception as e:
            self.after(0, lambda: messagebox.showerror("오류", f"분석 중 오류 발생:\n{str(e)}"))
            self.after(0, lambda: self._update_status("분석 실패"))

        finally:
            self.after(0, lambda: self.analyze_btn.configure(state="normal"))

    def _create_basic_structure(self) -> SermonStructure:
        """기본 설교 구조 생성 (AI 없이)"""
        from src.gemini_service import SlideContent

        slides = []

        # 타이틀 슬라이드
        slides.append(SlideContent(
            slide_type="title",
            title=self.parsed_content.title or "설교",
            content=[self.parsed_content.bible_references[0]] if self.parsed_content.bible_references else []
        ))

        # 성경 구절 슬라이드
        bible_service = self._get_bible_service()
        for ref in self.parsed_content.bible_references[:3]:
            verse = bible_service.get_verse(ref)
            slides.append(SlideContent(
                slide_type="bible",
                title="본문 말씀",
                content=[verse.text if verse else ref],
                bible_reference=ref
            ))

        # 볼드 텍스트로 포인트 슬라이드
        for i, bold in enumerate(self.parsed_content.bold_texts[:5], 1):
            slides.append(SlideContent(
                slide_type="point",
                title=f"{i}. {bold[:40]}..." if len(bold) > 40 else f"{i}. {bold}",
                content=[bold]
            ))

        # 결론 슬라이드
        slides.append(SlideContent(
            slide_type="conclusion",
            title="아멘",
            content=["감사합니다"]
        ))

        return SermonStructure(
            main_title=self.parsed_content.title or "설교",
            bible_references=self.parsed_content.bible_references,
            introduction="",
            main_points=[],
            conclusion="",
            key_phrases=self.parsed_content.bold_texts[:10],
            slides=slides
        )

    def _update_preview(self):
        """미리보기 업데이트"""
        self.preview_text.configure(state="normal")
        self.preview_text.delete("1.0", "end")

        if self.sermon_structure:
            preview = f"제목: {self.sermon_structure.main_title}\n\n"
            preview += f"성경 구절: {', '.join(self.sermon_structure.bible_references)}\n\n"
            preview += f"슬라이드 수: {len(self.sermon_structure.slides)}개\n\n"
            preview += "--- 슬라이드 구성 ---\n\n"

            for i, slide in enumerate(self.sermon_structure.slides, 1):
                preview += f"{i}. [{slide.slide_type}] {slide.title}\n"
                if slide.content:
                    for content in slide.content[:2]:
                        preview += f"   • {content[:50]}{'...' if len(content) > 50 else ''}\n"
                preview += "\n"

            preview += "--- 핵심 문구 ---\n\n"
            for phrase in self.sermon_structure.key_phrases[:5]:
                preview += f"• {phrase}\n"

        elif self.parsed_content:
            preview = f"제목: {self.parsed_content.title}\n\n"
            preview += f"성경 구절: {', '.join(self.parsed_content.bible_references)}\n\n"
            preview += f"강조 텍스트 수: {len(self.parsed_content.bold_texts)}개\n\n"
            preview += "--- 강조 텍스트 ---\n\n"
            for bold in self.parsed_content.bold_texts[:10]:
                preview += f"• {bold[:80]}{'...' if len(bold) > 80 else ''}\n"

        self.preview_text.insert("1.0", preview)
        self.preview_text.configure(state="disabled")

    def _generate_ppt(self):
        """PPT 생성"""
        if not self.sermon_structure:
            messagebox.showwarning("경고", "먼저 파일을 분석해주세요.")
            return

        # 저장 경로 선택
        default_name = os.path.splitext(os.path.basename(self.hwp_file_path))[0] + ".pptx"
        output_path = filedialog.asksaveasfilename(
            title="PPT 저장",
            defaultextension=".pptx",
            initialfile=default_name,
            filetypes=[("PowerPoint 파일", "*.pptx")]
        )

        if not output_path:
            return

        # 비동기 생성
        self._update_status("PPT 생성 중...")
        self.generate_btn.configure(state="disabled")

        thread = threading.Thread(target=self._generate_ppt_thread, args=(output_path,))
        thread.start()

    def _generate_ppt_thread(self, output_path: str):
        """PPT 생성 스레드"""
        try:
            self._update_progress(0.3)

            # 테마 설정
            self.ppt_generator.set_theme(self.theme_var.get())

            self._update_progress(0.6)

            # PPT 생성
            self.ppt_generator.create_presentation(self.sermon_structure, output_path)

            self._update_progress(1.0)

            self.after(0, lambda: messagebox.showinfo(
                "완료",
                f"PPT가 생성되었습니다!\n\n{output_path}"
            ))
            self.after(0, lambda: self._update_status(f"PPT 생성 완료: {os.path.basename(output_path)}"))

        except Exception as e:
            self.after(0, lambda: messagebox.showerror("오류", f"PPT 생성 중 오류 발생:\n{str(e)}"))
            self.after(0, lambda: self._update_status("PPT 생성 실패"))

        finally:
            self.after(0, lambda: self.generate_btn.configure(state="normal"))

    def _update_status(self, message: str):
        """상태 업데이트"""
        self.after(0, lambda: self.status_label.configure(text=message))

    def _update_progress(self, value: float):
        """진행바 업데이트"""
        self.after(0, lambda: self.progress_bar.set(value))


def main():
    """앱 실행"""
    app = SermonToPPTApp()
    app.mainloop()


if __name__ == "__main__":
    main()
