"""
Validation and error models for SadTalker Video Generation API.
These models define the structure of validation results and error information.
"""
from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone

from .enums import ErrorCategory, ValidationErrorCode, SystemErrorCode, JobErrorCode


class ValidationResult(BaseModel):
    """Result of input file validation."""
    
    is_valid: bool = Field(..., description="Overall validation result")
    errors: List[str] = Field(
        default_factory=list,
        description="Critical validation errors that prevent processing"
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Non-critical issues that may affect quality"
    )
    audio_validation: Optional[Dict[str, Any]] = Field(
        None,
        description="Detailed audio file validation results"
    )
    image_validation: Optional[Dict[str, Any]] = Field(
        None,
        description="Detailed image file validation results"
    )
    
    @field_validator('is_valid')
    @classmethod
    def validate_consistency(cls, v, info):
        """Ensure is_valid is consistent with errors list."""
        if info.data and 'errors' in info.data:
            errors = info.data['errors']
            if v and len(errors) > 0:
                raise ValueError("is_valid cannot be True when errors exist")
            if not v and len(errors) == 0:
                # Allow False with no errors (e.g., warnings only)
                pass
        return v
    
    def add_error(self, message: str) -> None:
        """Add a validation error and mark result as invalid."""
        self.errors.append(message)
        self.is_valid = False
    
    def add_warning(self, message: str) -> None:
        """Add a validation warning."""
        self.warnings.append(message)
    
    class Config:
        schema_extra = {
            "example": {
                "is_valid": False,
                "errors": [
                    "Audio duration 45.2s exceeds 30 second limit",
                    "No face detected in input image"
                ],
                "warnings": [
                    "Audio quality is low (8kHz sample rate)"
                ],
                "audio_validation": {
                    "duration_seconds": 45.2,
                    "sample_rate_hz": 8000,
                    "format_supported": True
                },
                "image_validation": {
                    "dimensions": "1024x768",
                    "faces_detected": 0,
                    "format_supported": True
                }
            }
        }


class ErrorInfo(BaseModel):
    """Detailed error information for failed processing jobs."""
    
    error_code: str = Field(..., description="Machine-readable error code")
    error_message: str = Field(..., description="Human-readable error description")
    error_category: ErrorCategory = Field(..., description="Error category")
    details: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional error context and debugging information"
    )
    occurred_at: datetime = Field(..., description="When the error occurred")
    recoverable: bool = Field(..., description="Whether the user can retry with different inputs")
    
    @field_validator('error_code')
    @classmethod
    def validate_error_code(cls, v):
        """Validate error code format."""
        if not v.isupper():
            raise ValueError("Error code should be uppercase")
        if len(v.split('_')) < 2:
            raise ValueError("Error code should contain underscores for readability")
        return v
    
    @field_validator('error_message')
    @classmethod
    def validate_error_message(cls, v):
        """Validate error message format."""
        if len(v) < 10:
            raise ValueError("Error message too short (minimum 10 characters)")
        if len(v) > 500:
            raise ValueError("Error message too long (maximum 500 characters)")
        return v
    
    @classmethod
    def validation_error(
        cls,
        code: ValidationErrorCode,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        recoverable: bool = True
    ) -> "ErrorInfo":
        """Create a validation error."""
        return cls(
            error_code=code.value,
            error_message=message,
            error_category=ErrorCategory.VALIDATION,
            details=details,
            occurred_at=datetime.now(timezone.utc),
            recoverable=recoverable
        )
    
    @classmethod
    def system_error(
        cls,
        code: SystemErrorCode,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        recoverable: bool = False
    ) -> "ErrorInfo":
        """Create a system error."""
        return cls(
            error_code=code.value,
            error_message=message,
            error_category=ErrorCategory.SYSTEM,
            details=details,
            occurred_at=datetime.now(timezone.utc),
            recoverable=recoverable
        )
    
    @classmethod
    def processing_error(
        cls,
        code: SystemErrorCode,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        recoverable: bool = True
    ) -> "ErrorInfo":
        """Create a processing error."""
        return cls(
            error_code=code.value,
            error_message=message,
            error_category=ErrorCategory.PROCESSING,
            details=details,
            occurred_at=datetime.now(timezone.utc),
            recoverable=recoverable
        )
    
    class Config:
        schema_extra = {
            "example": {
                "error_code": "INVALID_AUDIO_FORMAT",
                "error_message": "Audio file format not supported. Please use MP3, WAV, or M4A.",
                "error_category": "validation",
                "details": {
                    "provided_format": "ogg",
                    "supported_formats": ["mp3", "wav", "m4a"],
                    "filename": "audio.ogg"
                },
                "occurred_at": "2025-09-08T14:30:00Z",
                "recoverable": True
            }
        }


