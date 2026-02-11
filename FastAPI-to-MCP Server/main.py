from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3
import os
from typing import Optional, List

# -------------------------
# Paths
# -------------------------
DB_PATH = os.path.join(os.path.dirname(__file__), "expenses.db")
CATEGORIES_PATH = os.path.join(os.path.dirname(__file__), "categories.json")

# -------------------------
# Initialize Database
# -------------------------
def init_db():
    with sqlite3.connect(DB_PATH) as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS expenses(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                subcategory TEXT DEFAULT '',
                note TEXT DEFAULT ''
            )
        """)

init_db()

# -------------------------
# FastAPI App
# -------------------------
app = FastAPI(title="Expense Tracker API")

# -------------------------
# Pydantic Models
# -------------------------
class Expense(BaseModel):
    date: str
    amount: float
    category: str
    subcategory: Optional[str] = ""
    note: Optional[str] = ""

class UpdateExpense(BaseModel):
    date: Optional[str]
    amount: Optional[float]
    category: Optional[str]
    subcategory: Optional[str]
    note: Optional[str]

# -------------------------
# API Endpoints
# -------------------------

@app.post("/expenses/")
def add_expense(expense: Expense):
    with sqlite3.connect(DB_PATH) as c:
        cur = c.execute(
            "INSERT INTO expenses(date, amount, category, subcategory, note) VALUES (?,?,?,?,?)",
            (expense.date, expense.amount, expense.category, expense.subcategory, expense.note)
        )
        return {"status": "ok", "id": cur.lastrowid}

@app.get("/expenses/", response_model=List[dict])
def list_expenses(start_date: str, end_date: str):
    with sqlite3.connect(DB_PATH) as c:
        cur = c.execute(
            "SELECT id, date, amount, category, subcategory, note FROM expenses WHERE date BETWEEN ? AND ? ORDER BY id ASC",
            (start_date, end_date)
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

@app.get("/expenses/summary/")
def summarize(start_date: str, end_date: str, category: Optional[str] = None):
    with sqlite3.connect(DB_PATH) as c:
        query = "SELECT category, SUM(amount) AS total_amount FROM expenses WHERE date BETWEEN ? AND ?"
        params = [start_date, end_date]

        if category:
            query += " AND category = ?"
            params.append(category)

        query += " GROUP BY category ORDER BY category ASC"
        cur = c.execute(query, params)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

@app.delete("/expenses/{expense_id}")
def delete_expense(expense_id: int):
    with sqlite3.connect(DB_PATH) as c:
        cur = c.execute("DELETE FROM expenses WHERE id = ?", (expense_id,))
        if cur.rowcount:
            return {"status": "ok", "deleted_id": expense_id}
        else:
            raise HTTPException(status_code=404, detail="Expense not found")

@app.put("/expenses/{expense_id}")
def update_expense(expense_id: int, update: UpdateExpense):
    fields = []
    params = []
    for key, value in update.dict(exclude_unset=True).items():
        fields.append(f"{key} = ?")
        params.append(value)
    
    if not fields:
        raise HTTPException(status_code=400, detail="No fields provided to update")
    
    params.append(expense_id)
    query = f"UPDATE expenses SET {', '.join(fields)} WHERE id = ?"

    with sqlite3.connect(DB_PATH) as c:
        cur = c.execute(query, params)
        if cur.rowcount:
            return {"status": "ok", "updated_id": expense_id}
        else:
            raise HTTPException(status_code=404, detail="Expense not found")

@app.get("/expenses/total/")
def total_expenses(start_date: str, end_date: str):
    with sqlite3.connect(DB_PATH) as c:
        cur = c.execute(
            "SELECT SUM(amount) FROM expenses WHERE date BETWEEN ? AND ?",
            (start_date, end_date)
        )
        total = cur.fetchone()[0] or 0
        return {"total": total}

@app.get("/categories/")
def get_categories():
    with open(CATEGORIES_PATH, "r", encoding="utf-8") as f:
        return f.read()
