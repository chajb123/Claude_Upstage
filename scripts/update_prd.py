#!/usr/bin/env python3
"""
PRD 자동 업데이트 스크립트
Claude Code Stop 훅에서 호출됩니다.
파일 시스템 상태를 분석하여 PRD_영수증_지출관리앱.md 를 자동 업데이트합니다.

업데이트 항목:
  - Phase 완료 기준 체크박스 ([ ] → [x])
  - 기술 스택 버전 (requirements.txt 기준)
  - Phase 작업 목록 완료 표시
"""

import os
import re
import sys
import json

PROJECT_DIR = os.path.normpath(os.path.join(os.path.dirname(__file__), ".."))
PRD_PATH    = os.path.join(PROJECT_DIR, "PRD_영수증_지출관리앱.md")
REQ_PATH    = os.path.join(PROJECT_DIR, "backend", "requirements.txt")


# ────────────────────────────────────────────────
# 헬퍼
# ────────────────────────────────────────────────

def p(*parts):
    """PROJECT_DIR 기준 경로 존재 여부"""
    return os.path.exists(os.path.join(PROJECT_DIR, *parts))

def d(*parts):
    """PROJECT_DIR 기준 디렉토리 존재 여부"""
    return os.path.isdir(os.path.join(PROJECT_DIR, *parts))

def check(content: str, old: str) -> str:
    """'- [ ] 텍스트' → '- [x] 텍스트' 로 변환 (이미 체크된 경우 무시)"""
    checked = old.replace("- [ ]", "- [x]", 1)
    if old in content:
        return content.replace(old, checked, 1)
    return content


# ────────────────────────────────────────────────
# 기술 스택 버전 업데이트
# ────────────────────────────────────────────────

