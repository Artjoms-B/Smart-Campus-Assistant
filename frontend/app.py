from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="Smart Campus Assistant", page_icon="🎓", layout="wide")


def backend_post(path: str, json: Dict[str, Any], headers: Optional[Dict[str, str]] = None) -> requests.Response:
    return requests.post(f"{BACKEND_URL}{path}", json=json, headers=headers or {}, timeout=30)


def backend_get(path: str, headers: Optional[Dict[str, str]] = None, params: Optional[Dict[str, Any]] = None) -> requests.Response:
    return requests.get(f"{BACKEND_URL}{path}", headers=headers or {}, params=params or {}, timeout=30)


def backend_put(path: str, json: Dict[str, Any], headers: Optional[Dict[str, str]] = None) -> requests.Response:
    return requests.put(f"{BACKEND_URL}{path}", json=json, headers=headers or {}, timeout=30)


def backend_delete(path: str, headers: Optional[Dict[str, str]] = None) -> requests.Response:
    return requests.delete(f"{BACKEND_URL}{path}", headers=headers or {}, timeout=30)


st.title("🎓 Smart Campus Assistant")
st.caption("Chatbot helpdesk with FAQ lookup, AI (optional), tickets, and admin dashboard.")

with st.sidebar:
    st.subheader("Settings")

    if "user" not in st.session_state:
        st.session_state["user"] = "anonymous"
    user_name = st.text_input("User", key="user_name", value=st.session_state["user"])
    st.session_state["current_user"] = (user_name or "anonymous").strip() or "anonymous"

    st.markdown("---")
    st.subheader("Admin")
    admin_password = st.text_input("Admin password", type="password")
    st.session_state["admin_password"] = admin_password


tab_chat, tab_admin = st.tabs(["💬 Chat", "🛠️ Admin"])


with tab_chat:
    if "messages" not in st.session_state:
        st.session_state["messages"] = []

    for m in st.session_state["messages"]:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    prompt = st.chat_input("Ask about schedules, labs, directions, IT support...")

    if prompt:
        st.session_state["messages"].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    current_user = st.session_state.get(
                        "current_user", st.session_state.get("user", "anonymous")
                    )
                    r = backend_post(
                        "/chat",
                        json={"user": current_user, "message": prompt},
                    )
                    if r.status_code >= 400:
                        st.error(f"Backend error: {r.status_code} — {r.text}")
                        answer = "Sorry, the server returned an error."
                    else:
                        data = r.json()
                        answer = data.get("answer", "")
                        source = data.get("source", "")
                        if source == "ticket" and data.get("ticket_id"):
                            answer += f"\n\n*(Created ticket #{data['ticket_id']})*"
                except Exception as e:
                    st.error(f"Could not reach backend at {BACKEND_URL}: {e}")
                    answer = "I couldn't connect to the backend service."

                st.markdown(answer)
                st.session_state["messages"].append({"role": "assistant", "content": answer})



with tab_admin:
    st.subheader("Admin Dashboard")

    if not st.session_state.get("admin_password"):
        st.info("Enter the admin password in the sidebar to manage FAQs, tickets, and logs.")
        st.stop()

    admin_headers = {"X-Admin-Password": st.session_state["admin_password"]}

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### FAQs")
        if st.button("Refresh FAQs"):
            st.session_state.pop("faqs", None)

        if "faqs" not in st.session_state:
            r = backend_get("/admin/faqs", headers=admin_headers)
            if r.status_code == 200:
                st.session_state["faqs"] = r.json()
            else:
                st.error(f"Unauthorized or error: {r.status_code} — {r.text}")
                st.stop()

        faqs = st.session_state.get("faqs", [])
        st.dataframe(faqs, use_container_width=True, hide_index=True)

        with st.expander("Add / Update FAQ", expanded=False):
            faq_id = st.number_input("FAQ id (leave 0 to create)", min_value=0, step=1, value=0)
            q = st.text_input("Question")
            a = st.text_area("Answer")
            tags = st.text_input("Tags (comma separated)")

            if st.button("Save FAQ"):
                payload = {"question": q, "answer": a, "tags": tags}
                if faq_id and faq_id > 0:
                    r = backend_put(f"/admin/faqs/{faq_id}", json=payload, headers=admin_headers)
                else:
                    r = backend_post("/admin/faqs", json=payload, headers=admin_headers)

                if r.status_code in (200, 201):
                    st.success("Saved.")
                    st.session_state.pop("faqs", None)
                else:
                    st.error(f"Save failed: {r.status_code} — {r.text}")

        with st.expander("Delete FAQ", expanded=False):
            del_id = st.number_input("FAQ id to delete", min_value=0, step=1, value=0, key="del_faq")
            if st.button("Delete"):
                r = backend_delete(f"/admin/faqs/{del_id}", headers=admin_headers)
                if r.status_code == 200:
                    st.success("Deleted.")
                    st.session_state.pop("faqs", None)
                else:
                    st.error(f"Delete failed: {r.status_code} — {r.text}")

    with col2:
        st.markdown("### Tickets")
        status_filter = st.selectbox("Filter", options=["(all)", "open", "in_progress", "resolved", "closed"], index=0)

        params = {} if status_filter == "(all)" else {"status": status_filter}
        r = backend_get("/admin/tickets", headers=admin_headers, params=params)
        if r.status_code == 200:
            tickets = r.json()
            st.dataframe(tickets, use_container_width=True, hide_index=True)
        else:
            st.error(f"Tickets error: {r.status_code} — {r.text}")

        with st.expander("Update ticket status", expanded=False):
            t_id = st.number_input("Ticket id", min_value=1, step=1, value=1)
            new_status = st.selectbox("New status", options=["open", "in_progress", "resolved", "closed"], index=1)
            if st.button("Update"):
                r = backend_put(
                    f"/admin/tickets/{t_id}",
                    json={"status": new_status},
                    headers=admin_headers,
                )
                if r.status_code == 200:
                    st.success("Updated.")
                else:
                    st.error(f"Update failed: {r.status_code} — {r.text}")

    with col3:
        st.markdown("### Logs")
        limit = st.slider("Rows", min_value=50, max_value=500, value=200, step=50)
        r = backend_get("/admin/logs", headers=admin_headers, params={"limit": limit})
        if r.status_code == 200:
            logs = r.json()
            st.dataframe(logs, use_container_width=True, hide_index=True)
        else:
            st.error(f"Logs error: {r.status_code} — {r.text}")
