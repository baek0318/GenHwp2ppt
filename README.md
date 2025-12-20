# 설교 PPT 변환기

HWP 설교 원고를 PowerPoint 프레젠테이션으로 자동 변환하는 데스크탑 앱입니다.

## 주요 기능

- HWP 파일 파싱 및 텍스트 추출
- Gemini AI를 활용한 설교 구조 분석
- Firestore에서 성경 구절 자동 조회
- 다양한 테마의 PPT 자동 생성

## 요구 사항

- Python 3.13 이상
- macOS: `python-tk@3.13` 필요 (tkinter 지원)
- Firebase 서비스 계정 키 (`firebase-service-account.json`)
- Gemini API 키

## 설치 방법

### 1. 저장소 클론

```bash
git clone <repository-url>
cd GenHwp2ppt
```

### 2. Python 3.13 및 tkinter 설치 (macOS)

```bash
brew install python-tk@3.13
```

### 3. 가상환경 생성 및 활성화

```bash
python3.13 -m venv .venv
source .venv/bin/activate
```

### 4. 의존성 설치

```bash
pip install -r requirements.txt
```

### 5. 환경 설정

`.env` 파일을 생성하고 다음 내용을 추가합니다:

```env
# Gemini API 키 (Google AI Studio에서 발급)
GEMINI_API_KEY=your_api_key_here

# Gemini 모델 설정 (선택사항)
GEMINI_MODEL=gemini-2.0-flash
```

### 6. Firebase 설정

Firebase Console에서 서비스 계정 키를 다운로드하여 프로젝트 루트에 `firebase-service-account.json`으로 저장합니다.

## 실행 방법

### GUI 모드 (권장)

```bash
./run.sh
```

또는:

```bash
source .venv/bin/activate
python main.py
```

### CLI 모드

```bash
python main.py <hwp_file_path> [-o output.pptx] [-k api_key]
```

예시:
```bash
python main.py 설교원고.hwp -o 설교.pptx
```

## 사용 방법

1. 앱 실행 후 "파일 선택" 버튼으로 HWP 파일 선택
2. PPT 테마 선택 (다크, 라이트, 따뜻한, 자연, 로얄)
3. "분석하기" 버튼 클릭 → AI가 설교 구조 분석
4. 미리보기에서 분석 결과 확인
5. "PPT 생성" 버튼 클릭 → 저장 위치 선택

## 문제 해결

### tkinter 모듈 없음 오류 (macOS)

```bash
brew install python-tk@3.13
rm -rf .venv
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 라이선스

MIT License
