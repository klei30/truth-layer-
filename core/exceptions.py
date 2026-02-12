"""
TruthLayer Custom Exceptions
Centralized exception hierarchy for the verification platform.
"""

class TruthLayerError(Exception):
    """Base exception for all TruthLayer errors"""
    def __init__(self, message: str, details: dict = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}

class CertificationError(TruthLayerError):
    """Exception raised during the certification process"""
    pass

class RetrievalError(TruthLayerError):
    """Exception raised during evidence retrieval"""
    pass

class ValidationError(TruthLayerError):
    """Exception raised during data or claim validation"""
    pass

class HalluGraphError(TruthLayerError):
    """Exception raised during HalluGraph analysis"""
    pass

class ExpertReviewError(TruthLayerError):
    """Exception raised during expert review workflow"""
    pass

class ConfigurationError(TruthLayerError):
    """Exception raised for environment or setting issues"""
    pass

class APIError(TruthLayerError):
    """Exception raised in the API layer"""
    def __init__(self, message: str, status_code: int = 500, details: dict = None):
        super().__init__(message, details)
        self.status_code = status_code
