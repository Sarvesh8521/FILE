from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
import uuid
import logging
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ..config import settings
from ..models.upload_models import ImportJob
from ..workers.tasks import process_csv_import
from ..services.s3_service import upload_to_s3

router = APIRouter()
logger = logging.getLogger(__name__)

# Database setup
engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.post("/upload")
async def upload_csv(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = next(get_db())
):
    if not file.filename.endswith('.csv'):
        raise HTTPException(400, "Only CSV files are supported")
    
    job_id = str(uuid.uuid4())
    
    # Create job record
    job = ImportJob(job_id=job_id, filename=file.filename, status="uploading")
    db.add(job)
    db.commit()
    
    try:
        # Stream upload to S3
        s3_key = f"uploads/{job_id}/{file.filename}"
        file_size = await upload_to_s3(file, s3_key)
        
        # Update job and enqueue processing
        job.status = "queued"
        db.commit()
        
        # Start background processing
        process_csv_import.delay(job_id, s3_key)
        
        return {
            "job_id": job_id,
            "status": "uploaded",
            "message": "File uploaded successfully, processing started"
        }
        
    except Exception as e:
        logger.error(f"Upload failed: {str(e)}")
        job.status = "failed"
        db.commit()
        raise HTTPException(500, f"Upload failed: {str(e)}")

@router.get("/{job_id}/status")
async def get_job_status(job_id: str, db: Session = next(get_db())):
    job = db.query(ImportJob).filter(ImportJob.job_id == job_id).first()
    if not job:
        raise HTTPException(404, "Job not found")
    
    return {
        "job_id": job.job_id,
        "status": job.status,
        "total_rows": job.total_rows,
        "processed_rows": job.processed_rows,
        "error_count": job.error_count,
        "error_sample": job.error_sample or [],
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None
    }
