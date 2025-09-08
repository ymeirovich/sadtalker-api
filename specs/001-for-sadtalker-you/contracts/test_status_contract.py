"""
Contract tests for job status endpoint.
These tests define the expected API behavior and MUST fail initially (Red phase of TDD).
"""
import pytest
from fastapi.testclient import TestClient


class TestJobStatusContract:
    """Contract tests for GET /status/{job_id} endpoint"""
    
    @pytest.fixture
    def client(self):
        """FastAPI test client - will fail until implementation exists"""
        # This will fail initially - that's expected for TDD Red phase
        from src.main import app  # This import will fail initially
        return TestClient(app)
    
    @pytest.fixture
    def valid_job_id(self):
        """Valid job ID for testing"""
        return "vg_20250908_abc123def456"
    
    @pytest.fixture
    def invalid_job_id(self):
        """Invalid job ID for testing"""
        return "invalid_job_id"
    
    def test_get_status_queued_job_contract(self, client, valid_job_id):
        """
        Contract: GET /status/{job_id} for queued job returns proper response
        
        Expected Response:
        - Status: 200 OK
        - Body: VideoGenerationResponse with status="queued"
        - Content-Type: application/json
        """
        response = client.get(f"/status/{valid_job_id}")
        
        # This assertion will fail initially - that's the Red phase
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"
        
        data = response.json()
        assert data["job_id"] == valid_job_id
        assert data["status"] in ["queued", "preprocessing", "processing", "postprocessing", "completed"]
        assert "created_at" in data
    
    def test_get_status_processing_job_contract(self, client, valid_job_id):
        """
        Contract: GET /status/{job_id} for processing job includes progress info
        
        Expected Response:
        - Status: 200 OK
        - Body: VideoGenerationResponse with progress information
        - estimated_completion_time may be present
        """
        response = client.get(f"/status/{valid_job_id}")
        
        # This will fail initially
        assert response.status_code == 200
        
        data = response.json()
        assert data["job_id"] == valid_job_id
        
        # If job is processing, should have progress indicators
        if data["status"] in ["processing", "postprocessing"]:
            assert "estimated_completion_time" in data
    
    def test_get_status_completed_job_contract(self, client, valid_job_id):
        """
        Contract: GET /status/{job_id} for completed job includes video_url
        
        Expected Response:  
        - Status: 200 OK
        - Body: VideoGenerationResponse with video_url and metadata
        - video_url points to download endpoint
        """
        # This test assumes job is completed - would need setup in real scenario
        response = client.get(f"/status/{valid_job_id}")
        
        # This will fail initially
        assert response.status_code == 200
        
        data = response.json()
        if data["status"] == "completed":
            assert "video_url" in data
            assert data["video_url"] is not None
            assert data["video_url"].startswith("/download/")
            assert "metadata" in data
            
            # Verify metadata structure
            metadata = data["metadata"]
            assert "duration_seconds" in metadata
            assert "resolution" in metadata
            assert "file_size_mb" in metadata
            assert "format" in metadata
    
    def test_get_status_failed_job_contract(self, client, valid_job_id):
        """
        Contract: GET /status/{job_id} for failed job includes error information
        
        Expected Response:
        - Status: 200 OK (job exists, but failed)
        - Body: VideoGenerationResponse with status="failed"
        - Should include error details in response
        """
        response = client.get(f"/status/{valid_job_id}")
        
        # This will fail initially
        assert response.status_code == 200
        
        data = response.json()
        if data["status"] == "failed":
            # Should have error information in the response
            # Implementation may include error details in metadata or separate field
            assert "error_message" in data or ("metadata" in data and "error" in data["metadata"])
    
    def test_get_status_nonexistent_job_contract(self, client, invalid_job_id):
        """
        Contract: GET /status/{job_id} for non-existent job returns 404
        
        Expected Response:
        - Status: 404 Not Found
        - Body: ErrorResponse with JOB_NOT_FOUND code
        - Content-Type: application/json
        """
        response = client.get(f"/status/{invalid_job_id}")
        
        # This will fail initially
        assert response.status_code == 404
        assert response.headers["content-type"] == "application/json"
        
        data = response.json()
        assert data["error_code"] == "JOB_NOT_FOUND"
        assert data["error_category"] == "validation"
        assert data["recoverable"] is False  # Job doesn't exist, can't be recovered
        assert "error_message" in data
        assert "occurred_at" in data
    
    def test_get_status_expired_job_contract(self, client):
        """
        Contract: GET /status/{job_id} for expired job returns appropriate response
        
        Expected Response:
        - Status: 410 Gone (resource existed but is no longer available)
        - Body: ErrorResponse with JOB_EXPIRED code
        """
        expired_job_id = "vg_20250101_expired123"
        
        response = client.get(f"/status/{expired_job_id}")
        
        # This will fail initially
        assert response.status_code == 410  # Gone
        assert response.headers["content-type"] == "application/json"
        
        data = response.json()
        assert data["error_code"] == "JOB_EXPIRED"
        assert data["error_category"] == "system"
        assert data["recoverable"] is False
        assert "Results have been cleaned up" in data["error_message"]
    
    def test_get_status_malformed_job_id_contract(self, client):
        """
        Contract: GET /status/{job_id} with malformed job_id returns 400
        
        Expected Response:
        - Status: 400 Bad Request
        - Body: ErrorResponse with INVALID_JOB_ID code
        """
        malformed_job_id = "not-a-valid-job-id-format"
        
        response = client.get(f"/status/{malformed_job_id}")
        
        # This will fail initially
        assert response.status_code == 400
        assert response.headers["content-type"] == "application/json"
        
        data = response.json()
        assert data["error_code"] == "INVALID_JOB_ID"
        assert data["error_category"] == "validation"
        assert data["recoverable"] is True  # User can provide correct format
    
    def test_get_status_server_error_contract(self, client, valid_job_id):
        """
        Contract: Server errors during status check return 500
        
        Expected Response:
        - Status: 500 Internal Server Error
        - Body: ErrorResponse with SYSTEM_ERROR code
        - recoverable: false (system issue)
        """
        # This test would require mocking internal failures
        # Implementation should catch exceptions and return proper error format
        pass  # Placeholder for now - requires implementation to mock failures


