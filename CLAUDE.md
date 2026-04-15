# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## 프로젝트 개요

영수증(이미지/PDF)을 업로드하면 **Upstage Vision LLM**이 자동으로 파싱·구조화하여 지출 데이터로 변환하는 경량 웹 앱입니다. DB 없이 `expenses.json` 파일로 데이터를 관리하며, 1일 스프린트 기준으로 개발됩니다.

---

## 기술 스택

| 구분 | 기술 |
|------|------|
| 프론트엔드 | React v18+, Vite v5+, TailwindCSS v3+, Axios v1+ |
| 백엔드 | Python FastAPI v0.111+, LangChain v0.2+ |
| OCR LLM | Upstage `document-digitization-vision` (Vision LLM) |
| 이미지 처리 | Pillow, pdf2image |
| 데이터 저장 | `backend/data/expenses.json` (JSON 파일, DB 미사용) |
| 배포 | Vercel (프론트 Static + 백엔드 Serverless) |

---

## 디렉토리 구조

```
receipt-tracker/
├── frontend/
│   ├── src/
│   │   ├── pages/          # Dashboard, UploadPage, ExpenseDetail
│   │   ├── components/     # Badge, Modal, Toast 등 공용 컴포넌트
│   │   └── api/            # Axios 인스턴스 및 API 호출 함수
│   ├── package.json
│   └── vite.config.js
├── backend/
│   ├── main.py             # FastAPI 앱 진입점
│   ├── routers/            # API 라우터 모듈
│   ├── services/           # LangChain + Upstage OCR 로직
│   ├── data/
│   │   └── expenses.json   # 지출 데이터 영속 저장소
│   └── requirements.txt
├── images/                 # 테스트용 영수증 샘플 이미지 (OCR 검증용)
│   └── ui/                 # UI 목업 스크린샷
├── vercel.json             # Vercel 라우팅 설정
├── .env                    # 로컬 환경변수 (UPSTAGE_API_KEY 등)
└── PRD_영수증_지출관리앱.md  # 제품 요구사항 문서
```

---

## 개발 환경 설정 및 실행

### 백엔드 (FastAPI)

```bash
cd backend
python -m venv venv
source venv/Scripts/activate   # Windows
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### 프론트엔드 (React + Vite)

```bash
cd frontend
npm install
npm run dev          # 개발 서버 (기본 포트 5173)
npm run build        # 프로덕션 빌드
npm run preview      # 빌드 결과 미리보기
```

---

## 환경변수

| 변수명 | 설명 | 위치 |
|--------|------|------|
| `UPSTAGE_API_KEY` | Upstage Document AI 인증 키 | `.env` / Vercel |
| `VITE_API_BASE_URL` | 백엔드 API 기본 URL (프론트 빌드 시 주입) | `.env` / Vercel |
| `DATA_FILE_PATH` | expenses.json 저장 경로 (백엔드) | Vercel |

---

## API 엔드포인트

| 메서드 | URL | 설명 |
|--------|-----|------|
| `POST` | `/api/upload` | 영수증 업로드 + Upstage OCR 파싱 → 결과 JSON 반환 |
| `GET` | `/api/expenses` | 전체 지출 목록 조회 (쿼리: `?from=&to=` 날짜 필터) |
| `DELETE` | `/api/expenses/{id}` | 특정 지출 항목 삭제 |
| `PUT` | `/api/expenses/{id}` | 지출 항목 수정 |
| `GET` | `/api/summary` | 합계 통계 (쿼리: `?month=`) |

---

## 데이터 스키마 (expenses.json)

```json
{
  "id": "uuid-v4",
  "created_at": "ISO 8601",
  "store_name": "가게명",
  "receipt_date": "YYYY-MM-DD",
  "receipt_time": "HH:MM",
  "category": "식료품|외식|교통|의료|쇼핑|...",
  "items": [
    { "name": "품목명", "quantity": 1, "unit_price": 1000, "total_price": 1000 }
  ],
  "subtotal": 0,
  "discount": 0,
  "tax": 0,
  "total_amount": 0,
  "payment_method": "신용카드|현금|...",
  "raw_image_path": "uploads/filename.jpg"
}
```

---

## OCR 처리 흐름 (백엔드 핵심 로직)

```
POST /api/upload
  → 파일 수신 (JPG/PNG/PDF, 최대 10MB)
  → PIL / pdf2image → Base64 인코딩
  → LangChain Chain 실행
       └─► ChatUpstage(document-digitization-vision)
            System: "JSON 형식으로만 응답"
            User: Base64 이미지 + 추출 지시문
  → LangChain OutputParser → 구조화 JSON
  → expenses.json에 append 저장
  → 파싱 결과 반환
```

---

## 주요 설계 결정 및 제약사항

- **Vercel 서버리스 파일 시스템 미지속 문제**: Vercel 배포 시 `expenses.json`이 요청마다 초기화될 수 있음. 로컬 개발은 파일 시스템으로, 프로덕션 배포 시에는 Vercel KV(Redis) 또는 Railway/Render 등 일반 서버 배포로 전환 권장.
- **지원 형식**: JPG, PNG, PDF만 지원 (최대 10MB). 서버 측에서도 재검증 필요.
- **OCR 대상**: 한국어·영어 영수증만 지원.
- **인증 없음**: 1차 범위에서 로그인 제외. API URL 비공개로 최소 보안 유지.
- **단일 사용자**: 동시 접속 1인 기준 MVP.

---

## 테스트용 샘플 영수증

`images/` 폴더에 OCR 검증용 샘플 파일이 있습니다:

- `01_emart.png`, `02_starbucks.png`, `03_cu.jpg`, `03_lotte_depart.png`
- `04_lotteria.png`, `05_ikea.png`, `06_uniqlo.png`
- `07_cgv.png`, `08_megabox.png`
- `09_medical.png`, `10_medical.png`, `11_taxi.png`
- `GS25편의점_영수증.pdf` (PDF 테스트용)
