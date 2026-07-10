"""
Tools available to the HCP Interaction LangGraph agent.

Each tool is a plain Python function decorated with @tool so LangGraph's
ToolNode can bind, call, and return structured results to the graph.
All tools operate on a SQLAlchemy session that is injected via functools.partial
at graph-build time (see graph.py) so the tool functions themselves stay
framework-agnostic and easy to unit test.
"""
import datetime
import json
from typing import Optional

from langchain_core.tools import tool
from sqlalchemy.orm import Session

from app import models
from app.agent.llm import llm_json_call

# ---------------------------------------------------------------------------
# Module-level session handle. graph.py sets this once per request via
# `set_db_session()` before invoking the agent, keeping tool signatures
# LangChain-compatible (LangChain tools cannot easily take extra
# non-LLM-visible args without custom binding).
# ---------------------------------------------------------------------------
_db: Optional[Session] = None


def set_db_session(session: Session):
    global _db
    _db = session


# ---------------------------------------------------------------------------
# Tool 1: Log Interaction
# ---------------------------------------------------------------------------
@tool
def log_interaction(hcp_name: str, raw_notes: str) -> str:
    """
    Log a new HCP interaction from free-text notes (typed or spoken by the rep).
    Uses the LLM to extract structured fields (interaction type, channel,
    products discussed, samples distributed, sentiment) and generate a
    concise summary, then persists a new Interaction row.

    Args:
        hcp_name: Name of the healthcare professional the rep interacted with.
        raw_notes: Free-text description of what happened during the interaction.
    """
    hcp = _find_or_create_hcp(hcp_name)

    extraction_prompt = f"""
You are a life-sciences CRM assistant. Extract structured data from a field
rep's raw notes about an interaction with a healthcare professional (HCP).

Raw notes: "{raw_notes}"

Return a JSON object with exactly these keys:
- interaction_type: one of ["Visit", "Call", "Email", "Conference", "Virtual Meeting"]
- channel: one of ["In-person", "Phone", "Email", "Video"]
- duration_minutes: integer estimate, 0 if not mentioned
- products_discussed: comma-separated product/brand names mentioned (empty string if none)
- samples_distributed: short description like "ProductA:5" or "" if none
- topics_discussed: comma-separated key topics (efficacy, side effects, dosing, pricing, etc.)
- sentiment: one of ["Positive", "Neutral", "Negative"] reflecting the HCP's receptiveness
- follow_up_required: true or false
- follow_up_notes: short string describing next steps, "" if none
- summary: a 1-2 sentence professional summary suitable for a CRM record
"""
    extracted = llm_json_call(extraction_prompt)

    interaction = models.Interaction(
        hcp_id=hcp.id,
        interaction_type=extracted.get("interaction_type", "Visit"),
        channel=extracted.get("channel", "In-person"),
        date=datetime.datetime.utcnow(),
        duration_minutes=extracted.get("duration_minutes", 0),
        products_discussed=extracted.get("products_discussed", ""),
        topics_discussed=extracted.get("topics_discussed", ""),
        samples_distributed=extracted.get("samples_distributed", ""),
        sentiment=extracted.get("sentiment", "Neutral"),
        summary=extracted.get("summary", raw_notes[:200]),
        raw_notes=raw_notes,
        follow_up_required=bool(extracted.get("follow_up_required", False)),
        follow_up_notes=extracted.get("follow_up_notes", ""),
        source="chat",
    )
    _db.add(interaction)
    _db.commit()
    _db.refresh(interaction)

    return json.dumps({
        "status": "logged",
        "interaction_id": interaction.id,
        "hcp": hcp.name,
        "summary": interaction.summary,
        "extracted_fields": extracted,
    })


# ---------------------------------------------------------------------------
# Tool 2: Edit Interaction
# ---------------------------------------------------------------------------
@tool
def edit_interaction(interaction_id: str, edit_instruction: str) -> str:
    """
    Modify a previously logged interaction using a natural-language instruction,
    e.g. "change sentiment to positive" or "add that 10 samples of ProductB were left".
    The LLM maps the instruction onto the interaction's editable fields, which
    are then patched on the existing record.

    Args:
        interaction_id: ID of the interaction to edit.
        edit_instruction: Natural language description of the desired change.
    """
    interaction = _db.query(models.Interaction).filter_by(id=interaction_id).first()
    if not interaction:
        return json.dumps({"status": "error", "message": f"No interaction found with id {interaction_id}"})

    current_state = {
        "interaction_type": interaction.interaction_type,
        "channel": interaction.channel,
        "duration_minutes": interaction.duration_minutes,
        "products_discussed": interaction.products_discussed,
        "topics_discussed": interaction.topics_discussed,
        "samples_distributed": interaction.samples_distributed,
        "sentiment": interaction.sentiment,
        "summary": interaction.summary,
        "follow_up_required": interaction.follow_up_required,
        "follow_up_notes": interaction.follow_up_notes,
    }

    patch_prompt = f"""
Current interaction record (JSON): {json.dumps(current_state)}

The field rep wants this change: "{edit_instruction}"

Return a JSON object containing ONLY the fields that should change, using the
same keys as the current record. Do not include unchanged fields. Values must
respect the same types/format as the current record.
"""
    patch = llm_json_call(patch_prompt)

    for key, value in patch.items():
        if hasattr(interaction, key):
            setattr(interaction, key, value)
    interaction.updated_at = datetime.datetime.utcnow()
    _db.commit()
    _db.refresh(interaction)

    return json.dumps({
        "status": "updated",
        "interaction_id": interaction.id,
        "changed_fields": patch,
    })


