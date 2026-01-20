from __future__ import annotations

import re
from typing import Dict, List, Optional, Tuple

from .ai import chat_completion
from .db import conn_ctx, now_iso


def log_message(user: str, role: str, content: str) -> None:
    with conn_ctx() as conn:
        conn.execute(
            "INSERT INTO chat_logs(user, role, content, created_at) VALUES (?, ?, ?, ?)",
            (user or "anonymous", role, content, now_iso()),
        )


def load_recent_chat(user: str, limit: int = 12) -> List[Dict[str, str]]:
    """Load last N messages for this user from DB and return OpenAI-like format."""
    with conn_ctx() as conn:
        rows = conn.execute(
            "SELECT role, content FROM chat_logs WHERE user = ? ORDER BY id DESC LIMIT ?",
            (user, limit),
        ).fetchall()

    def _looks_like_app_ticket_text(role: str, content: str) -> bool:
        if role != "assistant":
            return False
        t = (content or "").strip().lower()
        return (
            "created a support ticket" in t
            or "your ticket id is" in t
            or t.startswith("(created ticket")
        )

    rows = list(reversed(rows))
    msgs: List[Dict[str, str]] = []
    for r in rows:
        role = r["role"]
        if role not in ("user", "assistant"):
            continue
        content = r["content"]
        if _looks_like_app_ticket_text(role, content):
            continue
        msgs.append({"role": role, "content": content})
    return msgs


_STOPWORDS = {
    "the", "a", "an", "and", "or", "to", "of", "in", "on", "for", "with", "my", "me",
    "is", "are", "do", "does", "did", "can", "could", "would", "should", "please",
    "i", "you", "we", "they", "it", "this", "that", "there", "here", "what", "where", "how",
    "tell", "give", "need", "want",
}

_TOKEN_RE = re.compile(r"[a-z0-9]+", re.IGNORECASE)


def _extract_keywords(text: str) -> List[str]:
    tokens = [t.lower() for t in _TOKEN_RE.findall(text or "")]
    tokens = [t for t in tokens if len(t) >= 3 and t not in _STOPWORDS]

    seen = set()
    out = []
    for t in tokens:
        if t not in seen:
            seen.add(t)
            out.append(t)
    return out


def _fts_query_from_keywords(keywords: List[str]) -> str:
    return "(" + " OR ".join(keywords) + ")"


def _fts_exists() -> bool:
    with conn_ctx() as conn:
        row = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='faqs_fts' LIMIT 1"
        ).fetchone()
        return row is not None


def find_best_faq_match(message: str) -> Optional[int]:
    """
    Anti-false-positive FAQ matching.
    """
    if not _fts_exists():
        return None

    keywords = _extract_keywords(message)

    if len(keywords) < 2:
        return None

    q = _fts_query_from_keywords(keywords)

    with conn_ctx() as conn:
        row = conn.execute(
            """
            SELECT f.id, f.question, f.answer, COALESCE(f.tags,'') AS tags,
                   bm25(faqs_fts) AS rank
            FROM faqs_fts
            JOIN faqs f ON f.id = faqs_fts.rowid
            WHERE faqs_fts MATCH ?
            ORDER BY rank
            LIMIT 1;
            """,
            (q,),
        ).fetchone()

    if not row:
        return None

    faq_id = int(row["id"])
    q_text = (row["question"] or "").lower()
    a_text = (row["answer"] or "").lower()
    tags = (row["tags"] or "").lower()

    overlap = 0
    tag_hit = 0
    for kw in keywords:
        if kw in q_text or kw in a_text:
            overlap += 1
        if kw in tags:
            tag_hit += 1

    if overlap < 2 and tag_hit < 1:
        return None

    return faq_id


def get_faq_answer_by_id(faq_id: int) -> Optional[str]:
    with conn_ctx() as conn:
        row = conn.execute("SELECT answer FROM faqs WHERE id = ?", (faq_id,)).fetchone()
        return row["answer"] if row else None


