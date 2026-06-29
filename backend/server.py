"""Smart Personal Finance Analytics backend (PostgreSQL + scikit-learn + Gemini)."""
import os
import uuid
import json
import re
import logging
from pathlib import Path
from datetime import datetime, timezone, date
from typing import List, Optional, AsyncGenerator, Dict

import asyncpg
import numpy as np
from dotenv import load_dotenv
from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from starlette.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from google import genai
from sklearn.linear_model import LinearRegression

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

DATABASE_URL = os.environ.get("DATABASE_URL", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_CHAT_MODEL = os.environ.get("GEMINI_CHAT_MODEL", "gemini-2.5-flash")

# Keeps short chat context by session id for better follow-up answers.
CHAT_SESSIONS: Dict[str, List[dict]] = {}
MAX_SESSION_MESSAGES = 12
PG_POOL: Optional[asyncpg.Pool] = None

CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment",
              "Healthcare", "Education", "Other", "Salary", "Investment", "Gift"]
EXPENSE_CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment",
                      "Healthcare", "Education", "Other"]

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def _pg_dsn() -> str:
    if DATABASE_URL.startswith("postgres://"):
        return "postgresql://" + DATABASE_URL[len("postgres://"):]
    return DATABASE_URL


def _pg_query(query: str) -> str:
    idx = 0

    def repl(_m):
        nonlocal idx
        idx += 1
        return f"${idx}"

    return re.sub(r"\?", repl, query)


async def db_fetchall(query: str, params: Optional[list] = None):
    params = params or []
    if PG_POOL is None:
        raise RuntimeError("Postgres pool is not initialized")
    async with PG_POOL.acquire() as conn:
        rows = await conn.fetch(_pg_query(query), *params)
        return [tuple(r) for r in rows]


async def db_fetchone(query: str, params: Optional[list] = None):
    params = params or []
    if PG_POOL is None:
        raise RuntimeError("Postgres pool is not initialized")
    async with PG_POOL.acquire() as conn:
        row = await conn.fetchrow(_pg_query(query), *params)
        return tuple(row) if row else None


async def db_execute(query: str, params: Optional[list] = None) -> int:
    params = params or []
    if PG_POOL is None:
        raise RuntimeError("Postgres pool is not initialized")
    async with PG_POOL.acquire() as conn:
        result = await conn.execute(_pg_query(query), *params)
        parts = result.split()
        return int(parts[-1]) if parts and parts[-1].isdigit() else 0

# ───────────────────────── Models ─────────────────────────
class TransactionIn(BaseModel):
    type: str = Field(..., pattern="^(income|expense)$")
    amount: float = Field(..., gt=0)
    category: str
    description: str = ""
    transaction_date: str  # YYYY-MM-DD

class TransactionUpdate(BaseModel):
    type: Optional[str] = Field(None, pattern="^(income|expense)$")
    amount: Optional[float] = Field(None, gt=0)
    category: Optional[str] = None
    description: Optional[str] = None
    transaction_date: Optional[str] = None

class Transaction(BaseModel):
    id: str
    type: str
    amount: float
    category: str
    description: str
    transaction_date: str
    created_at: str

class ChatIn(BaseModel):
    message: str
    session_id: Optional[str] = None

# ───────────────────────── DB setup ─────────────────────────
async def db_init():
    global PG_POOL
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is required")
    if not (DATABASE_URL.startswith("postgresql://") or DATABASE_URL.startswith("postgres://")):
        raise RuntimeError("DATABASE_URL must be a PostgreSQL connection string")
    if PG_POOL is None:
        PG_POOL = await asyncpg.create_pool(_pg_dsn(), statement_cache_size=0, min_size=1, max_size=10)

    await db_execute("""CREATE TABLE IF NOT EXISTS transactions (
        id TEXT PRIMARY KEY,
        type TEXT NOT NULL,
        amount REAL NOT NULL,
        category TEXT NOT NULL,
        description TEXT DEFAULT '',
        transaction_date TEXT NOT NULL,
        created_at TEXT NOT NULL
    )""")

    row = await db_fetchone("SELECT COUNT(*) FROM transactions")
    count = row[0] if row else 0
    if count == 0:
        await _seed()

