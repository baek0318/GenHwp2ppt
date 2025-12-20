"""
Gemini API 연동 모듈 (google-genai 기반)
설교 원고를 분석하고 PPT에 적합한 내용으로 구조화합니다.
"""

import os
from typing import List, Dict, Optional
from dataclasses import dataclass
import json
import re


@dataclass
class SlideContent:
    """슬라이드 콘텐츠"""
    slide_type: str  # 'title', 'bible', 'point', 'content', 'conclusion'
    title: str
    content: List[str]
    bible_reference: Optional[str] = None
    notes: str = ""


@dataclass
class SermonStructure:
    """설교 구조"""
    main_title: str
    bible_references: List[str]
    introduction: str
    main_points: List[Dict[str, any]]
    conclusion: str
    key_phrases: List[str]
    slides: List[SlideContent]


class GeminiService:
    """Gemini API 서비스 (google-genai 기반)"""

    DEFAULT_MODEL = "gemini-2.0-flash"

    def __init__(self, api_key: str, model_name: str = None):
        self.api_key = api_key
        self.model_name = model_name or os.environ.get('GEMINI_MODEL', self.DEFAULT_MODEL)
        self.client = None
        self._initialize()

    def _initialize(self):
        """Gemini 클라이언트 초기화"""
        try:
            from google import genai
            self.client = genai.Client(api_key=self.api_key)
        except ImportError:
            raise ImportError("google-genai 패키지를 설치해주세요: pip install google-genai")
        except Exception as e:
            raise Exception(f"Gemini API 초기화 실패: {str(e)}")

    def analyze_sermon(
        self,
        full_text: str,
        bold_texts: List[str],
        bible_references: List[str],
        title: str = ""
    ) -> SermonStructure:
        """설교 원고를 분석하여 구조화된 데이터로 변환"""

        prompt = f"""당신은 설교 원고를 분석하여 PPT 프레젠테이션용으로 구조화하는 전문가입니다.

다음 설교 원고를 분석하여 PPT 슬라이드에 적합한 구조로 변환해주세요.

## 설교 원고:
{full_text[:8000]}

## 강조된 텍스트 (볼드 처리된 부분):
{chr(10).join(bold_texts[:30]) if bold_texts else '없음'}

## 발견된 성경 구절 참조:
{chr(10).join(bible_references) if bible_references else '없음'}

## 원고 제목:
{title if title else '제목 없음'}

---

다음 JSON 형식으로 응답해주세요:

```json
{{
    "main_title": "설교 제목",
    "bible_references": ["요한복음 3:16", "로마서 8:28"],
    "introduction": "설교 서론 요약 (1-2문장)",
    "main_points": [
        {{
            "number": 1,
            "title": "첫 번째 포인트 제목",
            "content": "핵심 내용 요약",
            "sub_points": ["세부 포인트1", "세부 포인트2"]
        }}
    ],
    "conclusion": "결론 요약 (1-2문장)",
    "key_phrases": ["핵심 문구1", "핵심 문구2", "핵심 문구3"],
    "slides": [
        {{
            "slide_type": "title",
            "title": "메인 제목",
            "content": ["부제목 또는 성경 구절"],
            "bible_reference": null,
            "notes": "발표자 노트"
        }},
        {{
            "slide_type": "bible",
            "title": "본문 말씀",
            "content": ["성경 구절 텍스트"],
            "bible_reference": "요한복음 3:16",
            "notes": ""
        }},
        {{
            "slide_type": "point",
            "title": "1. 첫 번째 포인트",
            "content": ["핵심 내용 1", "핵심 내용 2"],
            "bible_reference": null,
            "notes": ""
        }}
    ]
}}
```

주의사항:
1. 슬라이드는 10-15개 정도가 적당합니다
2. 각 슬라이드의 content는 3-5개 이하의 간결한 문장으로
3. 강조된 텍스트(볼드)를 우선적으로 key_phrases에 포함
4. 성경 구절은 반드시 별도 슬라이드로 만들어주세요
5. slide_type은 'title', 'bible', 'point', 'content', 'conclusion' 중 하나
6. JSON만 출력하고 다른 설명은 하지 마세요
"""

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            result_text = response.text

            # JSON 추출
            json_match = re.search(r'```json\s*(.*?)\s*```', result_text, re.DOTALL)
            if json_match:
                json_str = json_match.group(1)
            else:
                # JSON 블록 없이 직접 JSON인 경우
                json_str = result_text.strip()
                if json_str.startswith('```'):
                    json_str = re.sub(r'^```\w*\n?', '', json_str)
                    json_str = re.sub(r'\n?```$', '', json_str)

            data = json.loads(json_str)

            # SlideContent 객체 리스트 생성
            slides = []
            for slide_data in data.get('slides', []):
                slides.append(SlideContent(
                    slide_type=slide_data.get('slide_type', 'content'),
                    title=slide_data.get('title', ''),
                    content=slide_data.get('content', []),
                    bible_reference=slide_data.get('bible_reference'),
                    notes=slide_data.get('notes', '')
                ))

            return SermonStructure(
                main_title=data.get('main_title', title or '설교'),
                bible_references=data.get('bible_references', bible_references),
                introduction=data.get('introduction', ''),
                main_points=data.get('main_points', []),
                conclusion=data.get('conclusion', ''),
                key_phrases=data.get('key_phrases', bold_texts[:10]),
                slides=slides
            )

        except json.JSONDecodeError as e:
            # JSON 파싱 실패시 기본 구조 생성
            return self._create_default_structure(full_text, bold_texts, bible_references, title)
        except Exception as e:
            raise Exception(f"Gemini API 호출 실패: {str(e)}")

    def _create_default_structure(
        self,
        full_text: str,
        bold_texts: List[str],
        bible_references: List[str],
        title: str
    ) -> SermonStructure:
        """기본 구조 생성 (API 실패시 폴백)"""
        paragraphs = [p.strip() for p in full_text.split('\n') if p.strip()]

        slides = [
            SlideContent(
                slide_type='title',
                title=title or '설교',
                content=[bible_references[0] if bible_references else ''],
                notes=''
            )
        ]

        # 성경 구절 슬라이드
        for ref in bible_references[:3]:
            slides.append(SlideContent(
                slide_type='bible',
                title='본문 말씀',
                content=[ref],
                bible_reference=ref,
                notes=''
            ))

        # 볼드 텍스트로 포인트 슬라이드 생성
        for i, bold in enumerate(bold_texts[:5], 1):
            slides.append(SlideContent(
                slide_type='point',
                title=f'{i}. {bold[:50]}',
                content=[bold] if len(bold) <= 100 else [bold[:100] + '...'],
                notes=''
            ))

        # 결론 슬라이드
        slides.append(SlideContent(
            slide_type='conclusion',
            title='결론',
            content=['아멘'],
            notes=''
        ))

        return SermonStructure(
            main_title=title or '설교',
            bible_references=bible_references,
            introduction=paragraphs[0] if paragraphs else '',
            main_points=[],
            conclusion=paragraphs[-1] if paragraphs else '',
            key_phrases=bold_texts[:10],
            slides=slides
        )

    def extract_key_points(self, text: str, max_points: int = 5) -> List[str]:
        """텍스트에서 핵심 포인트 추출"""
        prompt = f"""다음 설교 텍스트에서 가장 중요한 핵심 포인트 {max_points}개를 추출해주세요.
각 포인트는 한 문장으로 간결하게 작성해주세요.

텍스트:
{text[:4000]}

JSON 배열 형식으로만 응답해주세요:
["포인트1", "포인트2", ...]
"""
        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            result = response.text.strip()

            # JSON 추출
            if '```' in result:
                result = re.search(r'```(?:json)?\s*(.*?)\s*```', result, re.DOTALL)
                result = result.group(1) if result else '[]'

            return json.loads(result)
        except Exception:
            return []

    def enhance_slide_content(self, content: str, slide_type: str) -> str:
        """슬라이드 콘텐츠 개선"""
        prompt = f"""다음 설교 슬라이드 내용을 PPT에 적합하도록 간결하고 임팩트있게 다듬어주세요.
슬라이드 타입: {slide_type}
원본 내용: {content}

규칙:
1. 한 줄에 10단어 이내
2. 핵심 메시지만 남기기
3. 불필요한 접속사/조사 제거
4. 임팩트있는 표현으로 변경

개선된 내용만 출력 (설명 없이):"""

        try:
            response = self.client.models.generate_content(
                model=self.model_name,
                contents=prompt
            )
            return response.text.strip()
        except Exception:
            return content


def create_gemini_service(api_key: str, model_name: str = None) -> GeminiService:
    """Gemini 서비스 생성 헬퍼 함수"""
    return GeminiService(api_key, model_name)


if __name__ == "__main__":
    # 테스트
    api_key = os.environ.get('GEMINI_API_KEY', '')
    model_name = os.environ.get('GEMINI_MODEL', GeminiService.DEFAULT_MODEL)
    if api_key:
        service = GeminiService(api_key)
        print(f"Gemini 서비스 초기화 성공 (모델: {service.model_name})")
    else:
        print("GEMINI_API_KEY 환경 변수를 설정해주세요")
