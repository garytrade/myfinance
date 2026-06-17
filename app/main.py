# main.py
# Command to run (from ROOT folder): uvicorn app.main:app --reload

from fastapi import FastAPI, HTTPException
from app.database import get_connection, create_tables, write_log
from app.models import (
    CategoryCreate, CategoryUpdate,
    TransactionCreate, TransactionUpdate,
    MonthlyBalanceCreate, MonthlyBalanceUpdate,
    SavingTargetCreate, SavingTargetUpdate,
    NoteCreate, NoteUpdate
)

app = FastAPI(
    title="My Personal Finance Tracker",
    description="Track your income, expenses, savings and monthly balance",
    version="1.0.0"
)

create_tables()


# ═══════════════════════════════════════════════════════
# HELPER FUNCTION — defined FIRST before all endpoints
# ═══════════════════════════════════════════════════════

def update_monthly_totals(month: int, year: int, cursor, conn):
    cursor.execute("""
        SELECT
            SUM(CASE WHEN type='income' THEN amount ELSE 0 END) as total_income,
            SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as total_expense
        FROM transactions
        WHERE month = ? AND year = ?
    """, (month, year))
    result = cursor.fetchone()
    total_income  = result["total_income"] or 0
    total_expense = result["total_expense"] or 0
    cursor.execute(
        "SELECT opening_balance FROM monthly_balance WHERE month = ? AND year = ?",
        (month, year)
    )
    balance_row = cursor.fetchone()
    opening = balance_row["opening_balance"] if balance_row else 0
    closing = opening + total_income - total_expense
    cursor.execute("""
        INSERT INTO monthly_balance (month, year, opening_balance, total_income, total_expense, closing_balance)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(month, year) DO UPDATE SET
            total_income=excluded.total_income,
            total_expense=excluded.total_expense,
            closing_balance=excluded.closing_balance
    """, (month, year, opening, total_income, total_expense, closing))


# ═══════════════════════════════════════════════════════
# ENDPOINT 1: CATEGORIES
# ═══════════════════════════════════════════════════════

@app.get("/categories", tags=["1 - Categories"])
def get_all_categories():
    """Get all income/expense categories"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM categories")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.post("/categories", tags=["1 - Categories"])
def create_category(data: CategoryCreate):
    """Create a new category (e.g. Food, Salary, Rent)"""
    if data.type not in ("income", "expense"):
        raise HTTPException(status_code=400, detail="Type must be 'income' or 'expense'")
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO categories (name, type) VALUES (?, ?)",
        (data.name, data.type)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    write_log("CREATE", "categories", f"Added category: {data.name}")
    return {"message": "Category created", "id": new_id}


@app.put("/categories/{category_id}", tags=["1 - Categories"])
def update_category(category_id: int, data: CategoryUpdate):
    """Update a category by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM categories WHERE id = ?", (category_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Category not found")
    name  = data.name if data.name else row["name"]
    type_ = data.type if data.type else row["type"]
    cursor.execute(
        "UPDATE categories SET name = ?, type = ? WHERE id = ?",
        (name, type_, category_id)
    )
    conn.commit()
    conn.close()
    write_log("UPDATE", "categories", f"Updated category id {category_id}")
    return {"message": "Category updated"}


@app.delete("/categories/{category_id}", tags=["1 - Categories"])
def delete_category(category_id: int):
    """Delete a category by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    conn.commit()
    conn.close()
    write_log("DELETE", "categories", f"Deleted category id {category_id}")
    return {"message": "Category deleted"}


# ═══════════════════════════════════════════════════════
# ENDPOINT 2: TRANSACTIONS
# ═══════════════════════════════════════════════════════

@app.get("/transactions", tags=["2 - Transactions"])
def get_all_transactions(month: int = None, year: int = None):
    """Get all transactions. Filter by month and year if provided."""
    conn = get_connection()
    cursor = conn.cursor()
    if month and year:
        cursor.execute(
            "SELECT * FROM transactions WHERE month = ? AND year = ?",
            (month, year)
        )
    else:
        cursor.execute("SELECT * FROM transactions")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.post("/transactions", tags=["2 - Transactions"])
def create_transaction(data: TransactionCreate):
    """Add a new income or expense transaction"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO transactions (category_id, amount, type, description, date, month, year)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (data.category_id, data.amount, data.type, data.description, data.date, data.month, data.year))
    conn.commit()
    new_id = cursor.lastrowid
    update_monthly_totals(data.month, data.year, cursor, conn)
    conn.commit()
    conn.close()
    write_log("CREATE", "transactions", f"Added {data.type}: RM{data.amount} - {data.description}")
    return {"message": "Transaction added", "id": new_id}