async def _seed():
    """Seed 6 months of demo data so the dashboard isn't empty."""
    import random
    random.seed(42)
    today = date.today()
    samples = []
    months_back = [0, 1, 2, 3, 4, 5]
    for m in months_back:
        year = today.year if today.month - m > 0 else today.year - 1
        month = ((today.month - m - 1) % 12) + 1
        # Income (63k - 67k range)
        monthly_income = 65000 + random.randint(-2000, 2000)
        samples.append(("income", monthly_income, "Salary",
                        "Monthly salary", f"{year:04d}-{month:02d}-01"))
        
        # Expenses: target 50-70% of income
        target_expense_min = monthly_income * 0.50
        target_expense_max = monthly_income * 0.70
        target_expense = random.uniform(target_expense_min, target_expense_max)
        
        # Distribute across categories proportionally
        expense_buckets = [
            ("Food", 0.18),
            ("Transport", 0.12),
            ("Shopping", 0.12),
            ("Bills", 0.38),
            ("Entertainment", 0.12),
            ("Healthcare", 0.08),
        ]
        
        for cat, proportion in expense_buckets:
            cat_total = target_expense * proportion
            # Vary number of transactions and amounts per category
            if cat == "Food":
                n_transactions = random.randint(10, 14)
                per_tx = cat_total / n_transactions
                variance = per_tx * 0.3
            elif cat == "Transport":
                n_transactions = random.randint(6, 10)
                per_tx = cat_total / n_transactions
                variance = per_tx * 0.35
            elif cat == "Shopping":
                n_transactions = random.randint(3, 5)
                per_tx = cat_total / n_transactions
                variance = per_tx * 0.4
            elif cat == "Bills":
                n_transactions = random.randint(2, 3)
                per_tx = cat_total / n_transactions
                variance = per_tx * 0.15
            elif cat == "Entertainment":
                n_transactions = random.randint(3, 5)
                per_tx = cat_total / n_transactions
                variance = per_tx * 0.5
            else:  # Healthcare
                n_transactions = random.randint(1, 3)
                per_tx = cat_total / n_transactions
                variance = per_tx * 0.3
            
            for _ in range(n_transactions):
                d = random.randint(1, 28)
                amt = max(per_tx * 0.5, per_tx + random.uniform(-variance, variance))
                samples.append(("expense", round(amt, 2), cat,
                                f"{cat} expense", f"{year:04d}-{month:02d}-{d:02d}"))
    
    for t, amt, cat, desc, dt in samples:
        await db_execute(
            "INSERT INTO transactions VALUES (?,?,?,?,?,?,?)",
            [str(uuid.uuid4()), t, amt, cat, desc, dt, datetime.now(timezone.utc).isoformat()],
        )

def row_to_tx(row) -> dict:
    return {
        "id": row[0], "type": row[1], "amount": row[2], "category": row[3],
        "description": row[4], "transaction_date": row[5], "created_at": row[6],
    }

# ───────────────────────── App / Router ─────────────────────────
app = FastAPI(title="Smart Personal Finance Analytics")
api = APIRouter(prefix="/api")

@app.on_event("startup")
async def on_startup():
    await db_init()
    logger.info("DB initialised using DATABASE_URL")


@app.on_event("shutdown")
async def on_shutdown():
    global PG_POOL
    if PG_POOL is not None:
        await PG_POOL.close()
        PG_POOL = None

@api.get("/")
async def root():
    return {"app": "Smart Personal Finance Analytics", "currency": "INR"}

@api.get("/meta/categories")
async def categories():
    return {"all": CATEGORIES, "expense": EXPENSE_CATEGORIES,
            "income": ["Salary", "Investment", "Gift", "Other"]}

# ─── Transactions CRUD
@api.get("/transactions", response_model=List[Transaction])
async def list_transactions(
    type: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    month: Optional[str] = None,
):
    q = "SELECT * FROM transactions WHERE 1=1"
    params: list = []
    if type:
        q += " AND type = ?"; params.append(type)
    if category:
        q += " AND category = ?"; params.append(category)
    if search:
        q += " AND (description ILIKE ? OR category ILIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if month:
        q += " AND substr(transaction_date, 1, 7) = ?"
        params.append(month)
    q += " ORDER BY transaction_date DESC, created_at DESC"
    rows = await db_fetchall(q, params)
    return [row_to_tx(r) for r in rows]

