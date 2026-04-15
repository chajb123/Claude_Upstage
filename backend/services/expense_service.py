import json
import os
from pathlib import Path
from typing import Optional

# __file__ 기반 절대경로 사용 (uvicorn 실행 위치와 무관하게 동작)
_DEFAULT = Path(__file__).parent.parent / "data" / "expenses.json"
_env = os.getenv("DATA_FILE_PATH", "")
DATA_FILE = Path(_env) if (_env and Path(_env).is_absolute()) else _DEFAULT


def _load() -> list:
    if not DATA_FILE.exists():
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save(data: list) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_all(from_date: Optional[str] = None, to_date: Optional[str] = None) -> list:
    expenses = _load()
    if from_date:
        expenses = [e for e in expenses if e.get("receipt_date", "") >= from_date]
    if to_date:
        expenses = [e for e in expenses if e.get("receipt_date", "") <= to_date]
    return sorted(
        expenses,
        key=lambda e: (e.get("receipt_date", ""), e.get("receipt_time") or ""),
        reverse=True,
    )


def get_by_id(expense_id: str) -> Optional[dict]:
    for e in _load():
        if e["id"] == expense_id:
            return e
    return None


def create(expense: dict) -> dict:
    expenses = _load()
    expenses.append(expense)
    _save(expenses)
    return expense


def update(expense_id: str, updates: dict) -> Optional[dict]:
    expenses = _load()
    for i, e in enumerate(expenses):
        if e["id"] == expense_id:
            expenses[i] = {**expenses[i], **updates}
            _save(expenses)
            return expenses[i]
    return None


def delete(expense_id: str) -> bool:
    expenses = _load()
    filtered = [e for e in expenses if e["id"] != expense_id]
    if len(filtered) == len(expenses):
        return False
    _save(filtered)
    return True


def get_summary(month: Optional[str] = None) -> dict:
    expenses = _load()
    if month:
        expenses = [e for e in expenses if e.get("receipt_date", "").startswith(month)]

    total = sum(e.get("total_amount", 0) for e in expenses)
    by_category: dict = {}
    for e in expenses:
        cat = e.get("category") or "기타"
        by_category[cat] = by_category.get(cat, 0) + e.get("total_amount", 0)

    return {
        "total": total,
        "count": len(expenses),
        "by_category": by_category,
        "month": month,
    }