@app.put("/transactions/{transaction_id}", tags=["2 - Transactions"])
def update_transaction(transaction_id: int, data: TransactionUpdate):
    """Update a transaction by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM transactions WHERE id = ?", (transaction_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Transaction not found")
    category_id = data.category_id if data.category_id else row["category_id"]
    amount      = data.amount if data.amount else row["amount"]
    type_       = data.type if data.type else row["type"]
    description = data.description if data.description else row["description"]
    date        = data.date if data.date else row["date"]
    cursor.execute("""
        UPDATE transactions
        SET category_id=?, amount=?, type=?, description=?, date=?
        WHERE id=?
    """, (category_id, amount, type_, description, date, transaction_id))
    conn.commit()
    update_monthly_totals(row["month"], row["year"], cursor, conn)
    conn.commit()
    conn.close()
    write_log("UPDATE", "transactions", f"Updated transaction id {transaction_id}")
    return {"message": "Transaction updated"}


@app.delete("/transactions/{transaction_id}", tags=["2 - Transactions"])
def delete_transaction(transaction_id: int):
    """Delete a transaction by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM transactions WHERE id = ?", (transaction_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Transaction not found")
    cursor.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
    conn.commit()
    update_monthly_totals(row["month"], row["year"], cursor, conn)
    conn.commit()
    conn.close()
    write_log("DELETE", "transactions", f"Deleted transaction id {transaction_id}")
    return {"message": "Transaction deleted"}


# ═══════════════════════════════════════════════════════
# ENDPOINT 3: MONTHLY BALANCE
# ═══════════════════════════════════════════════════════

@app.get("/monthly-balance", tags=["3 - Monthly Balance"])
def get_all_monthly_balance():
    """Get all monthly balance records"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM monthly_balance ORDER BY year DESC, month DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.get("/monthly-balance/{year}/{month}", tags=["3 - Monthly Balance"])
def get_monthly_balance(year: int, month: int):
    """Get balance for a specific month"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM monthly_balance WHERE month = ? AND year = ?",
        (month, year)
    )
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="No balance record for this month")
    return dict(row)


@app.post("/monthly-balance", tags=["3 - Monthly Balance"])
def create_monthly_balance(data: MonthlyBalanceCreate):
    """Set the opening balance for a new month"""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO monthly_balance (month, year, opening_balance)
            VALUES (?, ?, ?)
        """, (data.month, data.year, data.opening_balance))
        conn.commit()
    except Exception:
        conn.close()
        raise HTTPException(status_code=400, detail="Balance for this month already exists")
    conn.close()
    write_log("CREATE", "monthly_balance", f"Set opening balance for {data.month}/{data.year}: RM{data.opening_balance}")
    return {"message": "Monthly balance created"}


@app.put("/monthly-balance/{year}/{month}", tags=["3 - Monthly Balance"])
def update_monthly_balance(year: int, month: int, data: MonthlyBalanceUpdate):
    """Manually update a monthly balance record"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM monthly_balance WHERE month = ? AND year = ?",
        (month, year)
    )
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Balance record not found")
    opening = data.opening_balance if data.opening_balance is not None else row["opening_balance"]
    income  = data.total_income if data.total_income is not None else row["total_income"]
    expense = data.total_expense if data.total_expense is not None else row["total_expense"]
    closing = opening + income - expense
    cursor.execute("""
        UPDATE monthly_balance
        SET opening_balance=?, total_income=?, total_expense=?, closing_balance=?
        WHERE month=? AND year=?
    """, (opening, income, expense, closing, month, year))
    conn.commit()
    conn.close()
    write_log("UPDATE", "monthly_balance", f"Updated balance for {month}/{year}")
    return {"message": "Monthly balance updated", "closing_balance": closing}


