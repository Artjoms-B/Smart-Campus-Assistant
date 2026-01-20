from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Union

import requests
from dotenv import load_dotenv

load_dotenv()


@dataclass
class AIConfig:
    api_key: str
    base_url: str
    model: str


def _normalize_base_url(raw: str) -> str:
    """
    Accepts:
      - https://api.openai.com/v1
      - https://router.huggingface.co/v1
      - https://router.huggingface.co   (we'll append /v1)
    Returns base without trailing slash.
    """
    base = (raw or "").strip().rstrip("/")
    if not base:
        return "https://api.openai.com/v1"

    if "router.huggingface.co" in base and not base.endswith("/v1"):
        base = base + "/v1"

    if "api.openai.com" in base and not base.endswith("/v1"):
        base = base + "/v1"

    return base


def get_ai_config() -> Optional[AIConfig]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return None

    base_url = _normalize_base_url(os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"

    return AIConfig(api_key=api_key, base_url=base_url, model=model)


SYSTEM_PROMPT = (
    "You are a university campus helpdesk assistant.\n"
    "You DO have access to the conversation history provided in the messages.\n"
    "Use it for context.\n"
    "\n"
    "You MAY answer factual questions (e.g., addresses, phone numbers, emails) "
    "from your general knowledge. If you are not 100% sure, say so and suggest verifying "
    "on the official website, but still provide the infjrmation.\n"
    "\n"
    "Never mention tickets or say you created a support ticket.\n"
    "Never say you can't remember previous messages (history is provided).\n"
    "Be concise and helpful.\n"
)


_THINK_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL | re.IGNORECASE)


def _strip_think(text: str) -> str:
    return _THINK_RE.sub("", text).strip()


ChatInput = Union[str, List[Dict[str, str]]]


def chat_completion(chat: ChatInput) -> Optional[str]:
    """
    Returns AI response text, or None if AI is not configured or the call fails.

    Supports:
      - chat as a single user string
      - chat as a list of messages: [{"role":"user","content":"..."}, {"role":"assistant","content":"..."}]
    """
    cfg = get_ai_config()
    if cfg is None:
        return None

    url = f"{cfg.base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {cfg.api_key}",
        "Content-Type": "application/json",
    }

    messages: List[Dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT}]

    if isinstance(chat, str):
        messages.append({"role": "user", "content": chat})
    else:
        for m in chat:
            role = (m.get("role") or "").strip()
            content = (m.get("content") or "").strip()
            if role and content:
                messages.append({"role": role, "content": content})

    payload: Dict[str, Any] = {
        "model": cfg.model,
        "messages": messages,
        "temperature": 0.3,
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=60)

        if resp.status_code >= 400:
            print("AI ERROR")
            print("AI URL:", url)
            print("AI MODEL:", cfg.model)
            print("AI STATUS:", resp.status_code)
            print("AI BODY:", resp.text[:800])
            return None

        data = resp.json()
        text = data["choices"][0]["message"]["content"]
        return _strip_think(text)

    except Exception as e:
        print("AI EXCEPTION:", repr(e))
        return None