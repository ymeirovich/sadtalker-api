# Data Models: SadTalker Video Generation Service

**Date**: 2025-09-08  
**Feature**: SadTalker Video Generation Service  
**Phase**: 1 - Data Models & Entity Design

## Core Data Models

### VideoGenerationRequest
Primary input model for video generation API endpoint.

**Attributes**:
- `audio_file`: UploadFile - Audio input (MP3, WAV, M4A, max 10MB, max 30s duration)
- `image_file`: UploadFile - Face image input (JPG, PNG, 256x256 to 1024x1024, max 5MB)
- `options`: Optional[VideoGenerationOptions] - Processing configuration settings

**Validation Rules**:
- Audio file extension must be in ['.mp3', '.wav', '.m4a']
- Audio duration must be ≤ 30 seconds
- Image file extension must be in ['.jpg', '.jpeg', '.png']  
- Image resolution must be between 256x256 and 1024x1024 pixels
- Face must be detectable in image (using OpenCV face detection)

**Example**:
```json
{
  "audio_file": "<binary_data>",
  "image_file": "<binary_data>",
  "options": {
    "output_fps": 25,
    "still_mode": true,
    "preprocess": "full"
  }
}
```

### VideoGenerationOptions
Optional configuration for video generation process.

**Attributes**:
- `output_fps`: int = 25 - Output video frame rate (10-30 fps)
- `still_mode`: bool = True - Use still mode for better quality
- `preprocess`: str = "full" - Preprocessing level ("crop", "resize", "full")
- `enhancer`: Optional[str] = None - Face enhancement method ("gfpgan", "RestoreFormer")

**Validation Rules**:
- `output_fps` must be between 10 and 30
- `preprocess` must be in ["crop", "resize", "full"]
- `enhancer` must be in [None, "gfpgan", "RestoreFormer"]

### VideoGenerationResponse
Response model for successful video generation requests.

**Attributes**:
- `job_id`: str - Unique identifier for the processing job
- `status`: ProcessingStatus - Current status of the generation
- `video_url`: Optional[str] - Download URL when processing is complete
- `metadata`: VideoMetadata - Information about generated video
- `estimated_completion_time`: Optional[datetime] - Estimated completion timestamp
- `created_at`: datetime - Job creation timestamp

**Example**:
```json
{
  "job_id": "vg_20250908_abc123def456",
  "status": "completed",
  "video_url": "/download/vg_20250908_abc123def456",
  "metadata": {
    "duration_seconds": 15.2,
    "resolution": "512x512",
    "file_size_mb": 2.8,
    "format": "mp4"
  },
  "estimated_completion_time": null,
  "created_at": "2025-09-08T10:30:00Z"
}
```

### ProcessingJob
Internal model for tracking video generation job state.

**Attributes**:
- `job_id`: str - Unique job identifier
- `status`: ProcessingStatus - Current processing status
- `input_files`: JobInputFiles - References to uploaded files
- `processing_info`: ProcessingInfo - Processing progress and diagnostics
- `result`: Optional[GeneratedVideo] - Final result when complete
- `error_info`: Optional[ErrorInfo] - Error details if processing failed
- `created_at`: datetime - Job creation timestamp
- `updated_at`: datetime - Last status update timestamp

### ProcessingStatus
Enumeration of possible job processing states.

**Values**:
- `queued` - Job is waiting for processing resources
- `preprocessing` - Validating and preparing input files
- `processing` - SadTalker model is generating video
- `postprocessing` - Finalizing output video file
- `completed` - Video generation successful, ready for download
- `failed` - Processing failed, check error_info for details
- `expired` - Job results have been cleaned up

### JobInputFiles
References to uploaded input files for a processing job.

**Attributes**:
- `audio_path`: str - Local path to uploaded audio file
- `image_path`: str - Local path to uploaded image file
- `audio_metadata`: AudioMetadata - Audio file analysis results
- `image_metadata`: ImageMetadata - Image file analysis results

### ProcessingInfo
Processing progress and diagnostic information.

**Attributes**:
- `started_at`: Optional[datetime] - Processing start timestamp
- `progress_percentage`: int = 0 - Estimated completion percentage (0-100)
- `current_step`: Optional[str] - Description of current processing step
- `gpu_memory_used_mb`: Optional[int] - Current GPU memory usage
- `processing_time_seconds`: Optional[float] - Total processing time when complete

### GeneratedVideo
Information about the generated video output.