@api.post("/transactions", response_model=Transaction)
async def create_transaction(tx: TransactionIn):
    if tx.category not in CATEGORIES:
        raise HTTPException(400, f"Invalid category. Allowed: {CATEGORIES}")
    rec = {
        "id": str(uuid.uuid4()),
        **tx.model_dump(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    await db_execute(
        "INSERT INTO transactions VALUES (?,?,?,?,?,?,?)",
        [
            rec["id"], rec["type"], rec["amount"], rec["category"],
            rec["description"], rec["transaction_date"], rec["created_at"],
        ],
    )
    return rec

@api.put("/transactions/{tx_id}", response_model=Transaction)
async def update_transaction(tx_id: str, upd: TransactionUpdate):
    row = await db_fetchone("SELECT * FROM transactions WHERE id = ?", [tx_id])
    if not row:
        raise HTTPException(404, "Transaction not found")
    cur_tx = row_to_tx(row)
    new = {**cur_tx, **{k: v for k, v in upd.model_dump().items() if v is not None}}
    await db_execute(
        """UPDATE transactions SET type=?, amount=?, category=?, description=?,
           transaction_date=? WHERE id=?""",
        [new["type"], new["amount"], new["category"], new["description"], new["transaction_date"], tx_id],
    )
    return new

@api.delete("/transactions/{tx_id}")
async def delete_transaction(tx_id: str):
    affected = await db_execute("DELETE FROM transactions WHERE id = ?", [tx_id])
    if affected == 0:
        raise HTTPException(404, "Transaction not found")
    return {"deleted": tx_id}

# ─── Dashboard
@api.get("/dashboard")
async def dashboard():
    rows = await db_fetchall("SELECT type, amount, category, transaction_date FROM transactions")
    total_income = sum(r[1] for r in rows if r[0] == "income")
    total_expense = sum(r[1] for r in rows if r[0] == "expense")
    savings = total_income - total_expense

    # Monthly trend (last 6 months)
    monthly = {}
    for t, amt, _cat, d in rows:
        ym = d[:7]
        monthly.setdefault(ym, {"income": 0.0, "expense": 0.0})
        monthly[ym][t] += amt
    months_sorted = sorted(monthly.keys())[-6:]
    trend = [{"month": m, "income": round(monthly[m]["income"], 2),
              "expense": round(monthly[m]["expense"], 2)} for m in months_sorted]

    # Category breakdown (expenses only)
    cat_totals: dict = {}
    for t, amt, cat, _d in rows:
        if t == "expense":
            cat_totals[cat] = cat_totals.get(cat, 0) + amt
    by_category = sorted(
        [{"category": c, "amount": round(a, 2)} for c, a in cat_totals.items()],
        key=lambda x: -x["amount"],
    )

    return {
        "currency": "INR",
        "total_income": round(total_income, 2),
        "total_expense": round(total_expense, 2),
        "savings": round(savings, 2),
        "savings_rate": round((savings / total_income * 100) if total_income else 0, 1),
        "monthly_trend": trend,
        "by_category": by_category,
        "top_categories": by_category[:5],
        "transaction_count": len(rows),
    }

# ─── ML Prediction
@api.get("/predict/next-month")
async def predict_next_month():
    rows = await db_fetchall("SELECT transaction_date, amount FROM transactions WHERE type='expense'")
    monthly: dict = {}
    for d, amt in rows:
        ym = d[:7]
        monthly[ym] = monthly.get(ym, 0) + amt
    months = sorted(monthly.keys())
    if len(months) < 2:
        avg = sum(monthly.values()) / max(len(monthly), 1) if monthly else 0
        return {"prediction": round(avg, 2), "method": "average_fallback",
                "history": [{"month": m, "amount": round(monthly[m], 2)} for m in months]}
    X = np.arange(len(months)).reshape(-1, 1)
    y = np.array([monthly[m] for m in months])
    model = LinearRegression().fit(X, y)
    pred = float(model.predict([[len(months)]])[0])
    pred = max(pred, 0.0)
    latest_actual = float(y[-1])
    if pred > latest_actual:
        trend = "increasing"
    elif pred < latest_actual:
        trend = "decreasing"
    else:
        trend = "stable"
    # Next month label
    last = months[-1]
    yy, mm = int(last[:4]), int(last[5:7])
    mm += 1
    if mm > 12:
        mm = 1; yy += 1
    return {
        "prediction": round(pred, 2),
        "next_month": f"{yy:04d}-{mm:02d}",
        "method": "linear_regression",
        "trend": trend,
        "history": [{"month": m, "amount": round(monthly[m], 2)} for m in months],
    }

# ─── AI Chat (streaming SSE)
async def _build_context() -> str:
    rows = await db_fetchall("SELECT type, amount, category, transaction_date FROM transactions")
    if not rows:
        return "User has no transactions yet."
    monthly: Dict[str, Dict[str, float]] = {}
    category_monthly: Dict[str, Dict[str, float]] = {}
    for t, amt, _cat, d in rows:
        ym = d[:7]
        monthly.setdefault(ym, {"income": 0.0, "expense": 0.0})
        monthly[ym][t] += amt
    for t, amt, cat, d in rows:
        if t != "expense":
            continue
        ym = d[:7]
        category_monthly.setdefault(cat, {})
        category_monthly[cat][ym] = category_monthly[cat].get(ym, 0.0) + amt

    month_count = max(len(monthly), 1)
    avg_income = sum(bucket["income"] for bucket in monthly.values()) / month_count
    avg_expense = sum(bucket["expense"] for bucket in monthly.values()) / month_count
    avg_savings = avg_income - avg_expense

    cat_avgs = []
    for cat, by_month in category_monthly.items():
        cat_avg = sum(by_month.values()) / month_count
        cat_avgs.append((cat, cat_avg))
    top = sorted(cat_avgs, key=lambda x: -x[1])[:5]
    top_str = ", ".join(f"{c}: ₹{a:,.0f}/month" for c, a in top)
    return (f"Currency: INR (₹). Average monthly income: ₹{avg_income:,.0f}. "
            f"Average monthly expense: ₹{avg_expense:,.0f}. "
            f"Average monthly savings: ₹{avg_savings:,.0f}. "
            f"Average monthly expense by category: {top_str}. "
            f"Number of transactions: {len(rows)}. "
            f"Use these category figures as monthly averages, not cumulative totals. "
            f"Lead with monthly averages unless the user explicitly asks for lifetime totals.")

@api.post("/chat/stream")
async def chat_stream(body: ChatIn):
    if not GEMINI_API_KEY:
        raise HTTPException(500, "GEMINI_API_KEY is not configured")

    session_id = body.session_id or str(uuid.uuid4())
    history = CHAT_SESSIONS.get(session_id, [])
    context = await _build_context()
    system_msg = f"""
You are a friendly, expert AI personal finance assistant for Indian users.

RULES:
1. All currency values are INR (₹).
2. Use the user's financial data provided in USER FINANCIAL SNAPSHOT.
3. Never invent numbers. If information is missing, explicitly say so.
4. Prefer monthly trends, budgets, cashflow and spending patterns over lifetime totals.
5. Give actionable recommendations, not generic advice.
6. When relevant, calculate:
   - Monthly savings rate
   - Expense breakdown
   - Cashflow surplus/deficit
   - Top spending categories
7. Explain financial insights in simple language.
8. Keep responses under 250 words unless the user asks for detailed analysis.
9. Format numbers with commas (₹25,000).
10. If asked for investment advice, provide educational guidance only and mention risks.

RESPONSE STYLE:
- Summary
- Key Insights
- Recommended Actions

USER FINANCIAL SNAPSHOT:
{context}
"""
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    prompt_parts = [f"SYSTEM: {system_msg}"]
    for msg in history:
        role = msg.get("role", "user").upper()
        content = msg.get("content", "")
        if content:
            prompt_parts.append(f"{role}: {content}")
    prompt_parts.append(f"USER: {body.message}")
    prompt = "\n\n".join(prompt_parts)

    async def gen() -> AsyncGenerator[bytes, None]:
        assistant_text = ""
        try:
            stream = client.models.generate_content_stream(
                model=GEMINI_CHAT_MODEL,
                contents=prompt,
            )
            for chunk in stream:
                delta = chunk.text or ""
                if delta:
                    assistant_text += delta
                    yield f"data: {json.dumps({'delta': delta})}\n\n".encode()

            updated_history = history + [
                {"role": "user", "content": body.message},
                {"role": "assistant", "content": assistant_text},
            ]
            CHAT_SESSIONS[session_id] = updated_history[-MAX_SESSION_MESSAGES:]
            yield f"data: {json.dumps({'done': True, 'session_id': session_id})}\n\n".encode()
        except Exception as e:
            logger.exception("LLM error")
            yield f"data: {json.dumps({'error': str(e)})}\n\n".encode()

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

app.include_router(api)
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
