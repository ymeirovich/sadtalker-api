"""
Metadata models for SadTalker Video Generation API.
These models define the structure of file and processing metadata.
"""
from pydantic import BaseModel, Field, field_validator, ConfigDict
from typing import Optional, List
from datetime import datetime


class VideoMetadata(BaseModel):
    """Properties of video files (input or output)."""
    
    duration_seconds: float = Field(..., ge=0, description="Video duration in seconds")
    resolution: str = Field(..., description="Video resolution (e.g., '512x512')")
    fps: int = Field(..., ge=1, le=60, description="Frames per second")
    format: str = Field(..., description="Video format (e.g., 'mp4')")
    codec: str = Field(..., description="Video codec (e.g., 'h264')")
    file_size_mb: float = Field(..., ge=0, description="File size in megabytes")
    bitrate_kbps: Optional[int] = Field(None, ge=0, description="Video bitrate in kbps")
    
    @field_validator('resolution')
    @classmethod
    def validate_resolution(cls, v):
        """Validate resolution format (WIDTHxHEIGHT)."""
        if 'x' not in v:
            raise ValueError("Resolution must be in format 'WIDTHxHEIGHT'")
        try:
            width, height = v.split('x')
            width_int, height_int = int(width), int(height)
            if width_int < 64 or height_int < 64:
                raise ValueError("Resolution too small (minimum 64x64)")
            if width_int > 2048 or height_int > 2048:
                raise ValueError("Resolution too large (maximum 2048x2048)")
        except ValueError as e:
            if "invalid literal" in str(e):
                raise ValueError("Invalid resolution format")
            raise
        return v
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "duration_seconds": 15.2,
                "resolution": "512x512",
                "fps": 25,
                "format": "mp4",
                "codec": "h264", 
                "file_size_mb": 2.8,
                "bitrate_kbps": 1500
            }
        }
    )


class AudioMetadata(BaseModel):
    """Properties of audio files."""
    
    duration_seconds: float = Field(..., ge=0, description="Audio duration in seconds")
    sample_rate_hz: int = Field(..., ge=8000, le=48000, description="Audio sample rate in Hz")
    channels: int = Field(..., ge=1, le=2, description="Number of audio channels (1=mono, 2=stereo)")
    format: str = Field(..., description="Audio format (e.g., 'mp3', 'wav')")
    bitrate_kbps: Optional[int] = Field(None, ge=0, description="Audio bitrate in kbps")
    file_size_mb: float = Field(..., ge=0, description="File size in megabytes")
    
    @field_validator('duration_seconds')
    @classmethod
    def validate_duration(cls, v):
        """Validate audio duration limits."""
        if v > 30.0:  # 30 second limit per research.md
            raise ValueError(f"Audio duration {v}s exceeds 30 second limit")
        return v
    
    @field_validator('format')
    @classmethod
    def validate_format(cls, v):
        """Validate supported audio formats."""
        allowed_formats = {"mp3", "wav", "m4a"}
        if v.lower() not in allowed_formats:
            raise ValueError(f"Unsupported audio format: {v}")
        return v.lower()
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "duration_seconds": 15.3,
                "sample_rate_hz": 22050,
                "channels": 1,
                "format": "mp3",
                "bitrate_kbps": 128,
                "file_size_mb": 0.8
            }
        }
    )


class ImageMetadata(BaseModel):
    """Properties of image files."""
    
    width: int = Field(..., ge=1, description="Image width in pixels")
    height: int = Field(..., ge=1, description="Image height in pixels") 
    format: str = Field(..., description="Image format (e.g., 'jpeg', 'png')")
    color_mode: str = Field(..., description="Color mode (e.g., 'RGB', 'RGBA')")
    file_size_mb: float = Field(..., ge=0, description="File size in megabytes")
    faces_detected: int = Field(..., ge=0, description="Number of faces detected in image")
    primary_face_bbox: Optional[List[int]] = Field(
        None,
        description="Bounding box of primary face [x, y, width, height]"
    )
    
    @field_validator('width', 'height')
    @classmethod
    def validate_dimensions(cls, v):
        """Validate image dimensions per research.md requirements."""
        if v < 256:
            raise ValueError(f"Image dimension {v} below minimum 256 pixels")
        if v > 1024:
            raise ValueError(f"Image dimension {v} above maximum 1024 pixels")
        return v
    
    @field_validator('format')
    @classmethod
    def validate_format(cls, v):
        """Validate supported image formats."""
        allowed_formats = {"jpeg", "jpg", "png"}
        if v.lower() not in allowed_formats:
            raise ValueError(f"Unsupported image format: {v}")
        return v.lower()
    
    @field_validator('faces_detected')
    @classmethod
    def validate_faces(cls, v):
        """Validate face detection requirements."""
        if v == 0:
            raise ValueError("No faces detected in image")
        if v > 1:
            # For now, warn but don't fail - implementation will handle multiple faces
            pass
        return v
    
    @field_validator('primary_face_bbox')
    @classmethod
    def validate_face_bbox(cls, v, info):
        """Validate face bounding box format."""
        if v is not None:
            if len(v) != 4:
                raise ValueError("Face bounding box must have 4 values [x, y, width, height]")
            x, y, w, h = v
            if any(val < 0 for val in v):
                raise ValueError("Face bounding box values must be non-negative")
            
            # Validate bbox is within image bounds if we have image dimensions
            if info.data and 'width' in info.data and 'height' in info.data:
                img_w, img_h = info.data['width'], info.data['height']
                if x + w > img_w or y + h > img_h:
                    raise ValueError("Face bounding box extends beyond image boundaries")
        return v
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "width": 512,
                "height": 512,
                "format": "jpeg",
                "color_mode": "RGB",
                "file_size_mb": 0.3,
                "faces_detected": 1,
                "primary_face_bbox": [128, 64, 256, 256]
            }
        }
    )


class ProcessingMetadata(BaseModel):
    """Metadata about the video generation process."""
    
    sadtalker_version: str = Field(..., description="SadTalker model version used")
    processing_time_seconds: float = Field(..., ge=0, description="Total processing time")
    gpu_used: bool = Field(..., description="Whether GPU acceleration was used")
    gpu_memory_peak_mb: Optional[int] = Field(None, ge=0, description="Peak GPU memory usage")
    preprocessing_time_seconds: float = Field(..., ge=0, description="Time spent preprocessing")
    generation_time_seconds: float = Field(..., ge=0, description="Time spent in SadTalker generation")
    postprocessing_time_seconds: float = Field(..., ge=0, description="Time spent postprocessing")
    enhancement_used: Optional[str] = Field(None, description="Face enhancement method applied")
    
    @field_validator('processing_time_seconds')
    @classmethod
    def validate_total_time(cls, v):
        """Validate total processing time is reasonable."""
        if v > 600:  # 10 minutes seems excessive
            raise ValueError(f"Processing time {v}s seems excessive (>10 minutes)")
        return v
    
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "sadtalker_version": "v0.0.2",
                "processing_time_seconds": 45.3,
                "gpu_used": True,
                "gpu_memory_peak_mb": 3200,
                "preprocessing_time_seconds": 2.1,
                "generation_time_seconds": 41.8,
                "postprocessing_time_seconds": 1.4,
                "enhancement_used": "gfpgan"
            }
        }
    )