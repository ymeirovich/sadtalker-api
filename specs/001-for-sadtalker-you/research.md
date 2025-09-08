# Research Findings: SadTalker Video Generation Service

**Date**: 2025-09-08  
**Feature**: SadTalker Video Generation Service  
**Phase**: 0 - Research & Architecture Clarification

## Research Objectives

Based on the feature specification and technical context, the following research areas were identified:

1. Audio format requirements and size limits
2. Image format and resolution requirements  
3. Video output format and quality specifications
4. Performance targets and processing time limits
5. Concurrent user capacity and resource requirements

## Findings

### 1. SadTalker Audio Requirements

**Decision**: Support MP3, WAV, and M4A formats with duration limits of 30 seconds and file size limits of 10MB

**Rationale**: 
- SadTalker works best with clear audio input at 16kHz or 22kHz sampling rate
- 30-second limit ensures reasonable processing times (30-90 seconds) and memory usage
- Common formats (MP3, WAV, M4A) cover 95% of user scenarios
- 10MB limit accommodates high-quality audio while preventing resource exhaustion

**Alternatives Considered**:
- Unlimited duration: Rejected due to GPU memory constraints and processing time concerns
- Only WAV support: Rejected due to user convenience (most users have MP3/M4A)
- Lower quality requirements: Rejected as it impacts lip-sync accuracy

### 2. SadTalker Image Requirements

**Decision**: Support JPG, PNG formats with minimum resolution of 256x256 pixels, maximum 1024x1024 pixels, file size limit of 5MB

**Rationale**:
- SadTalker requires clear face detection for optimal results
- 256x256 minimum ensures sufficient facial detail for lip-sync generation
- 1024x1024 maximum balances quality with processing speed and memory usage
- Face should occupy at least 40% of image frame for best results

**Alternatives Considered**:
- Higher resolution support (2K+): Rejected due to GPU memory limitations and diminishing returns
- Lower minimum resolution: Rejected as it compromises lip-sync quality
- Additional formats (WebP, TIFF): Deferred to future versions

### 3. SadTalker Video Output Specifications

**Decision**: Generate MP4 videos with H.264 encoding, 25fps, resolution matching input image (up to 1024x1024)

**Rationale**:
- MP4/H.264 provides broad compatibility across devices and platforms
- 25fps provides smooth motion while keeping file sizes reasonable
- Matching input resolution maintains image quality without upscaling artifacts
- Average compression ratio of 10:1 for reasonable download sizes

**Alternatives Considered**:
- WebM format: Rejected due to limited device compatibility
- Higher frame rates (30/60fps): Rejected due to processing time and minimal quality improvement
- Multiple output formats: Deferred to future versions

### 4. FastAPI Performance Characteristics

**Decision**: Synchronous processing with 120-second timeout, async file upload handling

**Rationale**:
- SadTalker processing is inherently CPU/GPU bound and doesn't benefit from async
- 120-second timeout accommodates worst-case processing time (30-second audio = ~90-second processing)
- Async file handling improves user experience during upload
- Simple error handling and progress feedback

**Alternatives Considered**:
- Background task queue (Celery): Deferred to v2.0 due to deployment complexity
- WebSocket progress updates: Deferred due to client complexity
- Shorter timeouts: Rejected as processing time varies significantly with content

### 5. Resource Requirements and Scaling

**Decision**: Single-instance deployment with request queuing, 4-8GB GPU memory requirement, 2-4 concurrent requests

**Rationale**:
- SadTalker models require ~3GB GPU memory per instance
- 8GB GPU can handle 2 concurrent requests comfortably with memory buffer
- Request queuing prevents GPU memory exhaustion
- Single instance simplifies deployment and debugging for v1.0

**Alternatives Considered**:
- Multi-instance scaling: Deferred to v2.0 due to GPU resource coordination complexity
- CPU-only processing: Rejected due to 10x+ processing time increase
- Higher concurrency: Rejected due to GPU memory constraints

### 6. Error Handling and Validation

**Decision**: Comprehensive input validation with detailed error messages, graceful degradation on processing failures

**Rationale**:
- Pre-processing validation prevents GPU resource waste on invalid inputs
- Detailed error messages improve user experience and reduce support burden
- Face detection validation ensures SadTalker has suitable input
- Processing failures return partial results when possible

**Alternatives Considered**:
- Minimal validation: Rejected due to resource waste and poor user experience
- Silent failures: Rejected due to user frustration and debugging difficulty

## Technical Architecture Decisions

### API Design Pattern
**Decision**: RESTful API with synchronous processing and polling endpoint

**Endpoints**:
- `POST /generate` - Submit audio and image files
- `GET /status/{job_id}` - Check processing status  
- `GET /download/{video_id}` - Download generated video
- `DELETE /cleanup/{job_id}` - Clean up temporary files

### File Storage Strategy
**Decision**: Local filesystem with structured temporary directories and cleanup

**Structure**:
```
/tmp/sadtalker/
├── uploads/{job_id}/
│   ├── audio.*
│   └── image.*
├── processing/{job_id}/
└── outputs/{job_id}/
    └── result.mp4
```

### Dependency Management
**Decision**: Pinned versions for core dependencies, automated testing on Python 3.8

**Key Dependencies**:
- FastAPI==0.104.1
- torch==1.13.1 (SadTalker compatibility)
- torchvision==0.14.1
- opencv-python==4.8.1
- ffmpeg-python==0.2.0

## Implementation Priorities

### Phase 1 (MVP)
- Core video generation functionality
- Basic input validation
- Synchronous API endpoints
- Local file storage
- Docker containerization

### Phase 2 (Production Ready)
- Background task processing
- Advanced error recovery
- Metrics and monitoring  
- Load balancing support
- Cloud storage integration

### Phase 3 (Scale & Features)
- Multi-language audio support
- Batch processing
- Advanced customization options
- Performance optimizations

## Risk Mitigation

### GPU Memory Management
- Implement proper model cleanup after each request
- Monitor memory usage and implement circuit breakers
- Fallback to CPU processing for small requests if GPU unavailable

### Processing Failures
- Comprehensive input validation before GPU processing
- Timeout handling with graceful cleanup
- Detailed error logging for debugging

### Security Considerations
- File type validation beyond extension checking
- Size limits enforced at multiple levels
- Temporary file cleanup with secure deletion
- Input sanitization for all user data

---

**Status**: Complete ✓  
**Next Phase**: Phase 1 - Design & Contracts (data-model.md, contracts/, quickstart.md)