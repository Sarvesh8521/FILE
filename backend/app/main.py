from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine
from prometheus_client import make_asgi_app

from .config import settings
from .models.product_models import Base as ProductBase
from .models.upload_models import Base as UploadBase

# Create tables
engine = create_engine(settings.DATABASE_URL)
ProductBase.metadata.create_all(bind=engine)
UploadBase.metadata.create_all(bind=engine)

app = FastAPI(title="Product Import System", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Metrics
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

@app.get("/")
async def root():
    return {"message": "Product Import System API"}

@app.get("/health")
async def health():
    return {"status": "healthy"}

# Import and include routers
from .api.uploads import router as uploads_router
from .api.products import router as products_router
from .api.webhooks import router as webhooks_router

app.include_router(uploads_router, prefix="/api/uploads", tags=["uploads"])
app.include_router(products_router, prefix="/api/products", tags=["products"])
app.include_router(webhooks_router, prefix="/api/webhooks", tags=["webhooks"])
