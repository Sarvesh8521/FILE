from sqlalchemy import Column, Integer, String, Boolean, Text, DateTime, func, Index
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class Product(Base):
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(100), nullable=False, unique=True)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    __table_args__ = (
        Index('idx_sku_lower', func.lower(sku), unique=True),
        Index('idx_product_active', active),
    )

class ProductStaging(Base):
    __tablename__ = "product_staging"
    
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String(100), nullable=False, index=True)
    sku = Column(String(100), nullable=False)
    name = Column(String(200), nullable=False)
    description = Column(Text)
    active = Column(Boolean, default=True)
    validation_errors = Column(Text)
    processed = Column(Boolean, default=False)
    
    __table_args__ = (
        Index('idx_staging_job_sku', job_id, sku, unique=True),
    )
