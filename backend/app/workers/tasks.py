from celery import Celery
import csv
import io
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from unidecode import unidecode

from ..config import settings
from ..services.s3_service import download_from_s3
from ..models.product_models import Product, ProductStaging
from ..models.upload_models import ImportJob

logger = logging.getLogger(__name__)

celery_app = Celery('product_import')
celery_app.conf.broker_url = settings.REDIS_URL
celery_app.conf.result_backend = settings.REDIS_URL

engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

@celery_app.task(bind=True, max_retries=3)
def process_csv_import(self, job_id: str, s3_key: str):
    db = SessionLocal()
    
    try:
        job = db.query(ImportJob).filter(ImportJob.job_id == job_id).first()
        if not job:
            logger.error(f"Job {job_id} not found")
            return
        
        job.status = "parsing"
        db.commit()
        
        # Stream download from S3
        csv_content = download_from_s3(s3_key)
        csv_file = io.StringIO(csv_content.decode('utf-8'))
        
        reader = csv.DictReader(csv_file)
        batch = []
        batch_size = 1000
        total_rows = 0
        error_count = 0
        error_samples = []
        
        job.status = "validating"
        db.commit()
        
        for row_num, row in enumerate(reader, 1):
            total_rows += 1
            
            # Validate and normalize
            normalized_row, errors = validate_and_normalize_row(row)
            
            if errors:
                error_count += 1
                if len(error_samples) < 10:
                    error_samples.append({
                        "row": row_num,
                        "errors": errors,
                        "data": row
                    })
                continue
            
            batch.append(normalized_row)
            
            if len(batch) >= batch_size:
                process_batch(db, job_id, batch)
                batch = []
                
                # Update progress
                job.processed_rows = row_num
                job.error_count = error_count
                job.error_sample = error_samples
                db.commit()
        
        # Process final batch
        if batch:
            process_batch(db, job_id, batch)
        
        # Final upsert from staging to main table
        job.status = "upserting"
        db.commit()
        
        upsert_from_staging(db, job_id)
        
        # Mark job complete
        job.status = "completed"
        job.total_rows = total_rows
        job.processed_rows = total_rows - error_count
        job.error_count = error_count
        job.error_sample = error_samples
        db.commit()
        
        logger.info(f"Import completed: {total_rows} rows, {error_count} errors")
        
    except Exception as exc:
        logger.error(f"Import failed: {str(exc)}")
        if 'job' in locals():
            job.status = "failed"
            db.commit()
        raise self.retry(countdown=60, exc=exc)
    finally:
        db.close()

def validate_and_normalize_row(row):
    errors = []
    normalized = {}
    
    # SKU validation and normalization
    sku = row.get('sku', '').strip()
    if not sku:
        errors.append("SKU is required")
    else:
        normalized['sku'] = unidecode(sku).lower().strip()
    
    # Name validation
    name = row.get('name', '').strip()
    if not name:
        errors.append("Name is required")
    else:
        normalized['name'] = unidecode(name).strip()
    
    # Description
    normalized['description'] = unidecode(row.get('description', '')).strip()
    
    # Active flag
    active = row.get('active', 'true').lower().strip()
    normalized['active'] = active in ('true', '1', 'yes')
    
    return normalized, errors

def process_batch(db, job_id, batch):
    """Insert batch into staging table"""
    staging_records = []
    for record in batch:
        staging_records.append({
            'job_id': job_id,
            'sku': record['sku'],
            'name': record['name'],
            'description': record['description'],
            'active': record['active']
        })
    
    if staging_records:
        db.bulk_insert_mappings(ProductStaging, staging_records)
        db.commit()

def upsert_from_staging(db, job_id):
    """Perform final upsert from staging to main table using PostgreSQL UPSERT"""
    upsert_sql = text("""
        INSERT INTO products (sku, name, description, active, updated_at)
        SELECT ps.sku, ps.name, ps.description, ps.active, NOW()
        FROM product_staging ps
        WHERE ps.job_id = :job_id AND ps.processed = false
        ON CONFLICT (LOWER(sku)) DO UPDATE SET
            name = EXCLUDED.name,
            description = EXCLUDED.description,
            active = EXCLUDED.active,
            updated_at = NOW()
    """)
    
    db.execute(upsert_sql, {"job_id": job_id})
    
    # Mark staging records as processed
    db.query(ProductStaging).filter(
        ProductStaging.job_id == job_id
    ).update({"processed": True})
    
    db.commit()
