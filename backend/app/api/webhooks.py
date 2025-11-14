from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ..config import settings
from ..models.upload_models import Webhook, WebhookDelivery

router = APIRouter()

# Database setup
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/")
async def get_webhooks(db: Session = Depends(get_db)):
    webhooks = db.query(Webhook).all()
    return {
        "webhooks": [
            {
                "id": w.id,
                "url": w.url,
                "events": w.events,
                "active": w.active,
                "created_at": w.created_at.isoformat() if w.created_at else None
            }
            for w in webhooks
        ]
    }

@router.post("/")
async def create_webhook(webhook_data: dict, db: Session = Depends(get_db)):
    webhook = Webhook(
        url=webhook_data["url"],
        events=webhook_data["events"],
        secret=webhook_data.get("secret", ""),
        active=webhook_data.get("active", True)
    )
    db.add(webhook)
    db.commit()
    db.refresh(webhook)
    
    return {"message": "Webhook created successfully", "id": webhook.id}

@router.get("/deliveries")
async def get_webhook_deliveries(db: Session = Depends(get_db)):
    deliveries = db.query(WebhookDelivery).order_by(WebhookDelivery.attempted_at.desc()).limit(50).all()
    return {
        "deliveries": [
            {
                "id": d.id,
                "webhook_id": d.webhook_id,
                "event_type": d.event_type,
                "response_code": d.response_code,
                "succeeded": d.succeeded,
                "attempted_at": d.attempted_at.isoformat() if d.attempted_at else None
            }
            for d in deliveries
        ]
    }