class TestStatusResponseSchema:
    """Tests for status response schema compliance"""
    
    def test_video_generation_response_all_statuses_schema(self):
        """
        Contract: VideoGenerationResponse schema valid for all status values
        
        Each status should have appropriate fields:
        - queued: basic info only
        - processing: progress info
        - completed: video_url and metadata
        - failed: error information
        """
        from src.models.responses import VideoGenerationResponse  # Will fail initially
        
        # Test each status type
        statuses_to_test = [
            {
                "status": "queued",
                "required_fields": ["job_id", "status", "created_at"],
                "optional_fields": ["estimated_completion_time"]
            },
            {
                "status": "processing", 
                "required_fields": ["job_id", "status", "created_at"],
                "optional_fields": ["estimated_completion_time"]
            },
            {
                "status": "completed",
                "required_fields": ["job_id", "status", "created_at", "video_url", "metadata"],
                "optional_fields": []
            }
        ]
        
        for test_case in statuses_to_test:
            base_data = {
                "job_id": "vg_20250908_test123",
                "status": test_case["status"],
                "created_at": "2025-09-08T10:30:00Z"
            }
            
            # Add required fields for specific statuses
            if test_case["status"] == "completed":
                base_data.update({
                    "video_url": "/download/vg_20250908_test123",
                    "metadata": {
                        "duration_seconds": 15.0,
                        "resolution": "512x512",
                        "file_size_mb": 2.5,
                        "format": "mp4"
                    }
                })
            
            response = VideoGenerationResponse(**base_data)
            assert response.status == test_case["status"]
    
    def test_processing_status_enum_values(self):
        """
        Contract: ProcessingStatus enum contains all required values
        
        Required values:
        - queued, preprocessing, processing, postprocessing, completed, failed, expired
        """
        from src.models.responses import ProcessingStatus  # Will fail initially
        
        expected_statuses = {
            "queued", "preprocessing", "processing", 
            "postprocessing", "completed", "failed", "expired"
        }
        
        # Get all enum values
        actual_statuses = {status.value for status in ProcessingStatus}
        
        assert expected_statuses == actual_statuses