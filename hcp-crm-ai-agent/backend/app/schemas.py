import datetime
from typing import Optional, List
from pydantic import BaseModel


class HCPBase(BaseModel):
    name: str
    specialty: Optional[str] = None
    institution: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    tier: Optional[str] = "B"


class HCPCreate(HCPBase):
    pass


class HCPOut(HCPBase):
    id: str
    created_at: datetime.datetime

    class Config:
        from_attributes = True


class InteractionBase(BaseModel):
    hcp_id: str
    interaction_type: Optional[str] = "Visit"
    channel: Optional[str] = "In-person"
    date: Optional[datetime.datetime] = None
    duration_minutes: Optional[float] = 0
    products_discussed: Optional[str] = None
    topics_discussed: Optional[str] = None
    samples_distributed: Optional[str] = None
    materials_shared: Optional[str] = None
    sentiment: Optional[str] = None
    summary: Optional[str] = None
    raw_notes: Optional[str] = None
    follow_up_required: Optional[bool] = False
    follow_up_date: Optional[datetime.datetime] = None
    follow_up_notes: Optional[str] = None
    source: Optional[str] = "form"


class InteractionCreate(InteractionBase):
    pass


class InteractionUpdate(BaseModel):
    interaction_type: Optional[str] = None
    channel: Optional[str] = None
    date: Optional[datetime.datetime] = None
    duration_minutes: Optional[float] = None
    products_discussed: Optional[str] = None
    topics_discussed: Optional[str] = None
    samples_distributed: Optional[str] = None
    materials_shared: Optional[str] = None
    sentiment: Optional[str] = None
    summary: Optional[str] = None
    raw_notes: Optional[str] = None
    follow_up_required: Optional[bool] = None
    follow_up_date: Optional[datetime.datetime] = None
    follow_up_notes: Optional[str] = None


class InteractionOut(InteractionBase):
    id: str
    created_at: datetime.datetime
    updated_at: datetime.datetime

    class Config:
        from_attributes = True


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    session_id: Optional[str] = None
    hcp_id: Optional[str] = None
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    tool_calls: List[str] = []
    interaction: Optional[InteractionOut] = None
    status: str = "in_progress"
