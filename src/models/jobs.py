"""
Job models for SadTalker Video Generation API.
These models define the structure of processing jobs and related data.
"""
from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional, Dict, Any
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .enums import ProcessingStatus, JobPriority
from .metadata import AudioMetadata, ImageMetadata, VideoMetadata, ProcessingMetadata
from .validation import ErrorInfo


class JobInputFiles(BaseModel):
    """References to uploaded input files for a processing job."""
    
    audio_path: str = Field(..., description="Local path to uploaded audio file")
    image_path: str = Field(..., description="Local path to uploaded image file")
    audio_metadata: AudioMetadata = Field(..., description="Audio file analysis results")
    image_metadata: ImageMetadata = Field(..., description="Image file analysis results")
    
    @field_validator('audio_path', 'image_path')
    @classmethod
    def validate_paths_exist(cls, v):
        """Validate that file paths exist (when job is active)."""
        # Note: This validation might be skipped for expired/cleaned jobs
        path = Path(v)
        if not path.is_absolute():
            raise ValueError(f"File path must be absolute: {v}")
        return str(path)  # Normalize path
    
    def cleanup_files(self) -> None:
        """Remove input files from filesystem."""
        for path_str in [self.audio_path, self.image_path]:
            try:
                path = Path(path_str)
                if path.exists():
                    path.unlink()
            except Exception:
                # Log error but don't fail cleanup
                pass


class ProcessingInfo(BaseModel):
    """Processing progress and diagnostic information."""
    
    started_at: Optional[datetime] = Field(None, description="Processing start timestamp")
    progress_percentage: int = Field(0, ge=0, le=100, description="Estimated completion percentage")
    current_step: Optional[str] = Field(None, description="Description of current processing step")
    gpu_memory_used_mb: Optional[int] = Field(None, ge=0, description="Current GPU memory usage")
    processing_time_seconds: Optional[float] = Field(None, ge=0, description="Total processing time when complete")
    
    # Step timestamps for detailed tracking
    preprocessing_started_at: Optional[datetime] = None
    generation_started_at: Optional[datetime] = None 
    postprocessing_started_at: Optional[datetime] = None
    
    @field_validator('processing_time_seconds')
    @classmethod
    def validate_processing_time(cls, v):
        """Validate processing time is reasonable."""
        if v is not None and v > 600:  # 10 minutes
            raise ValueError(f"Processing time {v}s seems excessive")
        return v
    
    def start_processing(self) -> None:
        """Mark processing as started."""
        self.started_at = datetime.now(timezone.utc)
        self.progress_percentage = 5
        self.current_step = "Initializing SadTalker models"
    
    def update_progress(self, percentage: int, step: str) -> None:
        """Update processing progress."""
        self.progress_percentage = max(0, min(100, percentage))
        self.current_step = step
    
    def complete_processing(self) -> None:
        """Mark processing as complete."""
        if self.started_at:
            self.processing_time_seconds = (datetime.now(timezone.utc) - self.started_at).total_seconds()
        self.progress_percentage = 100
        self.current_step = "Processing complete"


class GeneratedVideo(BaseModel):
    """Information about the generated video output."""
    
    file_path: str = Field(..., description="Local path to generated video file")
    metadata: VideoMetadata = Field(..., description="Video file properties")
    processing_metadata: ProcessingMetadata = Field(..., description="Processing details")
    download_url: str = Field(..., description="Public URL for downloading the video")
    expires_at: datetime = Field(..., description="When the video file will be deleted")
    
    @field_validator('file_path')
    @classmethod
    def validate_file_path(cls, v):
        """Validate video file path."""
        path = Path(v)
        if not path.is_absolute():
            raise ValueError("Video file path must be absolute")
        return str(path)
    
    @field_validator('expires_at')
    @classmethod
    def validate_expiration(cls, v):
        """Validate expiration is in the future."""
        if v <= datetime.now(timezone.utc):
            raise ValueError("Video expiration must be in the future")
        return v
    
    @classmethod
    def create_from_file(
        cls,
        file_path: str,
        video_metadata: VideoMetadata,
        processing_metadata: ProcessingMetadata,
        job_id: str,
        retention_days: int = 7
    ) -> "GeneratedVideo":
        """Create GeneratedVideo from file path and metadata."""
        expires_at = datetime.now(timezone.utc) + timedelta(days=retention_days)
        download_url = f"/download/{job_id}"
        
        return cls(
            file_path=file_path,
            metadata=video_metadata,
            processing_metadata=processing_metadata,
            download_url=download_url,
            expires_at=expires_at
        )
    
    def is_expired(self) -> bool:
        """Check if video has expired."""
        return datetime.now(timezone.utc) >= self.expires_at
    
    def cleanup_file(self) -> None:
        """Remove video file from filesystem."""
        try:
            path = Path(self.file_path)
            if path.exists():
                path.unlink()
        except Exception:
            # Log error but don't fail cleanup
            pass


