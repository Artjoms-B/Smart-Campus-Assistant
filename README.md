# Smart Campus Assistant (AI-Powered Helpdesk)

A cloud-ready, Python-first helpdesk chatbot for university students/staff. It provides:

- **Chatbot UI** (low-code) via **Streamlit**
- **Backend API** via **FastAPI**
- **AI via API** (OpenAI compatible) with graceful fallback if no key is provided
- **Local database** via **SQLite** (upgradeable to Postgres later)
- **FAQ lookup + Ticket creation**
- **Admin dashboard** to manage FAQs and view tickets/logs

This project is based on the requirements described in the provided assignment brief (low-code Python UI, cloud-based architecture, AI via API, local DB, chatbot interface). fileciteturn0file0

---

## Architecture

- Frontend (Streamlit) calls Backend (FastAPI) over HTTP
- Backend checks **FAQ DB** first, otherwise calls **AI API**
- If still unresolved, Backend creates a **Support Ticket**
- All conversations and actions are logged in SQLite

---

## Repository structure

```
smart-campus-assistant/
  backend/
    main.py              # FastAPI app (chat + admin endpoints)
    db.py                # SQLite connection + schema helpers
    models.py            # Pydantic models
    ai.py                # OpenAI-compatible API client + fallback
    services.py          # FAQ matching, ticket creation, logging
  frontend/
    app.py               # Streamlit UI (Chat + Admin tab)
  scripts/
    init_db.py           # Initialize DB + seed sample FAQs
  docs/
    architecture.puml    # PlantUML component diagram
    api_examples.md      # curl examples
  .env.example
  requirements.txt
```

---

## Quickstart (local)

### 1) Create venv + install

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
```

### 2) Configure environment

set your AI API key IN .env file.

- Works with OpenAI-compatible endpoints. Default is OpenAI.

### 3) Initialize the database

```bash
python -m scripts.init_db
```

### 4) Run the backend

```bash
uvicorn backend.main:app --reload --port 8000
```

### 5) Run the frontend

In a new terminal:

```bash
streamlit run frontend/app.py --server.port 8501
```

Open the UI at `http://localhost:8501`.

---

## Deployment notes (cloud)

- **Render/Railway/Google Cloud Run**: deploy the FastAPI backend as a web service.
- **Streamlit Community Cloud**: deploy the Streamlit frontend.
- For a single-service deployment, you can also run Streamlit and FastAPI in one container, but split services are cleaner.

SQLite is fine for demos. For multi-instance cloud deployments, switch to Postgres (e.g., Railway/Supabase) and replace `backend/db.py` with a Postgres driver.

---

## Admin access

The Admin tab in Streamlit provides:

- CRUD for FAQs
- Ticket list + status updates
- Conversation log viewer

For simplicity, this demo uses a basic admin password stored in env (`ADMIN_PASSWORD`). Replace with real auth (OAuth/Firebase/Supabase) if needed.

---

## License

MIT (for your student project use)