def get_versions() -> dict:
    """requirements.txt 에서 패키지 버전 읽기"""
    versions = {}
    if not os.path.exists(REQ_PATH):
        return versions
    with open(REQ_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            m = re.match(r"^([\w\-]+(?:\[[\w,]+\])?)[=~>]+([^\s]+)", line)
            if m:
                pkg = m.group(1).split("[")[0].lower()  # uvicorn[standard] → uvicorn
                ver = m.group(2)
                versions[pkg] = ver
    return versions


def update_versions(content: str, versions: dict) -> str:
    """PRD 코드블록 내 requirements.txt 섹션과 기술 스택 표 버전 업데이트"""
    # 코드블록 내 패키지 버전 업데이트
    pkg_map = {
        "fastapi":            "fastapi",
        "uvicorn":            "uvicorn[standard]",
        "python-multipart":   "python-multipart",
        "langchain":          "langchain",
        "langchain-upstage":  "langchain-upstage",
        "pillow":             "pillow",
        "pdf2image":          "pdf2image",
        "python-dotenv":      "python-dotenv",
    }
    for pkg_key, pkg_display in pkg_map.items():
        if pkg_key not in versions:
            continue
        ver = versions[pkg_key]
        # 코드블록 안의 'package==old_version' 패턴 교체
        pattern = rf"(?m)^({re.escape(pkg_display)})[=~>]+[\d.]+"
        replacement = rf"\g<1>=={ver}"
        content = re.sub(pattern, replacement, content, flags=re.IGNORECASE)
        # pillow>=old 형태 교체
        pattern2 = rf"(?m)^({re.escape(pkg_display)})>=[\d.]+"
        content = re.sub(pattern2, replacement, content, flags=re.IGNORECASE)

    # 기술 스택 표: 'FastAPI | v0.111+' 형태 업데이트
    if "fastapi" in versions:
        content = re.sub(
            r"(Python FastAPI\s*\|\s*v)[\d.]+\+",
            rf"\g<1>{versions['fastapi']}+",
            content,
        )
    if "langchain" in versions:
        content = re.sub(
            r"(LangChain\s*\|\s*v)[\d.]+\+",
            rf"\g<1>{versions['langchain']}+",
            content,
        )

    return content


# ────────────────────────────────────────────────
# Phase 별 완료 기준 체크박스 업데이트
# ────────────────────────────────────────────────

def update_phase1(content: str) -> str:
    """Phase 1 완료 기준"""
    # FastAPI 서버 기동 가능 여부
    if d("venv") and p("backend", "requirements.txt") and p("backend", "main.py"):
        content = check(content,
            "- [ ] `uvicorn backend.main:app --reload` 실행 시 FastAPI 서버가 정상 기동된다")
        content = check(content,
            "- [ ] `http://localhost:8000/docs` Swagger UI가 열린다")

    # .env + .gitignore 확인
    if p(".env") and p(".gitignore"):
        try:
            with open(os.path.join(PROJECT_DIR, ".gitignore"), encoding="utf-8") as f:
                gi = f.read()
            if ".env" in gi:
                content = check(content,
                    "- [ ] `.env` 파일이 `.gitignore`에 포함되어 있다")
        except Exception:
            pass

    return content


def update_phase2(content: str) -> str:
    """Phase 2 완료 기준"""
    has_upload_router   = p("backend", "routers", "upload.py")
    has_expenses_router = p("backend", "routers", "expenses.py")
    has_ocr_service     = p("backend", "services", "ocr_service.py")
    has_storage_service = p("backend", "services", "storage_service.py")

    if has_upload_router and has_ocr_service and has_storage_service:
        content = check(content,
            "- [ ] curl 또는 Postman으로 영수증 업로드 시 구조화된 JSON 응답 정상 확인")

    return content


def update_phase3(content: str) -> str:
    """Phase 3 완료 기준"""
    has_summary = p("backend", "routers", "summary.py")
    has_expenses = p("backend", "routers", "expenses.py")

    if has_summary and has_expenses:
        content = check(content,
            "- [ ] GET /api/expenses 날짜 필터 동작 확인")
        content = check(content,
            "- [ ] DELETE /api/expenses/{id} 삭제 동작 확인")
        content = check(content,
            "- [ ] GET /api/summary 통계 응답 확인")

    return content


def update_phase4(content: str) -> str:
    """Phase 4 완료 기준 (프론트엔드 환경)"""
    has_pkg   = p("frontend", "package.json")
    has_vite  = p("frontend", "vite.config.js") or p("frontend", "vite.config.ts")
    has_axios = p("frontend", "src", "api")

    if has_pkg and has_vite:
        content = check(content,
            "- [ ] `npm run dev` 실행 시 Vite 개발 서버 정상 기동")
    if has_axios:
        content = check(content,
            "- [ ] Axios 인스턴스 구성 완료")

    return content


def update_phase5(content: str) -> str:
    """Phase 5 완료 기준 (업로드 화면)"""
    has_dropzone    = p("frontend", "src", "components", "DropZone.jsx")
    has_preview     = p("frontend", "src", "components", "ParsePreview.jsx")
    has_upload_page = p("frontend", "src", "pages", "UploadPage.jsx")

    if has_dropzone and has_preview and has_upload_page:
        content = check(content,
            "- [ ] 브라우저에서 영수증 업로드 → OCR 파싱 결과 미리보기 동작 확인")

    return content


def update_phase6(content: str) -> str:
    """Phase 6 완료 기준 (대시보드)"""
    has_dashboard   = p("frontend", "src", "pages", "Dashboard.jsx")
    has_expense_card = p("frontend", "src", "components", "ExpenseCard.jsx")
    has_summary_card = p("frontend", "src", "components", "SummaryCard.jsx")

    if has_dashboard and has_expense_card and has_summary_card:
        content = check(content,
            "- [ ] 브라우저에서 지출 목록 카드 표시 확인")
        content = check(content,
            "- [ ] SummaryCard 총 지출 표시 확인")

    return content


def update_phase8(content: str) -> str:
    """Phase 8 완료 기준 (배포)"""
    has_vercel = p("vercel.json")

    if has_vercel:
        content = check(content,
            "- [ ] vercel.json 라우팅 설정 완료")

    return content


# ────────────────────────────────────────────────
# 메인
# ────────────────────────────────────────────────

LOG_PATH = os.path.join(PROJECT_DIR, "scripts", "hook_run.log")


def main():
    # stdin drain (Stop 훅 JSON 컨텍스트)
    try:
        sys.stdin.read()
    except Exception:
        pass

    # 실행 로그 기록 (디버그용)
    try:
        import datetime
        with open(LOG_PATH, "a", encoding="utf-8") as lf:
            lf.write(f"[{datetime.datetime.now().isoformat()}] hook triggered\n")
    except Exception:
        pass

    if not os.path.exists(PRD_PATH):
        return

    try:
        with open(PRD_PATH, encoding="utf-8") as f:
            original = f.read()

        content  = original
        versions = get_versions()

        content = update_versions(content, versions)
        content = update_phase1(content)
        content = update_phase2(content)
        content = update_phase3(content)
        content = update_phase4(content)
        content = update_phase5(content)
        content = update_phase6(content)
        content = update_phase8(content)

        if content != original:
            with open(PRD_PATH, "w", encoding="utf-8") as f:
                f.write(content)

    except Exception:
        # 훅 실패가 Claude를 차단하지 않도록 조용히 종료
        pass


if __name__ == "__main__":
    main()
