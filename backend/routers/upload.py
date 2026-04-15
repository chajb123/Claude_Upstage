import json
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from services.expense_service import create
from services.ocr_service import parse_receipt

router = APIRouter()

_UPLOAD_DIR = Path(__file__).parent.parent / "uploads"
_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

_MAX_SIZE = 10 * 1024 * 1024  # 10 MB
_ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".pdf"}
_ALLOWED_MIME = {"image/jpeg", "image/jpg", "image/png", "application/pdf"}


@router.post("/api/upload", status_code=201)
async def upload_receipt(file: UploadFile = File(...)):
    """
    영수증 파일 업로드 → Upstage OCR 파싱 → expenses.json 저장 → 결과 반환
    """
    # ── 파일 형식 검증 ────────────────────────────────────────────────────────
    ext = Path(file.filename or "").suffix.lower()
    if ext not in _ALLOWED_EXT:
        raise HTTPException(
            status_code=400,
            detail=f"지원하지 않는 파일 형식입니다. JPG, PNG, PDF만 허용됩니다. (받은 형식: {ext or '없음'})",
        )

    # ── 파일 읽기 및 크기 검증 ────────────────────────────────────────────────
    content = await file.read()
    if len(content) > _MAX_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"파일 크기({len(content) // 1024 // 1024}MB)가 10MB 제한을 초과합니다.",
        )

    # ── 임시 저장 ─────────────────────────────────────────────────────────────
    save_name = f"{uuid.uuid4()}{ext}"
    save_path = _UPLOAD_DIR / save_name
    save_path.write_bytes(content)

    # ── OCR 파싱 → 저장 ───────────────────────────────────────────────────────
    try:
        parsed = parse_receipt(str(save_path))
        saved = create(parsed)
        return JSONResponse(content=saved, status_code=201)

    except ValueError as exc:
        save_path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=str(exc))

    except json.JSONDecodeError:
        save_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=422,
            detail="LLM이 유효한 JSON을 반환하지 않았습니다. 잠시 후 다시 시도해 주세요.",
        )

    except Exception as exc:
        save_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=500,
            detail=f"OCR 처리 중 오류가 발생했습니다: {exc}",
        )