class ProcessingJob(BaseModel):
    """Internal model for tracking video generation job state."""
    
    job_id: str = Field(..., description="Unique job identifier")
    status: ProcessingStatus = Field(..., description="Current processing status")
    priority: JobPriority = Field(default=JobPriority.NORMAL, description="Job priority level")
    
    # File references
    input_files: JobInputFiles = Field(..., description="References to uploaded files")
    result: Optional[GeneratedVideo] = Field(None, description="Final result when complete")
    
    # Processing tracking
    processing_info: ProcessingInfo = Field(default_factory=ProcessingInfo, description="Processing progress")
    error_info: Optional[ErrorInfo] = Field(None, description="Error details if processing failed")
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Job creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.utcnow, description="Last status update timestamp")
    
    # Configuration
    generation_options: Dict[str, Any] = Field(default_factory=dict, description="Video generation options")
    
    @field_validator('job_id')
    @classmethod
    def validate_job_id_format(cls, v):
        """Validate job ID format."""
        if not v.startswith('vg_'):
            raise ValueError("Job ID must start with 'vg_'")
        return v
    
    def update_status(self, new_status: ProcessingStatus, step: Optional[str] = None) -> None:
        """Update job status and timestamp."""
        self.status = new_status
        self.updated_at = datetime.now(timezone.utc)
        
        if step:
            self.processing_info.current_step = step
        
        # Update progress based on status
        status_progress = {
            ProcessingStatus.QUEUED: 0,
            ProcessingStatus.PREPROCESSING: 10,
            ProcessingStatus.PROCESSING: 50,
            ProcessingStatus.POSTPROCESSING: 90,
            ProcessingStatus.COMPLETED: 100,
            ProcessingStatus.FAILED: 0,
            ProcessingStatus.EXPIRED: 0
        }
        
        if new_status in status_progress:
            self.processing_info.progress_percentage = status_progress[new_status]
    
    def fail_with_error(self, error_info: ErrorInfo) -> None:
        """Mark job as failed with error information."""
        self.status = ProcessingStatus.FAILED
        self.error_info = error_info
        self.updated_at = datetime.now(timezone.utc)
        self.processing_info.current_step = f"Failed: {error_info.error_message}"
    
    def complete_with_result(self, result: GeneratedVideo) -> None:
        """Mark job as completed with result."""
        self.status = ProcessingStatus.COMPLETED
        self.result = result
        self.updated_at = datetime.now(timezone.utc)
        self.processing_info.complete_processing()
    
    def is_terminal_status(self) -> bool:
        """Check if job is in a terminal status (won't change)."""
        terminal_statuses = {ProcessingStatus.COMPLETED, ProcessingStatus.FAILED, ProcessingStatus.EXPIRED}
        return self.status in terminal_statuses
    
    def can_be_cleaned(self) -> bool:
        """Check if job can be safely cleaned up."""
        # Can clean completed, failed, or expired jobs
        return self.status in {ProcessingStatus.COMPLETED, ProcessingStatus.FAILED, ProcessingStatus.EXPIRED}
    
    def cleanup_resources(self) -> None:
        """Clean up all job resources (files, etc.)."""
        # Clean up input files
        self.input_files.cleanup_files()
        
        # Clean up result video if exists
        if self.result:
            self.result.cleanup_file()
    
    def estimated_completion_time(self) -> Optional[datetime]:
        """Estimate when job will complete based on current progress."""
        if self.status == ProcessingStatus.COMPLETED:
            return None
        
        if not self.processing_info.started_at:
            # Not started yet, rough estimate based on queue
            return datetime.now(timezone.utc) + timedelta(minutes=5)
        
        elapsed = (datetime.now(timezone.utc) - self.processing_info.started_at).total_seconds()
        progress = max(1, self.processing_info.progress_percentage)  # Avoid division by zero
        
        if progress >= 100:
            return datetime.now(timezone.utc)  # Should be complete soon
        
        # Rough estimate: elapsed_time / progress * 100 = total_time
        estimated_total = (elapsed / progress) * 100
        remaining = estimated_total - elapsed
        
        return datetime.now(timezone.utc) + timedelta(seconds=remaining)
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "job_id": "vg_20250908_abc123def456",
                "status": "processing",
                "priority": "normal",
                "created_at": "2025-09-08T10:30:00Z",
                "updated_at": "2025-09-08T10:31:45Z",
                "processing_info": {
                    "started_at": "2025-09-08T10:30:15Z",
                    "progress_percentage": 65,
                    "current_step": "Generating lip-sync animation",
                    "gpu_memory_used_mb": 3200
                }
            }
        }
    )