**Attributes**:
- `file_path`: str - Local path to generated video file
- `metadata`: VideoMetadata - Video file properties
- `download_url`: str - Public URL for downloading the video
- `expires_at`: datetime - When the video file will be deleted

### VideoMetadata
Properties of video files (input or output).

**Attributes**:
- `duration_seconds`: float - Video duration in seconds
- `resolution`: str - Video resolution (e.g., "512x512")
- `fps`: int - Frames per second
- `format`: str - Video format (e.g., "mp4")
- `codec`: str - Video codec (e.g., "h264")
- `file_size_mb`: float - File size in megabytes
- `bitrate_kbps`: Optional[int] - Video bitrate in kbps

### AudioMetadata
Properties of audio files.

**Attributes**:
- `duration_seconds`: float - Audio duration in seconds
- `sample_rate_hz`: int - Audio sample rate in Hz
- `channels`: int - Number of audio channels (1=mono, 2=stereo)
- `format`: str - Audio format (e.g., "mp3", "wav")
- `bitrate_kbps`: Optional[int] - Audio bitrate in kbps
- `file_size_mb`: float - File size in megabytes

### ImageMetadata
Properties of image files.

**Attributes**:
- `width`: int - Image width in pixels
- `height`: int - Image height in pixels
- `format`: str - Image format (e.g., "jpeg", "png")
- `color_mode`: str - Color mode (e.g., "RGB", "RGBA")
- `file_size_mb`: float - File size in megabytes
- `faces_detected`: int - Number of faces detected in image
- `primary_face_bbox`: Optional[List[int]] - Bounding box of primary face [x, y, width, height]

### ValidationResult
Result of input file validation.

**Attributes**:
- `is_valid`: bool - Overall validation result
- `errors`: List[str] - Critical validation errors that prevent processing
- `warnings`: List[str] - Non-critical issues that may affect quality
- `audio_validation`: Optional[dict] - Detailed audio file validation results
- `image_validation`: Optional[dict] - Detailed image file validation results

### ErrorInfo
Detailed error information for failed processing jobs.

**Attributes**:
- `error_code`: str - Machine-readable error code
- `error_message`: str - Human-readable error description
- `error_category`: str - Error category ("validation", "processing", "system")
- `details`: Optional[dict] - Additional error context and debugging information
- `occurred_at`: datetime - When the error occurred
- `recoverable`: bool - Whether the user can retry with different inputs

**Common Error Codes**:
- `INVALID_AUDIO_FORMAT` - Unsupported audio file format
- `INVALID_AUDIO_DURATION` - Audio duration exceeds limits
- `INVALID_IMAGE_FORMAT` - Unsupported image file format  
- `NO_FACE_DETECTED` - No face found in input image
- `MULTIPLE_FACES_DETECTED` - Multiple faces found, unclear which to use
- `GPU_MEMORY_ERROR` - Insufficient GPU memory for processing
- `PROCESSING_TIMEOUT` - Processing exceeded timeout limits
- `FILE_CORRUPTION` - Input file appears corrupted or unreadable

## Data Flow

```
User Input → VideoGenerationRequest → ValidationResult → ProcessingJob
    ↓
ProcessingJob.status: queued → preprocessing → processing → postprocessing → completed
    ↓
VideoGenerationResponse ← GeneratedVideo ← ProcessingJob
```

## Storage Strategy

### File Organization
```
/tmp/sadtalker/
├── jobs/{job_id}/
│   ├── inputs/
│   │   ├── audio.{ext}
│   │   └── image.{ext}
│   ├── processing/
│   │   └── sadtalker_temp/
│   └── outputs/
│       └── generated_video.mp4
└── state/
    └── jobs.json  # ProcessingJob persistence
```

### Data Retention
- Input files: Deleted after processing completion or 24 hours
- Generated videos: Available for download for 7 days
- Job metadata: Retained for 30 days for analytics
- Error logs: Retained for 90 days for debugging

## Database Schema (Future Enhancement)

For production deployment, consider migrating to PostgreSQL:

```sql
CREATE TABLE processing_jobs (
    job_id VARCHAR(50) PRIMARY KEY,
    status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    input_audio_path VARCHAR(500),
    input_image_path VARCHAR(500),
    output_video_path VARCHAR(500),
    error_info JSONB,
    processing_info JSONB
);

CREATE INDEX idx_jobs_status ON processing_jobs(status);
CREATE INDEX idx_jobs_created ON processing_jobs(created_at);
```

---

**Status**: Complete ✓  
**Next**: API Contracts Generation (contracts/)