# ---------------------------------------------------------------------------
# Tool 3: Get HCP Interaction History
# ---------------------------------------------------------------------------
@tool
def get_hcp_history(hcp_name: str, limit: int = 5) -> str:
    """
    Retrieve the most recent logged interactions for a given HCP, so the rep
    (or the agent) has context before logging a new one (e.g. "what did we
    discuss with Dr. Mehta last time?").

    Args:
        hcp_name: Name of the healthcare professional.
        limit: Max number of past interactions to return.
    """
    hcp = _db.query(models.HCP).filter(models.HCP.name.ilike(f"%{hcp_name}%")).first()
    if not hcp:
        return json.dumps({"status": "not_found", "message": f"No HCP found matching '{hcp_name}'"})

    interactions = (
        _db.query(models.Interaction)
        .filter_by(hcp_id=hcp.id)
        .order_by(models.Interaction.date.desc())
        .limit(limit)
        .all()
    )
    history = [
        {
            "id": i.id,
            "date": i.date.isoformat() if i.date else None,
            "type": i.interaction_type,
            "products_discussed": i.products_discussed,
            "sentiment": i.sentiment,
            "summary": i.summary,
        }
        for i in interactions
    ]
    return json.dumps({"status": "ok", "hcp": hcp.name, "history": history})


# ---------------------------------------------------------------------------
# Tool 4: Schedule Follow-up
# ---------------------------------------------------------------------------
@tool
def schedule_follow_up(interaction_id: str, follow_up_when: str, follow_up_notes: str = "") -> str:
    """
    Set or update the follow-up date and notes on a logged interaction, e.g.
    "follow up in 2 weeks with the new efficacy data".

    Args:
        interaction_id: ID of the interaction to attach the follow-up to.
        follow_up_when: Natural language timeframe, e.g. "in 2 weeks", "next Monday", "2026-08-01".
        follow_up_notes: What the follow-up should cover.
    """
    interaction = _db.query(models.Interaction).filter_by(id=interaction_id).first()
    if not interaction:
        return json.dumps({"status": "error", "message": f"No interaction found with id {interaction_id}"})

    date_prompt = f"""
Today's date is {datetime.date.today().isoformat()}.
Convert this natural-language timeframe into a single ISO 8601 date (YYYY-MM-DD): "{follow_up_when}"
Return JSON: {{"date": "YYYY-MM-DD"}}
"""
    parsed = llm_json_call(date_prompt)
    try:
        follow_up_date = datetime.datetime.fromisoformat(parsed["date"])
    except Exception:
        follow_up_date = datetime.datetime.utcnow() + datetime.timedelta(days=7)

    interaction.follow_up_required = True
    interaction.follow_up_date = follow_up_date
    if follow_up_notes:
        interaction.follow_up_notes = follow_up_notes
    _db.commit()

    return json.dumps({
        "status": "scheduled",
        "interaction_id": interaction.id,
        "follow_up_date": follow_up_date.isoformat(),
        "follow_up_notes": interaction.follow_up_notes,
    })


# ---------------------------------------------------------------------------
# Tool 5: Get Product Info
# ---------------------------------------------------------------------------
@tool
def get_product_info(product_name: str) -> str:
    """
    Look up key messaging/indication for a product so the agent can help the
    rep recall talking points while logging or discussing an interaction.

    Args:
        product_name: Name of the product/brand.
    """
    product = _db.query(models.Product).filter(models.Product.name.ilike(f"%{product_name}%")).first()
    if not product:
        return json.dumps({"status": "not_found", "message": f"No product found matching '{product_name}'"})
    return json.dumps({
        "status": "ok",
        "name": product.name,
        "indication": product.indication,
        "key_message": product.key_message,
    })


ALL_TOOLS = [log_interaction, edit_interaction, get_hcp_history, schedule_follow_up, get_product_info]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _find_or_create_hcp(name: str) -> models.HCP:
    hcp = _db.query(models.HCP).filter(models.HCP.name.ilike(f"%{name}%")).first()
    if hcp:
        return hcp
    hcp = models.HCP(name=name)
    _db.add(hcp)
    _db.commit()
    _db.refresh(hcp)
    return hcp
