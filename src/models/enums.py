"""
Enums for SadTalker Video Generation API.
These define the possible values for various status and category fields.
"""
from enum import Enum


class ProcessingStatus(str, Enum):
    """Enumeration of possible job processing states."""
    
    QUEUED = "queued"
    PREPROCESSING = "preprocessing"
    PROCESSING = "processing"
    POSTPROCESSING = "postprocessing"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"


class ErrorCategory(str, Enum):
    """Enumeration of error categories."""
    
    VALIDATION = "validation"
    PROCESSING = "processing"
    SYSTEM = "system"


class FileFormat(str, Enum):
    """Supported file formats."""
    
    # Audio formats
    MP3 = "mp3"
    WAV = "wav"
    M4A = "m4a"
    
    # Image formats
    JPG = "jpg"
    JPEG = "jpeg"
    PNG = "png"
    
    # Video formats
    MP4 = "mp4"


class JobPriority(str, Enum):
    """Job priority levels for processing queue."""
    
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


class ValidationErrorCode(str, Enum):
    """Standard validation error codes."""
    
    INVALID_AUDIO_FORMAT = "INVALID_AUDIO_FORMAT"
    INVALID_IMAGE_FORMAT = "INVALID_IMAGE_FORMAT"
    INVALID_AUDIO_DURATION = "INVALID_AUDIO_DURATION"
    INVALID_IMAGE_RESOLUTION = "INVALID_IMAGE_RESOLUTION"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    MISSING_REQUIRED_FILE = "MISSING_REQUIRED_FILE"
    NO_FACE_DETECTED = "NO_FACE_DETECTED"
    MULTIPLE_FACES_DETECTED = "MULTIPLE_FACES_DETECTED"
    INVALID_PARAMETER = "INVALID_PARAMETER"
    INVALID_JOB_ID = "INVALID_JOB_ID"


class SystemErrorCode(str, Enum):
    """System and processing error codes."""
    
    SYSTEM_ERROR = "SYSTEM_ERROR"
    GPU_MEMORY_ERROR = "GPU_MEMORY_ERROR"
    PROCESSING_TIMEOUT = "PROCESSING_TIMEOUT"
    FILE_CORRUPTION = "FILE_CORRUPTION"
    MODEL_LOADING_ERROR = "MODEL_LOADING_ERROR"
    SADTALKER_ERROR = "SADTALKER_ERROR"
    STORAGE_ERROR = "STORAGE_ERROR"


class JobErrorCode(str, Enum):
    """Job-related error codes."""
    
    JOB_NOT_FOUND = "JOB_NOT_FOUND"
    JOB_EXPIRED = "JOB_EXPIRED"
    JOB_IN_PROGRESS = "JOB_IN_PROGRESS"
    VIDEO_NOT_READY = "VIDEO_NOT_READY"
    VIDEO_EXPIRED = "VIDEO_EXPIRED"
    VIDEO_GENERATION_FAILED = "VIDEO_GENERATION_FAILED"
    RATE_LIMIT_EXCEEDED = "RATE_LIMIT_EXCEEDED"