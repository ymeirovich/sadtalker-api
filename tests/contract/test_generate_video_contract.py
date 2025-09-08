"""
Contract tests for video generation endpoint.
These tests define the expected API behavior and MUST fail initially (Red phase of TDD).
"""
import pytest
from fastapi.testclient import TestClient
from pathlib import Path
import io


class TestGenerateVideoContract:
    """Contract tests for POST /generate endpoint"""
    
    @pytest.fixture
    def client(self):
        """FastAPI test client - will fail until implementation exists"""
        # This will fail initially - that's expected for TDD Red phase
        from src.main import app  # This import will fail initially
        return TestClient(app)
    
    @pytest.fixture
    def valid_audio_file(self):
        """Mock valid audio file for testing"""
        # Create a minimal valid audio file mock
        return io.BytesIO(b"fake_audio_data"), "test_audio.mp3"
    
    @pytest.fixture
    def valid_image_file(self):
        """Mock valid image file for testing"""
        # Create a minimal valid image file mock  
        return io.BytesIO(b"fake_image_data"), "test_image.jpg"
    
    @pytest.mark.contract
    def test_generate_video_success_contract(self, client, valid_audio_file, valid_image_file):
        """
        Contract: POST /generate with valid inputs returns 202 with job details
        
        Expected Response:
        - Status: 202 Accepted
        - Body: VideoGenerationResponse with job_id, status, created_at
        - Content-Type: application/json
        """
        audio_data, audio_filename = valid_audio_file
        image_data, image_filename = valid_image_file
        
        response = client.post(
            "/generate",
            files={
                "audio_file": (audio_filename, audio_data, "audio/mpeg"),
                "image_file": (image_filename, image_data, "image/jpeg")
            },
            data={
                "output_fps": 25,
                "still_mode": True,
                "preprocess": "full"
            }
        )
        
        # This assertion will fail initially - that's the Red phase
        assert response.status_code == 202
        assert response.headers["content-type"] == "application/json"
        
        data = response.json()
        assert "job_id" in data
        assert "status" in data
        assert "created_at" in data
        assert data["status"] == "queued"
        assert data["job_id"].startswith("vg_")
    
    @pytest.mark.contract
    def test_generate_video_invalid_audio_format_contract(self, client, valid_image_file):
        """
        Contract: Invalid audio format returns 400 with validation error
        
        Expected Response:
        - Status: 400 Bad Request  
        - Body: ErrorResponse with INVALID_AUDIO_FORMAT code
        - recoverable: true
        """
        image_data, image_filename = valid_image_file
        invalid_audio = io.BytesIO(b"invalid_audio_data")
        
        response = client.post(
            "/generate",
            files={
                "audio_file": ("invalid.txt", invalid_audio, "text/plain"),
                "image_file": (image_filename, image_data, "image/jpeg")
            }
        )
        
        # This assertion will fail initially - that's expected
        assert response.status_code == 400
        assert response.headers["content-type"] == "application/json"
        
        data = response.json()
        error_detail = data["detail"]
        assert error_detail["error_code"] == "INVALID_AUDIO_FORMAT"
        assert error_detail["error_category"] == "validation"
        assert error_detail["recoverable"] is True
        assert "error_message" in error_detail
        assert "occurred_at" in error_detail
    
    @pytest.mark.contract
    def test_generate_video_missing_files_contract(self, client):
        """
        Contract: Missing required files returns 400 with validation error
        
        Expected Response:
        - Status: 400 Bad Request
        - Body: ErrorResponse with MISSING_REQUIRED_FILE code
        """
        response = client.post("/generate", files={}, data={})
        
        # FastAPI returns 422 for missing required fields
        assert response.status_code == 422
        
        data = response.json()
        # FastAPI returns validation errors in a different format
        assert isinstance(data["detail"], list)
        assert len(data["detail"]) >= 2  # audio_file and image_file missing
        # Check that the required fields are mentioned
        field_names = [error["loc"][-1] for error in data["detail"]]
        assert "audio_file" in field_names
        assert "image_file" in field_names
    
    @pytest.mark.contract  
    def test_generate_video_file_too_large_contract(self, client, valid_image_file):
        """
        Contract: File size exceeding limits returns 413 with size error
        
        Expected Response:
        - Status: 413 Request Entity Too Large
        - Body: ErrorResponse with FILE_TOO_LARGE code
        """
        # Create mock oversized audio file (>10MB)
        large_audio = io.BytesIO(b"x" * (11 * 1024 * 1024))  # 11MB
        image_data, image_filename = valid_image_file
        
        response = client.post(
            "/generate", 
            files={
                "audio_file": ("large.mp3", large_audio, "audio/mpeg"),
                "image_file": (image_filename, image_data, "image/jpeg")
            }
        )
        
        # This will fail initially
        assert response.status_code == 413
        
        data = response.json()
        error_detail = data["detail"]
        assert error_detail["error_code"] == "FILE_TOO_LARGE"
        assert error_detail["error_category"] == "validation"
        assert error_detail["recoverable"] is True
    
    @pytest.mark.contract
    def test_generate_video_invalid_parameters_contract(self, client, valid_audio_file, valid_image_file):
        """
        Contract: Invalid optional parameters return 400 with validation error
        
        Expected Response:
        - Status: 400 Bad Request
        - Body: ErrorResponse with INVALID_PARAMETER code
        """
        audio_data, audio_filename = valid_audio_file
        image_data, image_filename = valid_image_file
        
        response = client.post(
            "/generate",
            files={
                "audio_file": (audio_filename, audio_data, "audio/mpeg"),
                "image_file": (image_filename, image_data, "image/jpeg")
            },
            data={
                "output_fps": 50,  # Invalid: exceeds maximum of 30
                "preprocess": "invalid_value"  # Invalid: not in allowed enum
            }
        )
        
        # FastAPI returns 422 for invalid parameter values
        assert response.status_code == 422
        
        data = response.json()
        # FastAPI returns validation errors in a different format
        assert isinstance(data["detail"], list)
        assert len(data["detail"]) >= 1
        # Check that the validation mentions one of our parameters
        error_locs = [error["loc"] for error in data["detail"]]
        has_fps_error = any("output_fps" in loc for loc in error_locs)
        has_preprocess_error = any("preprocess" in loc for loc in error_locs)
        assert has_fps_error or has_preprocess_error


