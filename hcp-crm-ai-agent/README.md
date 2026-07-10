# AI-First CRM — HCP Module: Log Interaction Screen

An AI-first CRM module for pharma/life-sciences field representatives to log
interactions with Healthcare Professionals (HCPs) either through a
**structured form** or a **conversational chat interface** powered by a
**LangGraph** agent running on **Groq** LLMs.

---

## 1. What this is

Field reps currently spend a lot of time filling out rigid CRM forms after
every HCP visit or call. This project lets them either:

- Fill in a traditional structured form (fast, precise, no AI needed), **or**
- Just type/describe what happened in plain language — an LLM-powered
  LangGraph agent extracts the structured fields (interaction type, products
  discussed, sentiment, samples left, follow-ups, etc.), logs it, and can
  edit or look up past interactions conversationally.

Both paths write to the same underlying `Interaction` records, so reports and
the HCP interaction history stay consistent regardless of which mode was used.

---

## 2. Architecture

```
┌────────────────────┐        REST (JSON)        ┌──────────────────────────┐
│   React + Redux     │ ─────────────────────────▶ │   FastAPI (Python)      │
│   Log Interaction    │                            │                          │
│   Screen             │ ◀───────────────────────── │  /api/hcps               │
│  - Structured Form    │                            │  /api/interactions       │
│  - Chat Interface      │                            │  /api/chat  ──────────┐  │
└────────────────────┘                            │                        │  │
                                                   │                        ▼  │
                                                   │              ┌──────────────┐
                                                   │              │  LangGraph   │
                                                   │              │  ReAct Agent │
                                                   │              │ (Groq LLM)   │
                                                   │              └──────┬───────┘
                                                   │                     │ tool calls
                                                   │              ┌──────▼───────────────┐
                                                   │              │ 5 Tools:              │
                                                   │              │ log_interaction        │
                                                   │              │ edit_interaction       │
                                                   │              │ get_hcp_history        │
                                                   │              │ schedule_follow_up     │
                                                   │              │ get_product_info       │
                                                   │              └──────┬────────────────┘
                                                   │                     │
                                                   │              ┌──────▼───────┐
                                                   └─────────────▶│ Postgres/MySQL│
                                                                  │  (SQLAlchemy) │
                                                                  └──────────────┘
```

**Frontend:** React 18 + Redux Toolkit, Google Inter font, plain CSS (no UI
kit) so the design stays lightweight and easy to theme.

**Backend:** FastAPI, SQLAlchemy ORM (works against SQLite for local dev, or
Postgres/MySQL in production via `DATABASE_URL`).

**AI Agent:** LangGraph `StateGraph` implementing a standard ReAct loop
(`agent` node ↔ `tools` node) using `langchain-groq`'s `ChatGroq` client,
bound with 5 tools. Primary model is **`gemma2-9b-it`** (fast/cheap for
extraction-heavy tool calls); the tools fall back to
**`llama-3.3-70b-versatile`** if the primary model's JSON output can't be
parsed cleanly (see `app/agent/llm.py::llm_json_call`).

---

## 3. The LangGraph Agent

### Role
The agent sits behind the "Conversational" mode of the Log Interaction
screen. It acts as the rep's assistant: it decides, turn by turn, whether to
just reply, or to call one of its tools to actually read/write CRM data. It
keeps the conversation stateful per session (`ChatSession` in the DB stores
the transcript so context carries across turns).

### The 5 Tools (`app/agent/tools.py`)

