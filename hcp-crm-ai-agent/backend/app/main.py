import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.database import engine, Base, SessionLocal
from app import models
from app.routers import hcp, interactions, chat

load_dotenv()

app = FastAPI(
    title="AI-First CRM - HCP Interaction API",
    description="FastAPI backend powering the Log Interaction screen (structured form + LangGraph conversational agent).",
    version="1.0.0",
)

origins = [os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

app.include_router(hcp.router)
app.include_router(interactions.router)
app.include_router(chat.router)


@app.on_event("startup")
def seed_demo_data():
    """Seed a handful of HCPs and products so the app is demo-able out of the box."""
    db = SessionLocal()
    try:
        if db.query(models.HCP).count() == 0:
            demo_hcps = [
                models.HCP(name="Dr. Anita Mehta", specialty="Cardiology", institution="Fortis Hospital", tier="A"),
                models.HCP(name="Dr. Rohan Kapoor", specialty="Endocrinology", institution="Apollo Clinic", tier="B"),
                models.HCP(name="Dr. Sara Iyer", specialty="Oncology", institution="Tata Memorial", tier="A"),
            ]
            db.add_all(demo_hcps)

        if db.query(models.Product).count() == 0:
            demo_products = [
                models.Product(
                    name="CardioPlus",
                    indication="Hypertension / Heart Failure",
                    key_message="Once-daily dosing with proven 24-hour BP control and strong tolerability data.",
                ),
                models.Product(
                    name="GlucoBalance",
                    indication="Type 2 Diabetes",
                    key_message="Superior HbA1c reduction vs. standard of care with low hypoglycemia risk.",
                ),
                models.Product(
                    name="OncoShield",
                    indication="Non-small cell lung cancer",
                    key_message="Extended progression-free survival demonstrated in Phase III trial data.",
                ),
            ]
            db.add_all(demo_products)

        db.commit()
    finally:
        db.close()


@app.get("/")
def root():
    return {"status": "ok", "service": "AI-First CRM - HCP Module API"}


@app.get("/api/health")
def health():
    return {"status": "healthy"}
