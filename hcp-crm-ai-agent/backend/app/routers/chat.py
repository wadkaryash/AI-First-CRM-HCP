import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from app import models, schemas
from app.database import get_db
from app.agent.graph import run_agent_turn

router = APIRouter(prefix="/api/chat", tags=["Conversational Agent"])


def _load_transcript(session: models.ChatSession) -> list:
    """Rehydrate LangChain message objects from the stored JSON transcript."""
    if not session.transcript:
        return []
    raw = json.loads(session.transcript)
    messages = []
    for m in raw:
        if m["role"] == "user":
            messages.append(HumanMessage(content=m["content"]))
        elif m["role"] == "assistant":
            messages.append(AIMessage(content=m["content"]))
    return messages


def _serialize_new_messages(messages: list) -> list:
    """Convert LangGraph's resulting message list into a JSON-friendly list,
    keeping only user/assistant turns (tool calls are summarized into the
    tool_calls list returned separately)."""
    out = []
    for m in messages:
        if isinstance(m, HumanMessage):
            out.append({"role": "user", "content": m.content})
        elif isinstance(m, AIMessage) and m.content:
            out.append({"role": "assistant", "content": m.content})
    return out


@router.post("/", response_model=schemas.ChatResponse)
def chat_turn(payload: schemas.ChatRequest, db: Session = Depends(get_db)):
    if payload.session_id:
        session = db.query(models.ChatSession).filter_by(id=payload.session_id).first()
        if not session:
            raise HTTPException(status_code=404, detail="Chat session not found")
    else:
        session = models.ChatSession(id=str(uuid.uuid4()), hcp_id=payload.hcp_id, transcript="[]")
        db.add(session)
        db.commit()
        db.refresh(session)

    history = _load_transcript(session)
    history.append(HumanMessage(content=payload.message))

    result = run_agent_turn(db, history)
    result_messages = result["messages"]

    # Collect tool call names invoked this turn, for the frontend demo/log view
    tool_calls = [m.name for m in result_messages if isinstance(m, ToolMessage)]

    # Final assistant reply is the last AIMessage with actual text content
    final_reply = ""
    for m in reversed(result_messages):
        if isinstance(m, AIMessage) and m.content:
            final_reply = m.content
            break

    # Persist transcript (only clean user/assistant turns, not tool internals)
    full_transcript = _serialize_new_messages(result_messages)
    session.transcript = json.dumps(full_transcript)

    interaction_out = None
    for m in result_messages:
        if isinstance(m, ToolMessage) and m.name in ("log_interaction", "edit_interaction"):
            try:
                data = json.loads(m.content)
                interaction_id = data.get("interaction_id")
                if interaction_id:
                    interaction = db.query(models.Interaction).filter_by(id=interaction_id).first()
                    if interaction:
                        interaction_out = schemas.InteractionOut.from_orm(interaction)
                        session.resulting_interaction_id = interaction.id
                        session.status = "completed"
            except (json.JSONDecodeError, TypeError):
                pass

    db.commit()

    return schemas.ChatResponse(
        session_id=session.id,
        reply=final_reply or "Got it.",
        tool_calls=tool_calls,
        interaction=interaction_out,
        status=session.status,
    )


@router.get("/{session_id}")
def get_chat_session(session_id: str, db: Session = Depends(get_db)):
    session = db.query(models.ChatSession).filter_by(id=session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")
    return {
        "session_id": session.id,
        "transcript": json.loads(session.transcript or "[]"),
        "status": session.status,
        "resulting_interaction_id": session.resulting_interaction_id,
    }
