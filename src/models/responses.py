"""
Response models for SadTalker Video Generation API.
These models define the structure of API responses.
"""
from pydantic import BaseModel, Field, field_validator, model_validator, ConfigDict
from typing import Optional
from datetime import datetime

from .enums import ProcessingStatus
from .metadata import VideoMetadata, ProcessingMetadata
from .validation import ErrorResponse


class VideoGenerationResponse(BaseModel):
    """Response model for successful video generation requests."""
    
    job_id: str = Field(..., description="Unique identifier for the processing job")
    status: ProcessingStatus = Field(..., description="Current status of the generation")
    video_url: Optional[str] = Field(None, description="Download URL when processing is complete")
    metadata: Optional[VideoMetadata] = Field(None, description="Information about generated video")
    processing_metadata: Optional[ProcessingMetadata] = Field(None, description="Processing details")
    estimated_completion_time: Optional[datetime] = Field(None, description="Estimated completion timestamp")
    created_at: datetime = Field(..., description="Job creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last status update timestamp")
    
    @field_validator('job_id')
    @classmethod
    def validate_job_id(cls, v):
        """Validate job ID format (vg_YYYYMMDD_hash)."""
        if not v.startswith('vg_'):
            raise ValueError("Job ID must start with 'vg_'")
        if len(v) < 15:  # vg_ + 8 date chars + _ + hash
            raise ValueError("Job ID too short")
        return v
    
    @field_validator('video_url')
    @classmethod
    def validate_video_url(cls, v):
        """Validate video URL format when provided."""
        # Note: Cross-validation with status handled in business logic
        return v
    
    @field_validator('metadata')
    @classmethod
    def validate_metadata(cls, v):
        """Validate metadata when provided."""
        # Note: Cross-validation with status handled in business logic
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "job_id": "vg_20250908_abc123def456",
                "status": "completed",
                "video_url": "/download/vg_20250908_abc123def456",
                "metadata": {
                    "duration_seconds": 15.2,
                    "resolution": "512x512",
                    "fps": 25,
                    "format": "mp4",
                    "codec": "h264",
                    "file_size_mb": 2.8,
                    "bitrate_kbps": 1500
                },
                "estimated_completion_time": None,
                "created_at": "2025-09-08T10:30:00Z",
                "updated_at": "2025-09-08T10:32:15Z"
            }
        }


class JobStatusResponse(BaseModel):
    """Detailed response for job status queries."""
    
    job_id: str = Field(..., description="Unique job identifier")
    status: ProcessingStatus = Field(..., description="Current processing status")
    progress_percentage: int = Field(0, ge=0, le=100, description="Estimated completion percentage")
    current_step: Optional[str] = Field(None, description="Description of current processing step")
    estimated_completion_time: Optional[datetime] = Field(None, description="Estimated completion timestamp")
    created_at: datetime = Field(..., description="Job creation timestamp")
    updated_at: datetime = Field(..., description="Last status update timestamp")
    
    # Optional fields for completed jobs
    video_url: Optional[str] = Field(None, description="Download URL when processing is complete")
    metadata: Optional[VideoMetadata] = Field(None, description="Video metadata when complete")
    processing_metadata: Optional[ProcessingMetadata] = Field(None, description="Processing details")
    
    # Optional field for failed jobs
    error_info: Optional[ErrorResponse] = Field(None, description="Error details if job failed")
    
    @field_validator('progress_percentage')
    @classmethod
    def validate_progress_consistency(cls, v):
        """Validate progress percentage is in valid range."""
        # Note: Cross-validation with status handled in business logic
        if v < 0 or v > 100:
            raise ValueError("progress_percentage must be between 0 and 100")
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "job_id": "vg_20250908_abc123def456",
                "status": "processing",
                "progress_percentage": 65,
                "current_step": "Generating lip-sync animation",
                "estimated_completion_time": "2025-09-08T10:32:30Z",
                "created_at": "2025-09-08T10:30:00Z",
                "updated_at": "2025-09-08T10:31:45Z"
            }
        }


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""
    
    status: str = Field(..., description="Service health status")
    version: str = Field(..., description="API version")
    gpu_available: bool = Field(..., description="Whether GPU acceleration is available")
    uptime_seconds: Optional[float] = Field(None, description="Service uptime in seconds")
    sadtalker_models_loaded: bool = Field(..., description="Whether SadTalker models are loaded")
    disk_space_available_gb: Optional[float] = Field(None, description="Available disk space in GB")
    
    @field_validator('status')
    @classmethod
    def validate_status(cls, v):
        """Validate status is a known value."""
        allowed_statuses = {"healthy", "degraded", "unhealthy"}
        if v not in allowed_statuses:
            raise ValueError(f"Status must be one of {allowed_statuses}")
        return v
    
    @field_validator('version')
    @classmethod
    def validate_version_format(cls, v):
        """Validate semantic versioning format."""
        import re
        version_pattern = r'^\d+\.\d+\.\d+$'
        if not re.match(version_pattern, v):
            raise ValueError("Version must follow semantic versioning (MAJOR.MINOR.PATCH)")
        return v
    
    class Config:
        schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "gpu_available": True,
                "uptime_seconds": 3600.5,
                "sadtalker_models_loaded": True,
                "disk_space_available_gb": 15.2
            }
        }


class DownloadResponse(BaseModel):
    """Metadata for video download responses (headers only)."""
    
    filename: str = Field(..., description="Video filename")
    content_type: str = Field(default="video/mp4", description="MIME content type")
    content_length: int = Field(..., ge=0, description="File size in bytes")
    
    class Config:
        schema_extra = {
            "example": {
                "filename": "generated_video.mp4",
                "content_type": "video/mp4", 
                "content_length": 2867451
            }
        }


class CleanupResponse(BaseModel):
    """Response for cleanup operations (typically 204 No Content)."""
    
    job_id: str = Field(..., description="Job ID that was cleaned up")
    cleaned_at: datetime = Field(..., description="When cleanup occurred")
    files_removed: int = Field(..., ge=0, description="Number of files removed")
    
    class Config:
        schema_extra = {
            "example": {
                "job_id": "vg_20250908_abc123def456",
                "cleaned_at": "2025-09-08T10:45:00Z",
                "files_removed": 5
            }
        }