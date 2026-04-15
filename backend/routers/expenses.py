from typing import Any, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from services.expense_service import (
    delete,
    get_all,
    get_by_id,
    get_summary,
    update,
)

router = APIRouter()


class ExpenseUpdate(BaseModel):
    store_name: Optional[str] = None
    receipt_date: Optional[str] = None
    receipt_time: Optional[str] = None
    category: Optional[str] = None
    items: Optional[list[Any]] = None
    subtotal: Optional[float] = None
    discount: Optional[float] = None
    tax: Optional[float] = None
    total_amount: Optional[float] = None
    payment_method: Optional[str] = None


@router.get("/api/expenses")
def list_expenses(
    from_: Optional[str] = Query(default=None, alias="from"),
    to: Optional[str] = Query(default=None),
):
    """전체 지출 목록 조회 (날짜 필터: ?from=YYYY-MM-DD&to=YYYY-MM-DD)"""
    return get_all(from_date=from_, to_date=to)


@router.get("/api/expenses/{expense_id}")
def get_expense(expense_id: str):
    """단일 지출 항목 조회"""
    expense = get_by_id(expense_id)
    if not expense:
        raise HTTPException(status_code=404, detail="항목을 찾을 수 없습니다.")
    return expense


@router.put("/api/expenses/{expense_id}")
def update_expense(expense_id: str, body: ExpenseUpdate):
    """지출 항목 수정"""
    updated = update(expense_id, body.model_dump(exclude_none=True))
    if not updated:
        raise HTTPException(status_code=404, detail="항목을 찾을 수 없습니다.")
    return updated


@router.delete("/api/expenses/{expense_id}")
def delete_expense(expense_id: str):
    """지출 항목 삭제"""
    if not delete(expense_id):
        raise HTTPException(status_code=404, detail="항목을 찾을 수 없습니다.")
    return {"message": "삭제되었습니다."}


@router.get("/api/summary")
def summary(month: Optional[str] = Query(default=None, description="YYYY-MM 형식")):
    """지출 합계 통계 (월 필터: ?month=YYYY-MM)"""
    return get_summary(month=month)
