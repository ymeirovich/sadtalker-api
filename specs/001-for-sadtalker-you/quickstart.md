# Quickstart Guide: SadTalker Video Generation Service

**Date**: 2025-09-08  
**Feature**: SadTalker Video Generation Service  
**Phase**: 1 - Quickstart & Initial Validation

## Overview

This quickstart guide provides a rapid validation test for the SadTalker video generation service. It focuses on the core happy-path scenario: uploading an audio file and face image to generate a lip-synchronized talking head video.

## Prerequisites

### System Requirements
- Python 3.8 (required for SadTalker compatibility)
- CUDA-compatible GPU with 4-8GB VRAM (recommended)
- 16GB+ system RAM
- 5GB+ free disk space (for models and temporary files)

### Required Dependencies
```bash
# Core dependencies (will be installed automatically)
fastapi>=0.104.1
torch==1.13.1  # SadTalker compatibility
torchvision==0.14.1
torchaudio==0.13.1
opencv-python==4.8.1
ffmpeg-python==0.2.0
pydantic>=2.0
uvicorn[standard]>=0.24.0
```

### Test Assets
Download sample test files:
- Sample audio: `wget https://example.com/sample_audio.mp3` (15-second speech sample)
- Sample image: `wget https://example.com/sample_face.jpg` (512x512 face image)

## Quick Setup

### 1. Environment Setup
```bash
# Create Python 3.8 virtual environment
python3.8 -m venv venv-sadtalker
source venv-sadtalker/bin/activate

# Verify Python version
python --version  # Should show Python 3.8.x

# Install dependencies
pip install -r requirements.txt
```

### 2. Install SadTalker Models
```bash
# Download pre-trained models (this may take several minutes)
python scripts/download_models.py

# Verify models are installed correctly
ls -la models/
# Expected files:
# ├── checkpoints/
# │   ├── mapping_00229-model.pth.tar
# │   ├── mapping_00109-model.pth.tar
# │   └── SadTalker_V0.0.2_256.safetensors
# └── gfpgan/
#     └── GFPGANv1.4.pth
```

### 3. Start the Service
```bash
# Start development server
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Verify service is running
curl http://localhost:8000/health
# Expected response: {"status": "healthy", "version": "1.0.0", "gpu_available": true}
```

## Core Functionality Test

### Test Case 1: Basic Video Generation

**Objective**: Generate a lip-synchronized video from audio and image inputs

**Steps**:
```bash
# 1. Upload files and start generation
curl -X POST "http://localhost:8000/generate" \
  -H "Content-Type: multipart/form-data" \
  -F "audio_file=@sample_audio.mp3" \
  -F "image_file=@sample_face.jpg" \
  -F "output_fps=25" \
  -F "still_mode=true" \
  -F "preprocess=full"

# Expected response (202 Accepted):
# {
#   "job_id": "vg_20250908_abc123def456",
#   "status": "queued",
#   "created_at": "2025-09-08T10:30:00Z",
#   "estimated_completion_time": "2025-09-08T10:32:30Z"
# }
```

### Test Case 2: Monitor Processing Status

**Objective**: Track processing progress until completion

**Steps**:
```bash
# 2. Check processing status (repeat until completed)
JOB_ID="vg_20250908_abc123def456"  # Use job_id from step 1
curl "http://localhost:8000/status/${JOB_ID}"

# Expected progression:
# {"status": "queued"} → {"status": "preprocessing"} → 
# {"status": "processing"} → {"status": "postprocessing"} → 
# {"status": "completed", "video_url": "/download/vg_20250908_abc123def456"}
```

### Test Case 3: Download Generated Video

**Objective**: Retrieve the generated video file

**Steps**:
```bash
# 3. Download completed video
curl -O "http://localhost:8000/download/${JOB_ID}"

# Expected: MP4 video file with lip-synchronized animation
# File size: typically 2-5MB for 15-second video
# Resolution: matches input image (e.g., 512x512)
# Duration: matches input audio (e.g., 15 seconds)
```

### Test Case 4: Video Quality Validation

**Objective**: Verify generated video meets quality standards

**Manual Verification**:
1. **Visual Quality**: Face should be clearly visible and natural-looking
2. **Lip Sync Accuracy**: Mouth movements should match speech timing
3. **Motion Smoothness**: No visible artifacts or jerky movements
4. **Audio Quality**: Original audio should be preserved in output

