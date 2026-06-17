# models.py
# These are your data models - they validate data coming into your API
# Pydantic checks that the data is correct before saving to database

from pydantic import BaseModel
from typing import Optional


# ─────────────────────────────────────────
# CATEGORY MODELS
# ─────────────────────────────────────────

class CategoryCreate(BaseModel):
    name: str
    type: str  # "income" or "expense"

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None


# ─────────────────────────────────────────
# TRANSACTION MODELS
# ─────────────────────────────────────────

class TransactionCreate(BaseModel):
    category_id: int
    amount: float
    type: str           # "income" or "expense"
    description: str
    date: str           # Format: "2026-06-17"
    month: int          # 6
    year: int           # 2026

class TransactionUpdate(BaseModel):
    category_id: Optional[int] = None
    amount: Optional[float] = None
    type: Optional[str] = None
    description: Optional[str] = None
    date: Optional[str] = None


# ─────────────────────────────────────────
# MONTHLY BALANCE MODELS
# ─────────────────────────────────────────

class MonthlyBalanceCreate(BaseModel):
    month: int
    year: int
    opening_balance: float

class MonthlyBalanceUpdate(BaseModel):
    opening_balance: Optional[float] = None
    total_income: Optional[float] = None
    total_expense: Optional[float] = None
    closing_balance: Optional[float] = None


# ─────────────────────────────────────────
# SAVING TARGET MODELS
# ─────────────────────────────────────────

class SavingTargetCreate(BaseModel):
    title: str
    target_amount: float
    saved_amount: float = 0.0
    deadline: Optional[str] = None   # Format: "2026-12-01"

class SavingTargetUpdate(BaseModel):
    title: Optional[str] = None
    target_amount: Optional[float] = None
    saved_amount: Optional[float] = None
    deadline: Optional[str] = None
    status: Optional[str] = None


# ─────────────────────────────────────────
# NOTES MODELS
# ─────────────────────────────────────────

class NoteCreate(BaseModel):
    month: int
    year: int
    content: str

class NoteUpdate(BaseModel):
    content: Optional[str] = None