# ═══════════════════════════════════════════════════════
# ENDPOINT 4: SAVING TARGETS
# ═══════════════════════════════════════════════════════

@app.get("/saving-targets", tags=["4 - Saving Targets"])
def get_all_saving_targets():
    """Get all savings goals"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM saving_targets")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.post("/saving-targets", tags=["4 - Saving Targets"])
def create_saving_target(data: SavingTargetCreate):
    """Create a new savings goal"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO saving_targets (title, target_amount, saved_amount, deadline)
        VALUES (?, ?, ?, ?)
    """, (data.title, data.target_amount, data.saved_amount, data.deadline))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    write_log("CREATE", "saving_targets", f"New saving goal: {data.title} - RM{data.target_amount}")
    return {"message": "Saving target created", "id": new_id}


@app.put("/saving-targets/{target_id}", tags=["4 - Saving Targets"])
def update_saving_target(target_id: int, data: SavingTargetUpdate):
    """Update a savings goal"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM saving_targets WHERE id = ?", (target_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Saving target not found")
    title    = data.title if data.title else row["title"]
    target   = data.target_amount if data.target_amount else row["target_amount"]
    saved    = data.saved_amount if data.saved_amount is not None else row["saved_amount"]
    deadline = data.deadline if data.deadline else row["deadline"]
    status   = data.status if data.status else row["status"]
    if saved >= target:
        status = "completed"
    cursor.execute("""
        UPDATE saving_targets
        SET title=?, target_amount=?, saved_amount=?, deadline=?, status=?
        WHERE id=?
    """, (title, target, saved, deadline, status, target_id))
    conn.commit()
    conn.close()
    write_log("UPDATE", "saving_targets", f"Updated saving target id {target_id}")
    return {"message": "Saving target updated", "status": status}


@app.delete("/saving-targets/{target_id}", tags=["4 - Saving Targets"])
def delete_saving_target(target_id: int):
    """Delete a savings goal"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM saving_targets WHERE id = ?", (target_id,))
    conn.commit()
    conn.close()
    write_log("DELETE", "saving_targets", f"Deleted saving target id {target_id}")
    return {"message": "Saving target deleted"}


# ═══════════════════════════════════════════════════════
# ENDPOINT 5: NOTES
# ═══════════════════════════════════════════════════════

@app.get("/notes", tags=["5 - Notes"])
def get_all_notes():
    """Get all notes"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notes ORDER BY year DESC, month DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


@app.post("/notes", tags=["5 - Notes"])
def create_note(data: NoteCreate):
    """Add a note for a specific month"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO notes (month, year, content) VALUES (?, ?, ?)",
        (data.month, data.year, data.content)
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    write_log("CREATE", "notes", f"Added note for {data.month}/{data.year}")
    return {"message": "Note added", "id": new_id}


@app.put("/notes/{note_id}", tags=["5 - Notes"])
def update_note(note_id: int, data: NoteUpdate):
    """Update a note by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM notes WHERE id = ?", (note_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Note not found")
    content = data.content if data.content else row["content"]
    cursor.execute("UPDATE notes SET content = ? WHERE id = ?", (content, note_id))
    conn.commit()
    conn.close()
    write_log("UPDATE", "notes", f"Updated note id {note_id}")
    return {"message": "Note updated"}


@app.delete("/notes/{note_id}", tags=["5 - Notes"])
def delete_note(note_id: int):
    """Delete a note by ID"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM notes WHERE id = ?", (note_id,))
    conn.commit()
    conn.close()
    write_log("DELETE", "notes", f"Deleted note id {note_id}")
    return {"message": "Note deleted"}


# ═══════════════════════════════════════════════════════
# ENDPOINT 6: LOGS (Read only)
# ═══════════════════════════════════════════════════════

@app.get("/logs", tags=["6 - Logs"])
def get_all_logs():
    """View all action logs (read only)"""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM logs ORDER BY timestamp DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

