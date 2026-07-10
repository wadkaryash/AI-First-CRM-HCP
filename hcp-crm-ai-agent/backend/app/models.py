import datetime
import uuid

from sqlalchemy import Column, String, DateTime, Text, ForeignKey, Float, Boolean
from sqlalchemy.orm import relationship

from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class HCP(Base):
    """Healthcare Professional master record."""
    __tablename__ = "hcps"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False)
    specialty = Column(String(255))
    institution = Column(String(255))
    email = Column(String(255))
    phone = Column(String(50))
    tier = Column(String(20), default="B")  # A/B/C tiering for sales priority
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    interactions = relationship("Interaction", back_populates="hcp", cascade="all, delete-orphan")


class Product(Base):
    """Product/brand master data used for product-info lookups."""
    __tablename__ = "products"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    name = Column(String(255), nullable=False)
    indication = Column(String(255))
    key_message = Column(Text)


class Interaction(Base):
    """A logged HCP interaction (call, visit, email, etc.)."""
    __tablename__ = "interactions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    hcp_id = Column(String(36), ForeignKey("hcps.id"), nullable=False)

    interaction_type = Column(String(50), default="Visit")  # Visit, Call, Email, Conference
    channel = Column(String(50), default="In-person")
    date = Column(DateTime, default=datetime.datetime.utcnow)
    duration_minutes = Column(Float, default=0)

    products_discussed = Column(Text)   # comma-separated product names
    topics_discussed = Column(Text)     # free-text or LLM-extracted topics
    samples_distributed = Column(Text)  # e.g. "ProductA:5, ProductB:2"
    materials_shared = Column(Text)

    sentiment = Column(String(20))      # Positive / Neutral / Negative (LLM-derived)
    summary = Column(Text)              # LLM-generated summary
    raw_notes = Column(Text)            # original free-text/chat transcript from rep

    follow_up_required = Column(Boolean, default=False)
    follow_up_date = Column(DateTime, nullable=True)
    follow_up_notes = Column(Text)

    source = Column(String(20), default="form")  # "form" or "chat"
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    hcp = relationship("HCP", back_populates="interactions")


class ChatSession(Base):
    """Stores conversational logging sessions handled by the LangGraph agent."""
    __tablename__ = "chat_sessions"

    id = Column(String(36), primary_key=True, default=gen_uuid)
    hcp_id = Column(String(36), ForeignKey("hcps.id"), nullable=True)
    transcript = Column(Text)  # JSON-encoded list of {role, content}
    status = Column(String(20), default="in_progress")  # in_progress, completed
    resulting_interaction_id = Column(String(36), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
