"""
OCR 처리 흐름:
  1. UpstageDocumentParseLoader → 문서 디지털화 (OCR 텍스트 추출)
  2. ChatUpstage (solar-pro) → 구조화 JSON 변환
"""
import json
import os
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_upstage import ChatUpstage, UpstageDocumentParseLoader

_SYSTEM_PROMPT = """\
You are a receipt parser. Extract all data from the receipt text and return ONLY a valid JSON object with no markdown, no explanation.

Return exactly this JSON structure (use null for unknown/missing values):
{
  "store_name": "string",
  "receipt_date": "YYYY-MM-DD",
  "receipt_time": "HH:MM or null",
  "category": "식료품 or 외식 or 카페 or 교통 or 의료 or 쇼핑 or 생활 or 기타",
  "items": [
    {"name": "string", "quantity": 1, "unit_price": 0, "total_price": 0}
  ],
  "subtotal": 0,
  "discount": 0,
  "tax": 0,
  "total_amount": 0,
  "payment_method": "신용카드 or 체크카드 or 현금 or 기타"
}

Rules:
- All monetary values must be plain numbers (no currency symbols, no commas)
- receipt_date must be YYYY-MM-DD; if unknown use today's date
- Infer category from store type (e.g. 스타벅스→카페, 이마트→식료품, 올리브영→쇼핑)
- Return ONLY the JSON object, nothing else
"""


def parse_receipt(file_path: str) -> dict:
    """
    영수증 파일을 OCR + LLM으로 파싱하여 구조화 JSON 반환.

    Args:
        file_path: 업로드된 파일의 로컬 경로

    Returns:
        구조화된 지출 데이터 dict (id, created_at 포함)

    Raises:
        ValueError: OCR 텍스트 추출 실패
        json.JSONDecodeError: LLM 응답 JSON 파싱 실패
    """
    ext = Path(file_path).suffix.lower()
    ocr_mode = "auto" if ext == ".pdf" else "force"

    # ── Step 1: Upstage Document Digitization (OCR) ──────────────────────────
    loader = UpstageDocumentParseLoader(
        file_path,
        api_key=os.getenv("UPSTAGE_API_KEY"),
        ocr=ocr_mode,
        output_format="text",
        split="none",
    )
    docs = loader.load()
    raw_text = "\n".join(doc.page_content for doc in docs).strip()

    if not raw_text:
        raise ValueError("영수증에서 텍스트를 추출할 수 없습니다. 이미지 품질을 확인해 주세요.")

    # ── Step 2: ChatUpstage → Structured JSON ────────────────────────────────
    llm = ChatUpstage(
        api_key=os.getenv("UPSTAGE_API_KEY"),
        model="solar-pro",
    )
    response = llm.invoke([
        SystemMessage(content=_SYSTEM_PROMPT),
        HumanMessage(content=f"Parse this receipt:\n\n{raw_text}"),
    ])

    # 마크다운 코드 블록 제거 후 JSON 파싱
    text = response.content.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.MULTILINE).strip()
    parsed: dict = json.loads(text)

    # ── Step 3: 메타데이터 주입 ────────────────────────────────────────────────
    parsed["id"] = str(uuid.uuid4())
    parsed["created_at"] = datetime.now(timezone.utc).isoformat()
    parsed["raw_image_path"] = f"uploads/{Path(file_path).name}"

    # 누락 필드 기본값
    for field in ("subtotal", "discount", "tax"):
        if not isinstance(parsed.get(field), (int, float)):
            parsed[field] = 0

    if not parsed.get("items"):
        parsed["items"] = []

    return parsed
