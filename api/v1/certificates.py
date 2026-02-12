"""
API Endpoint: GET /v1/certificates/{id}
Retrieve certificate details
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from api.schemas import CertificateDetail
from db import get_db
from db.models import Certificate
from datetime import datetime

router = APIRouter(prefix="/v1", tags=["certificates"])


@router.get("/certificates/{certificate_id}", response_model=CertificateDetail)
async def get_certificate(
    certificate_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Retrieve a certificate by ID.
    
    Returns full certificate details including:
    - Claim text
    - Verification metrics
    - Evidence used
    - Cryptographic proof hash
    - Expert review status
    - Expiration date
    """
    try:
        logger.info(f"Retrieving certificate: {certificate_id}")
        
        # Query certificate
        stmt = select(Certificate).where(Certificate.id == certificate_id)
        result = await db.execute(stmt)
        certificate = result.scalar_one_or_none()
        
        if not certificate:
            logger.warning(f"Certificate not found: {certificate_id}")
            raise HTTPException(status_code=404, detail="Certificate not found")
        
        # Check if expired
        if certificate.expires_at < datetime.utcnow():
            logger.warning(f"Certificate expired: {certificate_id}")
        
        logger.info(f"Certificate retrieved: {certificate_id}")
        return CertificateDetail.model_validate(certificate)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to retrieve certificate: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve certificate: {str(e)}")
