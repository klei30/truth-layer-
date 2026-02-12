"""
API Key Management Endpoints
Allows users to generate and manage API keys
"""
import secrets
import hashlib
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, insert, delete
from pydantic import BaseModel, Field, EmailStr
from loguru import logger

from db import get_db


router = APIRouter(prefix="/v1/auth", tags=["authentication"])


# ---------- Schemas ----------

class APIKeyRequest(BaseModel):
    """Request to generate a new API key"""
    name: str = Field(..., description="Name/label for this API key", min_length=3, max_length=100)
    email: Optional[str] = Field(None, description="Contact email (optional)")


class APIKeyResponse(BaseModel):
    """Response containing the generated API key"""
    api_key: str = Field(..., description="Your new API key - SAVE THIS, it won't be shown again!")
    key_id: str = Field(..., description="Key ID for reference")
    name: str
    created_at: datetime
    message: str = "Save this API key securely. It will not be shown again."


class APIKeyInfo(BaseModel):
    """Info about an existing API key (without the actual key)"""
    key_id: str
    name: str
    key_prefix: str = Field(..., description="First 8 characters of the key")
    created_at: datetime
    last_used: Optional[datetime] = None


# ---------- In-Memory Storage (replace with DB in production) ----------

# For demo purposes, we store keys in memory
# In production, use the database with hashed keys
_api_keys_store = {
    # Default dev key
    "truthlayer_dev_key_2024": {
        "key_id": "dev-default",
        "name": "Development Key",
        "email": "admin@truthlayer.io",
        "created_at": datetime(2024, 1, 1),
        "key_hash": hashlib.sha256("truthlayer_dev_key_2024".encode()).hexdigest()
    }
}


def _generate_api_key() -> str:
    """Generate a secure random API key"""
    # Format: tl_live_<32 random chars>
    random_part = secrets.token_hex(16)
    return f"tl_live_{random_part}"


def _hash_key(key: str) -> str:
    """Hash an API key for storage"""
    return hashlib.sha256(key.encode()).hexdigest()


# ---------- Endpoints ----------

@router.post("/keys", response_model=APIKeyResponse)
async def generate_api_key(request: APIKeyRequest):
    """
    Generate a new API key.
    
    **Important**: Save the returned API key immediately. 
    It will not be shown again for security reasons.
    
    Usage:
    ```
    curl -X POST http://localhost:8000/v1/auth/keys \\
      -H "Content-Type: application/json" \\
      -d '{"name": "My App", "email": "dev@myapp.com"}'
    ```
    """
    try:
        # Generate new key
        api_key = _generate_api_key()
        key_id = f"key_{secrets.token_hex(4)}"
        
        # Store hashed key
        _api_keys_store[api_key] = {
            "key_id": key_id,
            "name": request.name,
            "email": request.email,
            "created_at": datetime.utcnow(),
            "key_hash": _hash_key(api_key)
        }
        
        logger.info(f"Generated new API key: {key_id} for {request.name}")
        
        return APIKeyResponse(
            api_key=api_key,
            key_id=key_id,
            name=request.name,
            created_at=datetime.utcnow()
        )
        
    except Exception as e:
        logger.error(f"Failed to generate API key: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/keys", response_model=list[APIKeyInfo])
async def list_api_keys():
    """
    List all API keys (without exposing the actual keys).
    
    Shows key prefix (first 8 chars) for identification.
    """
    keys = []
    for key, data in _api_keys_store.items():
        keys.append(APIKeyInfo(
            key_id=data["key_id"],
            name=data["name"],
            key_prefix=key[:8] + "...",
            created_at=data["created_at"],
            last_used=data.get("last_used")
        ))
    return keys


@router.delete("/keys/{key_id}")
async def revoke_api_key(key_id: str):
    """
    Revoke/delete an API key by its ID.
    
    The key will immediately stop working.
    """
    # Find and remove the key
    key_to_remove = None
    for key, data in _api_keys_store.items():
        if data["key_id"] == key_id:
            key_to_remove = key
            break
    
    if not key_to_remove:
        raise HTTPException(status_code=404, detail="API key not found")
    
    if key_id == "dev-default":
        raise HTTPException(status_code=400, detail="Cannot revoke the default development key")
    
    del _api_keys_store[key_to_remove]
    logger.info(f"Revoked API key: {key_id}")
    
    return {"message": f"API key {key_id} has been revoked", "key_id": key_id}


# Export store for middleware validation
def get_valid_keys() -> set:
    """Get all valid API keys for middleware validation"""
    return set(_api_keys_store.keys())
