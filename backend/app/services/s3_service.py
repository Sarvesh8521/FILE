import boto3
from fastapi import UploadFile
import logging
from ..config import settings

logger = logging.getLogger(__name__)

# Configure S3 client (works with both AWS S3 and MinIO)
s3_client = boto3.client(
    's3',
    aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
    aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    endpoint_url=settings.AWS_ENDPOINT_URL if hasattr(settings, 'AWS_ENDPOINT_URL') else None,
    region_name=settings.AWS_REGION
)

async def upload_to_s3(file: UploadFile, key: str) -> int:
    """Stream upload file to S3 and return file size"""
    file_size = 0
    try:
        # For simplicity, we'll upload the whole file (for large files, use multipart upload)
        contents = await file.read()
        file_size = len(contents)
        
        s3_client.put_object(
            Bucket=settings.AWS_S3_BUCKET,
            Key=key,
            Body=contents,
            ContentType=file.content_type
        )
        
        logger.info(f"Uploaded {file_size} bytes to S3: {key}")
        return file_size
        
    except Exception as e:
        logger.error(f"S3 upload failed: {str(e)}")
        raise e

def download_from_s3(key: str) -> bytes:
    """Download file from S3"""
    try:
        response = s3_client.get_object(
            Bucket=settings.AWS_S3_BUCKET,
            Key=key
        )
        return response['Body'].read()
    except Exception as e:
        logger.error(f"S3 download failed: {str(e)}")
        raise e
