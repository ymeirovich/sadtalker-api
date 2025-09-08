"""
Request models for SadTalker Video Generation API.
These models define the structure of incoming API requests.
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional
from fastapi import UploadFile


class VideoGenerationOptions(BaseModel):
    """Optional configuration for video generation process."""
    
    output_fps: int = Field(
        default=25,
        ge=10,
        le=30,
        description="Output video frame rate (10-30 fps)"
    )
    still_mode: bool = Field(
        default=True,
        description="Use still mode for better quality"
    )
    preprocess: str = Field(
        default="full",
        description="Preprocessing level"
    )
    enhancer: Optional[str] = Field(
        default=None,
        description="Face enhancement method"
    )
    
    @field_validator('preprocess')
    @classmethod
    def validate_preprocess(cls, v):
        allowed_values = {"crop", "resize", "full"}
        if v not in allowed_values:
            raise ValueError(f"preprocess must be one of {allowed_values}")
        return v
    
    @field_validator('enhancer')
    @classmethod
    def validate_enhancer(cls, v):
        if v is not None:
            allowed_values = {"gfpgan", "RestoreFormer"}
            if v not in allowed_values:
                raise ValueError(f"enhancer must be one of {allowed_values}")
        return v


class VideoGenerationRequest(BaseModel):
    """Primary input model for video generation API endpoint."""
    
    # Note: UploadFile fields are handled separately in FastAPI endpoints
    # This model represents the structured data after file validation
    
    options: Optional[VideoGenerationOptions] = Field(
        default_factory=VideoGenerationOptions,
        description="Processing configuration settings"
    )
    
    class Config:
        """Pydantic configuration."""
        schema_extra = {
            "example": {
                "options": {
                    "output_fps": 25,
                    "still_mode": True,
                    "preprocess": "full",
                    "enhancer": None
                }
            }
        }


class FileValidationRequest(BaseModel):
    """Request model for file validation operations."""
    
    audio_filename: str = Field(..., description="Original audio filename")
    image_filename: str = Field(..., description="Original image filename") 
    audio_size_bytes: int = Field(..., ge=0, description="Audio file size in bytes")
    image_size_bytes: int = Field(..., ge=0, description="Image file size in bytes")
    audio_content_type: str = Field(..., description="Audio MIME content type")
    image_content_type: str = Field(..., description="Image MIME content type")
    
    @field_validator('audio_content_type')
    @classmethod
    def validate_audio_content_type(cls, v):
        allowed_types = {"audio/mpeg", "audio/wav", "audio/mp4"}
        if v not in allowed_types:
            raise ValueError(f"Unsupported audio content type: {v}")
        return v
    
    @field_validator('image_content_type')
    @classmethod
    def validate_image_content_type(cls, v):
        allowed_types = {"image/jpeg", "image/jpg", "image/png"}
        if v not in allowed_types:
            raise ValueError(f"Unsupported image content type: {v}")
        return v
    
    @field_validator('audio_size_bytes')
    @classmethod
    def validate_audio_size(cls, v):
        max_size = 10 * 1024 * 1024  # 10MB
        if v > max_size:
            raise ValueError(f"Audio file too large: {v} bytes (max {max_size} bytes)")
        return v
    
    @field_validator('image_size_bytes')
    @classmethod
    def validate_image_size(cls, v):
        max_size = 5 * 1024 * 1024  # 5MB
        if v > max_size:
            raise ValueError(f"Image file too large: {v} bytes (max {max_size} bytes)")
        return v