class ValidationError(BaseModel):
    """Individual validation error details."""
    
    field: str = Field(..., description="Field name that failed validation")
    error: str = Field(..., description="Validation error description")
    value: Any = Field(..., description="The invalid value that was provided")
    
    class Config:
        schema_extra = {
            "example": {
                "field": "audio_file",
                "error": "File duration exceeds 30 second limit",
                "value": "45.6 seconds"
            }
        }


class ErrorResponse(BaseModel):
    """Standard error response model for API endpoints."""
    
    error_code: str = Field(..., description="Machine-readable error code")
    error_message: str = Field(..., description="Human-readable error description")
    error_category: ErrorCategory = Field(..., description="Error category")
    details: Optional[Dict[str, Any]] = Field(
        None,
        description="Additional error context"
    )
    occurred_at: datetime = Field(..., description="When the error occurred")
    recoverable: bool = Field(..., description="Whether the user can retry with different inputs")
    
    @classmethod
    def from_error_info(cls, error_info: ErrorInfo) -> "ErrorResponse":
        """Create ErrorResponse from ErrorInfo."""
        return cls(
            error_code=error_info.error_code,
            error_message=error_info.error_message,
            error_category=error_info.error_category,
            details=error_info.details,
            occurred_at=error_info.occurred_at,
            recoverable=error_info.recoverable
        )
    
    @classmethod
    def invalid_audio_format(cls, filename: str, provided_format: str) -> "ErrorResponse":
        """Quick constructor for invalid audio format errors."""
        return cls(
            error_code=ValidationErrorCode.INVALID_AUDIO_FORMAT.value,
            error_message=f"Audio file format '{provided_format}' not supported. Please use MP3, WAV, or M4A.",
            error_category=ErrorCategory.VALIDATION,
            details={
                "filename": filename,
                "provided_format": provided_format,
                "supported_formats": ["mp3", "wav", "m4a"]
            },
            occurred_at=datetime.now(timezone.utc),
            recoverable=True
        )
    
    @classmethod
    def missing_required_file(cls, missing_field: str) -> "ErrorResponse":
        """Quick constructor for missing file errors."""
        return cls(
            error_code=ValidationErrorCode.MISSING_REQUIRED_FILE.value,
            error_message=f"Required file '{missing_field}' is missing from request.",
            error_category=ErrorCategory.VALIDATION,
            details={"missing_field": missing_field},
            occurred_at=datetime.now(timezone.utc),
            recoverable=True
        )
    
    @classmethod
    def file_too_large(cls, filename: str, size_mb: float, limit_mb: float) -> "ErrorResponse":
        """Quick constructor for file size errors."""
        return cls(
            error_code=ValidationErrorCode.FILE_TOO_LARGE.value,
            error_message=f"File '{filename}' ({size_mb:.1f}MB) exceeds size limit ({limit_mb}MB).",
            error_category=ErrorCategory.VALIDATION,
            details={
                "filename": filename,
                "size_mb": size_mb,
                "limit_mb": limit_mb
            },
            occurred_at=datetime.now(timezone.utc),
            recoverable=True
        )
    
    class Config:
        schema_extra = {
            "example": {
                "error_code": "INVALID_AUDIO_FORMAT",
                "error_message": "Audio file format not supported. Please use MP3, WAV, or M4A.",
                "error_category": "validation",
                "details": {
                    "provided_format": "ogg",
                    "supported_formats": ["mp3", "wav", "m4a"]
                },
                "occurred_at": "2025-09-08T14:30:00Z",
                "recoverable": True
            }
        }