1. **`log_interaction(hcp_name, raw_notes)`** — **(required tool #1)**
   Takes the rep's free-text description of an interaction. Calls the LLM
   with a structured-extraction prompt to pull out: interaction type,
   channel, duration, products discussed, samples distributed, topics,
   sentiment, and a generated summary — then writes a new `Interaction` row.
   The LLM is also used to decide `follow_up_required` and draft
   `follow_up_notes` if the notes imply next steps.

2. **`edit_interaction(interaction_id, edit_instruction)`** — **(required
   tool #2)** Takes a natural-language change request (e.g. "change
   sentiment to positive", "add that we discussed pricing too") plus the
   current record's field values, and asks the LLM to return *only* the
   fields that should change as a JSON patch. That patch is applied directly
   to the existing SQL row (no destructive rewrite of untouched fields).

3. **`get_hcp_history(hcp_name, limit)`** — Retrieves the N most recent
   logged interactions for an HCP so the agent (or rep) has context, e.g.
   "what did we discuss with Dr. Mehta last time?" before logging a new
   interaction or following up.

4. **`schedule_follow_up(interaction_id, follow_up_when, follow_up_notes)`**
   — Lets the rep say things like "follow up in 2 weeks with the new
   efficacy data." The tool asks the LLM to resolve the relative date
   expression into an ISO date, then updates `follow_up_date` /
   `follow_up_notes` on the interaction.

5. **`get_product_info(product_name)`** — Looks up indication / key
   messaging for a product from the `Product` table, so the agent can remind
   the rep of talking points while discussing or logging an interaction.

All tools are plain `@tool`-decorated functions bound to the Groq LLM via
`llm.bind_tools(...)`; LangGraph's prebuilt `ToolNode` + `tools_condition`
handle the routing between "call a tool" and "produce a final answer."

---

## 4. Project structure

```
hcp-crm/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI app, CORS, seed data, startup
│   │   ├── database.py            # SQLAlchemy engine/session (Postgres/MySQL/SQLite)
│   │   ├── models.py              # HCP, Product, Interaction, ChatSession tables
│   │   ├── schemas.py             # Pydantic request/response models
│   │   ├── agent/
│   │   │   ├── llm.py             # Groq client wrapper + JSON-safe LLM calls
│   │   │   ├── tools.py           # The 5 LangGraph tools
│   │   │   └── graph.py           # LangGraph StateGraph (ReAct agent loop)
│   │   └── routers/
│   │       ├── hcp.py             # HCP CRUD
│   │       ├── interactions.py    # Structured-form CRUD (no LLM)
│   │       └── chat.py            # Conversational endpoint -> runs the agent
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── app/
    │   │   ├── store.js           # Redux store
    │   │   └── api.js             # Axios client
    │   ├── features/
    │   │   ├── hcp/hcpSlice.js
    │   │   ├── interactions/interactionsSlice.js
    │   │   └── chat/chatSlice.js
    │   ├── components/
    │   │   ├── LogInteractionScreen.jsx   # Main screen (form/chat toggle)
    │   │   ├── InteractionForm.jsx        # Structured form path
    │   │   ├── ChatInterface.jsx          # Conversational path (agent)
    │   │   ├── InteractionList.jsx        # Recent interactions for selected HCP
    │   │   └── HcpSelector.jsx
    │   ├── styles/global.css       # Google Inter font, design tokens
    │   ├── App.jsx
    │   └── main.jsx
    ├── index.html
    ├── package.json
    └── vite.config.js
```

---

## 5. Setup & running locally

### Prerequisites
- Python 3.10+
- Node.js 18+
- A Groq API key: create one for free at https://console.groq.com/keys
- (Optional) Postgres or MySQL — SQLite is used by default with zero setup.

### Backend

```bash
cd backend
python3 -m venv venv && source venv/bin/activate     # optional but recommended
pip install -r requirements.txt

cp .env.example .env
# then edit .env and set GROQ_API_KEY=<your key>
# DATABASE_URL defaults to sqlite:///./hcp_crm.db — change it if you want
# to point at Postgres/MySQL instead, e.g.:
# DATABASE_URL=postgresql+psycopg2://user:password@localhost:5432/hcp_crm

uvicorn app.main:app --reload --port 8000
```

The API will be live at `http://localhost:8000` (interactive docs at
`http://localhost:8000/docs`). On first startup it auto-creates tables and
seeds 3 demo HCPs and 3 demo products so the app is immediately demo-able.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env   # VITE_API_BASE_URL defaults to http://localhost:8000
npm run dev
```

Open `http://localhost:5173`. Pick an HCP from the dropdown, then toggle
between **Structured Form** and **Conversational** to log an interaction
either way.

### Try the conversational agent
With the backend running and a valid `GROQ_API_KEY`, type something like:

> "Visited Dr. Mehta today, discussed CardioPlus efficacy data, left 5
> samples, she was very receptive."

The agent will call `log_interaction`, extract the structured fields, and
reply confirming what was logged. Follow up with:

> "Actually change the sentiment to neutral"

...to trigger `edit_interaction`, or:

> "What did we discuss with Dr. Mehta last time?"

...to trigger `get_hcp_history`.

---

## 6. Design notes / assumptions

- **Structured form and chat share the same database schema** — the chat
  path just uses the LLM to populate the same fields a rep would otherwise
  type into the form, so reporting doesn't need to distinguish source
  (though `interaction.source` is still tracked for analytics).
- **`gemma2-9b-it` as primary model** keeps tool-call latency low for what
  are mostly extraction/classification tasks; `llama-3.3-70b-versatile` is
  used as an automatic fallback if the smaller model's JSON output doesn't
  parse (see `llm_json_call`), trading latency for reliability only when
  needed.
- **Sessions are persisted** (`ChatSession.transcript`) so a rep can leave
  and resume a conversational logging session without losing context.
- Auth/multi-tenant/role-based access is intentionally out of scope for this
  assignment — the focus is the AI agent + Log Interaction UX.

---

## 7. Deliverables checklist

- [x] Structured form + conversational chat on one Log Interaction screen
- [x] React + Redux frontend
- [x] FastAPI backend
- [x] LangGraph agent
- [x] Groq (`gemma2-9b-it`, fallback `llama-3.3-70b-versatile`)
- [x] Postgres/MySQL-compatible SQLAlchemy models (SQLite for local dev)
- [x] Google Inter font
- [x] 5 tools incl. required `log_interaction` and `edit_interaction`
