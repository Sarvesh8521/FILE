from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import create_engine, or_
from sqlalchemy.orm import sessionmaker

from ..config import settings
from ..models.product_models import Product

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
async def get_products(
    skip: int = 0,
    limit: int = 20,
    search: str = "",
    db: Session = Depends(get_db)
):
    query = db.query(Product)
    
    if search:
        query = query.filter(
            or_(
                Product.sku.ilike(f"%{search}%"),
                Product.name.ilike(f"%{search}%"),
                Product.description.ilike(f"%{search}%")
            )
        )
    
    total = query.count()
    products = query.offset(skip).limit(limit).all()
    
    return {
        "products": [
            {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "description": p.description,
                "active": p.active,
                "created_at": p.created_at.isoformat() if p.created_at else None,
                "updated_at": p.updated_at.isoformat() if p.updated_at else None
            }
            for p in products
        ],
        "total": total,
        "skip": skip,
        "limit": limit
    }

@router.delete("/{product_id}")
async def delete_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(404, "Product not found")
    
    db.delete(product)
    db.commit()
    
    return {"message": "Product deleted successfully"}

@router.post("/bulk-delete")
async def bulk_delete_products(product_ids: list, db: Session = Depends(get_db)):
    if not product_ids:
        raise HTTPException(400, "No product IDs provided")
    
    result = db.query(Product).filter(Product.id.in_(product_ids)).delete()
    db.commit()
    
    return {"message": f"Deleted {result} products"}