_HUMAN_SUPPORT_PATTERNS = [
    r"\bhuman\b",
    r"\breal person\b",
    r"\bsomeone else\b",
    r"\bit department\b",
    r"\bit support\b",
    r"\badmin\b",
    r"\bhelpdesk\b",
    r"\bsupport ticket\b",
    r"\bopen a ticket\b",
    r"\bcreate a ticket\b",
    r"\bcontact support\b",
    r"\bi need help\b",
    r"\byou can't help\b",
]

_HUMAN_RE = re.compile("|".join(_HUMAN_SUPPORT_PATTERNS), re.IGNORECASE)


def _wants_human_support(message: str) -> bool:
    return bool(_HUMAN_RE.search(message or ""))


_UNSURE_PATTERNS = [
    r"\bi'm not sure\b",
    r"\bi don't know\b",
    r"\bi can't\b",
    r"\bno access\b",
    r"\bnot enough information\b",
]

_UNSURE_RE = re.compile("|".join(_UNSURE_PATTERNS), re.IGNORECASE)

_CLARIFY_PATTERNS = [
    r"\bstarting point\b",
    r"\bdestination\b",
    r"\bwhich building\b",
    r"\bwhich room\b",
    r"\bwhich campus\b",
    r"\bwhich university\b",
]

_CLARIFY_RE = re.compile("|".join(_CLARIFY_PATTERNS), re.IGNORECASE)

_HELPFUL_MARKERS = [
    "check", "visit", "open", "go to", "portal", "website", "map",
    "email", "phone", "step", "1)", "2)", "http", "https",
]


def _looks_unsure(text: str) -> bool:
    return bool(_UNSURE_RE.search(text or ""))


def _is_clarifying(text: str) -> bool:
    return "?" in (text or "") and bool(_CLARIFY_RE.search(text or ""))


def _looks_helpful(text: str) -> bool:
    t = (text or "").lower()
    return len(t) > 140 or any(m in t for m in _HELPFUL_MARKERS)


def _should_suggest_ticket(ai_answer: str) -> bool:
    if _is_clarifying(ai_answer):
        return False
    if _looks_unsure(ai_answer) and not _looks_helpful(ai_answer):
        return True
    return False


def create_ticket(user: str, message: str) -> int:
    with conn_ctx() as conn:
        ts = now_iso()
        cur = conn.execute(
            "INSERT INTO tickets(user, message, status, created_at, updated_at) VALUES (?, ?, 'open', ?, ?)",
            (user or "anonymous", message, ts, ts),
        )
        return int(cur.lastrowid)


def handle_chat(user: str, message: str) -> Tuple[str, str, Optional[int]]:
    """Returns (answer, source, ticket_id)."""
    user = user or "anonymous"

    log_message(user, "user", message)

    if _wants_human_support(message):
        ticket_id = create_ticket(user, message)
        ans = (
            "I've created a support ticket so a human specialist can help you. "
            f"Your ticket ID is #{ticket_id}."
        )
        log_message(user, "assistant", ans)
        return ans, "ticket", ticket_id

    faq_id = find_best_faq_match(message)
    if faq_id is not None:
        ans = get_faq_answer_by_id(faq_id) or ""
        log_message(user, "assistant", ans)
        return ans, "faq", None

    history = load_recent_chat(user, limit=12)
    ai_answer = chat_completion(history)
    if ai_answer:
        lower = ai_answer.lower()
        if "created a support ticket" in lower or "ticket id" in lower:
            ai_answer = (
                "I can help, but I need a bit more detail. "
                "Which building, office, or department are you asking about?"
            )

        if _should_suggest_ticket(ai_answer):
            ai_answer += (
                "\n\nIf you'd like, I can create a support ticket "
                "so a human can assist you. Just say **create a ticket**."
            )

        log_message(user, "assistant", ai_answer)
        return ai_answer, "ai", None

    ticket_id = create_ticket(user, message)
    ans = (
        "I couldn't answer that automatically, so I've created a support ticket for you. "
        f"Your ticket ID is #{ticket_id}."
    )
    log_message(user, "assistant", ans)
    return ans, "ticket", ticket_id

