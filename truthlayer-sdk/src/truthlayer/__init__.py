"""
TruthLayer API SDK - AI-powered claim verification platform

Official Python SDK for TruthLayer's claim verification API.
Provides easy integration for certifying claims against authoritative sources.

Example:
    >>> from truthlayer import TruthLayer
    >>>
    >>> client = TruthLayer(api_key="tl_sk_your_key")
    >>> result = client.certify("Ibuprofen maximum daily dose is 3200mg")
    >>> print(f"Verdict: {result.verdict}")
"""

from .client import TruthLayer
from .models import (
    CertifyRequest,
    CertifyResponse,
    BatchCertifyRequest,
    BatchCertifyResponse,
    Certificate,
    VerificationRequest,
    VerificationResponse,
    ProofVerification,
)
from .errors import (
    TruthLayerError,
    AuthenticationError,
    RateLimitError,
    ValidationError,
    APIError,
)

__version__ = "0.1.0"
__all__ = [
    "TruthLayer",
    "CertifyRequest",
    "CertifyResponse",
    "BatchCertifyRequest",
    "BatchCertifyResponse",
    "Certificate",
    "VerificationRequest",
    "VerificationResponse",
    "ProofVerification",
    "TruthLayerError",
    "AuthenticationError",
    "RateLimitError",
    "ValidationError",
    "APIError",
]
