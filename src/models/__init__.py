"""
Pydantic models for SadTalker Video Generation API.
This module provides all data models used throughout the application.
"""

# Import enums first (no dependencies)
from .enums import (
    ProcessingStatus,
    ErrorCategory,
    FileFormat,
    JobPriority,
    ValidationErrorCode,
    SystemErrorCode,
    JobErrorCode
)

# Import metadata models (depend on enums only)
from .metadata import (
    VideoMetadata,
    AudioMetadata,
    ImageMetadata,
    ProcessingMetadata
)

# Import validation models (depend on enums)
from .validation import (
    ValidationResult,
    ValidationError,
    ErrorInfo,
    ErrorResponse
)

# Import request models (depend on enums and validation)
from .requests import (
    VideoGenerationOptions,
    VideoGenerationRequest,
    FileValidationRequest
)

# Import response models (depend on all above)
from .responses import (
    VideoGenerationResponse,
    JobStatusResponse,
    HealthResponse,
    DownloadResponse,
    CleanupResponse
)

# Import job models (depend on all above)
from .jobs import (
    JobInputFiles,
    ProcessingInfo,
    GeneratedVideo,
    ProcessingJob
)

__all__ = [
    # Enums
    "ProcessingStatus",
    "ErrorCategory", 
    "FileFormat",
    "JobPriority",
    "ValidationErrorCode",
    "SystemErrorCode",
    "JobErrorCode",
    
    # Metadata
    "VideoMetadata",
    "AudioMetadata",
    "ImageMetadata",
    "ProcessingMetadata",
    
    # Validation
    "ValidationResult",
    "ValidationError",
    "ErrorInfo",
    "ErrorResponse",
    
    # Requests
    "VideoGenerationOptions",
    "VideoGenerationRequest",
    "FileValidationRequest",
    
    # Responses
    "VideoGenerationResponse",
    "JobStatusResponse", 
    "HealthResponse",
    "DownloadResponse",
    "CleanupResponse",
    
    # Jobs
    "JobInputFiles",
    "ProcessingInfo",
    "GeneratedVideo",
    "ProcessingJob"
]