**Automated Checks**:
```bash
# Check video properties
ffprobe -v quiet -print_format json -show_format -show_streams "${JOB_ID}.mp4"

# Expected properties:
# - Duration: matches input audio duration (±0.5s)
# - Resolution: matches input image resolution  
# - Frame rate: 25fps (as specified)
# - Codec: h264
# - Audio: preserved from input
```

## Error Scenarios Testing

### Test Case 5: Invalid Input Validation

**Objective**: Verify proper error handling for invalid inputs

```bash
# Test invalid audio format
curl -X POST "http://localhost:8000/generate" \
  -F "audio_file=@invalid_file.txt" \
  -F "image_file=@sample_face.jpg"

# Expected: 400 Bad Request with error_code "INVALID_AUDIO_FORMAT"

# Test oversized file
curl -X POST "http://localhost:8000/generate" \
  -F "audio_file=@large_file.mp3" \
  -F "image_file=@sample_face.jpg"

# Expected: 413 Request Entity Too Large with error_code "FILE_TOO_LARGE"

# Test image with no detectable face
curl -X POST "http://localhost:8000/generate" \
  -F "audio_file=@sample_audio.mp3" \
  -F "image_file=@landscape.jpg"

# Expected: 400 Bad Request with error_code "NO_FACE_DETECTED"
```

## Performance Benchmarks

### Expected Processing Times
- **15-second audio**: 30-60 seconds processing time
- **30-second audio**: 60-120 seconds processing time
- **GPU vs CPU**: GPU ~10x faster than CPU-only processing

### Resource Usage Monitoring
```bash
# Monitor GPU memory usage during processing
nvidia-smi -l 1

# Monitor system resources
htop

# Expected resource usage:
# - GPU Memory: 3-4GB during processing
# - System RAM: 2-4GB for model loading
# - CPU: 20-40% utilization
# - Disk I/O: Temporary spikes during file operations
```

## Success Criteria

### ✅ Service Health
- [x] Service starts without errors
- [x] Health endpoint returns 200 OK
- [x] GPU detection works correctly
- [x] All required models are loaded

### ✅ Core Functionality
- [x] Accepts valid audio and image files
- [x] Returns job ID for async processing
- [x] Status endpoint shows processing progress
- [x] Generates MP4 video output
- [x] Download endpoint serves video files

### ✅ Quality Standards  
- [x] Lip synchronization is visually accurate
- [x] Video quality matches input image resolution
- [x] Audio quality is preserved in output
- [x] Processing completes within expected timeframes

### ✅ Error Handling
- [x] Invalid inputs return appropriate error codes
- [x] File size limits are enforced
- [x] Face detection validation works
- [x] Error messages are helpful and actionable

## Next Steps

After successful quickstart validation:

1. **Run Full Test Suite**: Execute comprehensive test suite with `pytest tests/`
2. **Performance Testing**: Run load tests with multiple concurrent requests
3. **Production Deployment**: Configure Gunicorn, reverse proxy, and monitoring
4. **Integration Testing**: Test with real client applications and varied input data

## Troubleshooting

### Common Issues

**Issue**: `ImportError: No module named 'torch'`
**Solution**: Verify Python 3.8 and install PyTorch with `pip install torch==1.13.1`

**Issue**: `CUDA out of memory`
**Solution**: Reduce concurrent requests or use CPU-only mode with `CUDA_VISIBLE_DEVICES=""`

**Issue**: `ffmpeg not found`
**Solution**: Install ffmpeg system dependency with `apt-get install ffmpeg`

**Issue**: Processing takes too long (>5 minutes)
**Solution**: Check GPU availability and model loading. Fallback to CPU processing if needed.

**Issue**: Generated video has no lip movement
**Solution**: Verify face detection in input image. Use clear, front-facing portrait images.

### Debug Mode

Enable debug logging for troubleshooting:
```bash
# Start service with debug logging
DEBUG_LEVEL=DEBUG uvicorn src.main:app --reload --log-level debug

# Check logs for detailed processing information
tail -f logs/sadtalker_service.log
```

---

**Status**: Ready for validation ✓  
**Estimated Validation Time**: 15-20 minutes  
**Next Phase**: Phase 2 - Task Generation (/tasks command)