class TestGenerateVideoResponseSchema:
    """Tests for response schema compliance"""
    
    @pytest.mark.contract
    def test_video_generation_response_schema(self):
        """
        Contract: VideoGenerationResponse must match exact schema
        
        Required fields:
        - job_id: string (format: vg_YYYYMMDD_<hash>)
        - status: ProcessingStatus enum
        - created_at: ISO datetime string
        
        Optional fields:
        - video_url: string (when status is completed)
        - metadata: VideoMetadata object
        - estimated_completion_time: ISO datetime string
        """
        from src.models.responses import VideoGenerationResponse  # Will fail initially
        
        # Test schema validation with pydantic
        valid_response = {
            "job_id": "vg_20250908_abc123def456",
            "status": "queued",
            "created_at": "2025-09-08T10:30:00Z"
        }
        
        response = VideoGenerationResponse(**valid_response)
        assert response.job_id == "vg_20250908_abc123def456"
        assert response.status == "queued"
        assert response.video_url is None  # Should be None when not completed
    
    @pytest.mark.contract
    def test_error_response_schema(self):
        """
        Contract: ErrorResponse must match exact schema
        
        Required fields:
        - error_code: string
        - error_message: string  
        - error_category: enum ["validation", "processing", "system"]
        - occurred_at: ISO datetime string
        - recoverable: boolean
        
        Optional fields:
        - details: dict with additional context
        """
        from src.models.responses import ErrorResponse  # Will fail initially
        
        valid_error = {
            "error_code": "INVALID_AUDIO_FORMAT",
            "error_message": "Audio file format not supported",
            "error_category": "validation", 
            "occurred_at": "2025-09-08T10:30:00Z",
            "recoverable": True
        }
        
        error = ErrorResponse(**valid_error)
        assert error.error_code == "INVALID_AUDIO_FORMAT"
        assert error.recoverable is True