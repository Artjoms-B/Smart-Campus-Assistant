from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Query

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

from .db import conn_ctx, init_db
from .models import ChatRequest, ChatResponse, FAQIn, FAQOut, LogOut, TicketOut, TicketUpdate
from .services import handle_chat

app = FastAPI(title="Smart Campus Assistant API", version="1.0.0")


@app.on_event("startup")
def _startup() -> None:
    init_db()


def require_admin(x_admin_password: Optional[str] = Header(default=None)) -> None:
    expected = os.getenv("ADMIN_PASSWORD", "change-me")
    if not x_admin_password or x_admin_password != expected:
        raise HTTPException(status_code=401, detail="Unauthorized")


@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/debug/env")
def debug_env():
    return {
        "cwd": os.getcwd(),
        "env_file": str(ROOT / ".env"),
        "admin_password_seen": os.getenv("ADMIN_PASSWORD"),
    }

@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    answer, source, ticket_id = handle_chat(req.user, req.message)
    return ChatResponse(answer=answer, source=source, ticket_id=ticket_id)


@app.get("/admin/faqs", response_model=List[FAQOut], dependencies=[Depends(require_admin)])
def list_faqs():
    with conn_ctx() as conn:
        rows = conn.execute(
            "SELECT id, question, answer, tags, created_at FROM faqs ORDER BY id DESC"
        ).fetchall()
        return [FAQOut(**dict(r)) for r in rows]


@app.post("/admin/faqs", response_model=FAQOut, dependencies=[Depends(require_admin)])
def create_faq(faq: FAQIn):
    from .db import now_iso

    with conn_ctx() as conn:
        ts = now_iso()
        cur = conn.execute(
            "INSERT INTO faqs(question, answer, tags, created_at) VALUES (?, ?, ?, ?)",
            (faq.question, faq.answer, faq.tags or "", ts),
        )
        faq_id = int(cur.lastrowid)
        return FAQOut(id=faq_id, question=faq.question, answer=faq.answer, tags=faq.tags or "", created_at=ts)


@app.put("/admin/faqs/{faq_id}", response_model=FAQOut, dependencies=[Depends(require_admin)])
def update_faq(faq_id: int, faq: FAQIn):
    with conn_ctx() as conn:
        row = conn.execute("SELECT created_at FROM faqs WHERE id = ?", (faq_id,)).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="FAQ not found")
        created_at = row["created_at"]
        conn.execute(
            "UPDATE faqs SET question = ?, answer = ?, tags = ? WHERE id = ?",
            (faq.question, faq.answer, faq.tags or "", faq_id),
        )
        return FAQOut(id=faq_id, question=faq.question, answer=faq.answer, tags=faq.tags or "", created_at=created_at)


@app.delete("/admin/faqs/{faq_id}", dependencies=[Depends(require_admin)])
def delete_faq(faq_id: int):
    with conn_ctx() as conn:
        conn.execute("DELETE FROM faqs WHERE id = ?", (faq_id,))
    return {"deleted": faq_id}


@app.get("/admin/tickets", response_model=List[TicketOut], dependencies=[Depends(require_admin)])
def list_tickets(status: Optional[str] = Query(default=None)):
    with conn_ctx() as conn:
        if status:
            rows = conn.execute(
                "SELECT id, user, message, status, created_at, updated_at FROM tickets WHERE status = ? ORDER BY id DESC",
                (status,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, user, message, status, created_at, updated_at FROM tickets ORDER BY id DESC"
            ).fetchall()
        return [TicketOut(**dict(r)) for r in rows]


@app.put("/admin/tickets/{ticket_id}", response_model=TicketOut, dependencies=[Depends(require_admin)])
def update_ticket(ticket_id: int, payload: TicketUpdate):
    from .db import now_iso

    with conn_ctx() as conn:
        row = conn.execute(
            "SELECT id, user, message, status, created_at, updated_at FROM tickets WHERE id = ?",
            (ticket_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Ticket not found")

        updated = now_iso()
        conn.execute(
            "UPDATE tickets SET status = ?, updated_at = ? WHERE id = ?",
            (payload.status, updated, ticket_id),
        )
        row2 = conn.execute(
            "SELECT id, user, message, status, created_at, updated_at FROM tickets WHERE id = ?",
            (ticket_id,),
        ).fetchone()
        return TicketOut(**dict(row2))


@app.get("/admin/logs", response_model=List[LogOut], dependencies=[Depends(require_admin)])
def list_logs(limit: int = Query(default=200, ge=1, le=2000)):
    with conn_ctx() as conn:
        rows = conn.execute(
            "SELECT id, user, role, content, created_at FROM chat_logs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [LogOut(**dict(r)) for r in rows]
