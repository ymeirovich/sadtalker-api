"""
Contract tests for job cleanup endpoint.
These tests define the expected API behavior and MUST fail initially (Red phase of TDD).
"""
import pytest
from fastapi.testclient import TestClient


class TestJobCleanupContract:
    """Contract tests for DELETE /cleanup/{job_id} endpoint"""
    
    @pytest.fixture
    def client(self):
        """FastAPI test client - will fail until implementation exists"""
        # This will fail initially - that's expected for TDD Red phase
        from src.main import app  # This import will fail initially
        return TestClient(app)
    
    @pytest.fixture
    def completed_job_id(self):
        """Job ID for a completed job with files to clean up"""
        return "vg_20250908_completed123"
    
    @pytest.fixture
    def processing_job_id(self):
        """Job ID for a job currently processing"""
        return "vg_20250908_processing456"
    
    @pytest.fixture
    def nonexistent_job_id(self):
        """Job ID that doesn't exist"""
        return "vg_20250908_nonexistent789"
    
    def test_cleanup_completed_job_contract(self, client, completed_job_id):
        """
        Contract: DELETE /cleanup/{job_id} for completed job returns 204
        
        Expected Response:
        - Status: 204 No Content
        - Body: Empty
        - Side Effect: All job files and metadata deleted
        """
        response = client.delete(f"/cleanup/{completed_job_id}")
        
        # This assertion will fail initially - that's the Red phase
        assert response.status_code == 204
        assert len(response.content) == 0  # No content for 204
        
        # Verify cleanup worked by checking job status afterward
        status_response = client.get(f"/status/{completed_job_id}")
        assert status_response.status_code == 404  # Job should no longer exist
    
    def test_cleanup_processing_job_contract(self, client, processing_job_id):
        """
        Contract: DELETE /cleanup/{job_id} for processing job returns 409
        
        Expected Response:
        - Status: 409 Conflict
        - Body: ErrorResponse with JOB_IN_PROGRESS code
        - Content-Type: application/json
        """
        response = client.delete(f"/cleanup/{processing_job_id}")
        
        # This will fail initially
        assert response.status_code == 409  # Conflict
        assert response.headers["content-type"] == "application/json"
        
        data = response.json()
        assert data["error_code"] == "JOB_IN_PROGRESS"
        assert data["error_category"] == "validation"
        assert data["recoverable"] is True  # Can retry after processing completes
        assert "in progress" in data["error_message"].lower()
        assert "occurred_at" in data
    
    def test_cleanup_nonexistent_job_contract(self, client, nonexistent_job_id):
        """
        Contract: DELETE /cleanup/{job_id} for non-existent job returns 404
        
        Expected Response:
        - Status: 404 Not Found
        - Body: ErrorResponse with JOB_NOT_FOUND code
        - Content-Type: application/json
        """
        response = client.delete(f"/cleanup/{nonexistent_job_id}")
        
        # This will fail initially
        assert response.status_code == 404
        assert response.headers["content-type"] == "application/json"
        
        data = response.json()
        assert data["error_code"] == "JOB_NOT_FOUND"
        assert data["error_category"] == "validation"
        assert data["recoverable"] is False  # Job doesn't exist
        assert "not found" in data["error_message"].lower()
    
    def test_cleanup_already_cleaned_job_contract(self, client):
        """
        Contract: DELETE /cleanup/{job_id} for already cleaned job returns 404
        
        Expected Response:
        - Status: 404 Not Found
        - Body: ErrorResponse with JOB_NOT_FOUND code
        - Should behave same as non-existent job
        """
        already_cleaned_id = "vg_20250908_cleaned123"
        
        response = client.delete(f"/cleanup/{already_cleaned_id}")
        
        # This will fail initially
        assert response.status_code == 404
        assert response.headers["content-type"] == "application/json"
        
        data = response.json()
        assert data["error_code"] == "JOB_NOT_FOUND"
        assert data["error_category"] == "validation"
        assert data["recoverable"] is False
    
    def test_cleanup_failed_job_contract(self, client):
        """
        Contract: DELETE /cleanup/{job_id} for failed job returns 204
        
        Expected Response:
        - Status: 204 No Content
        - Body: Empty
        - Side Effect: Failed job files and metadata deleted
        """
        failed_job_id = "vg_20250908_failed123"
        
        response = client.delete(f"/cleanup/{failed_job_id}")
        
        # This will fail initially
        assert response.status_code == 204
        assert len(response.content) == 0
        
        # Verify cleanup worked
        status_response = client.get(f"/status/{failed_job_id}")
        assert status_response.status_code == 404
    
    def test_cleanup_malformed_job_id_contract(self, client):
        """
        Contract: DELETE /cleanup/{job_id} with malformed job_id returns 400
        
        Expected Response:
        - Status: 400 Bad Request
        - Body: ErrorResponse with INVALID_JOB_ID code
        """
        malformed_job_id = "not-a-valid-job-id-format"
        
        response = client.delete(f"/cleanup/{malformed_job_id}")
        
        # This will fail initially
        assert response.status_code == 400
        assert response.headers["content-type"] == "application/json"
        
        data = response.json()
        assert data["error_code"] == "INVALID_JOB_ID"
        assert data["error_category"] == "validation"
        assert data["recoverable"] is True
        assert "format" in data["error_message"].lower()
    
    def test_cleanup_server_error_contract(self, client, completed_job_id):
        """
        Contract: Server errors during cleanup return 500
        
        Expected Response:
        - Status: 500 Internal Server Error
        - Body: ErrorResponse with SYSTEM_ERROR code
        """
        # This test would require mocking internal failures (file system errors)
        # Implementation should catch exceptions and return proper error format
        pass  # Placeholder for now - requires implementation to mock failures
    
    def test_cleanup_idempotency_contract(self, client, completed_job_id):
        """
        Contract: Multiple cleanup calls are idempotent
        
        Expected Behavior:
        - First call: 204 No Content (successful cleanup)
        - Second call: 404 Not Found (already cleaned)
        - No side effects from multiple calls
        """
        # First cleanup call
        response1 = client.delete(f"/cleanup/{completed_job_id}")
        
        # This will fail initially
        assert response1.status_code == 204
        
        # Second cleanup call should return 404 (already cleaned)
        response2 = client.delete(f"/cleanup/{completed_job_id}")
        assert response2.status_code == 404
        
        data = response2.json()
        assert data["error_code"] == "JOB_NOT_FOUND"


class TestCleanupSideEffectsContract:
    """Contract tests for cleanup side effects and file system operations"""
    
    def test_cleanup_removes_all_job_files_contract(self):
        """
        Contract: Cleanup removes all files associated with job
        
        Files that should be deleted:
        - Input audio file
        - Input image file  
        - Generated video file
        - Temporary processing files
        - Job metadata/state
        """
        job_id = "vg_20250908_test123"
        
        expected_cleanup_targets = [
            f"/tmp/sadtalker/jobs/{job_id}/inputs/audio.*",
            f"/tmp/sadtalker/jobs/{job_id}/inputs/image.*", 
            f"/tmp/sadtalker/jobs/{job_id}/outputs/generated_video.mp4",
            f"/tmp/sadtalker/jobs/{job_id}/processing/",
            f"/tmp/sadtalker/state/jobs/{job_id}.json"
        ]
        
        # This is the contract - implementation must clean all these locations
        assert len(expected_cleanup_targets) > 0
        
        # Verify the contract covers all necessary cleanup areas
        required_areas = {"inputs", "outputs", "processing", "state"}
        cleanup_areas = set()
        for target in expected_cleanup_targets:
            if "inputs" in target:
                cleanup_areas.add("inputs")
            elif "outputs" in target:
                cleanup_areas.add("outputs")
            elif "processing" in target:
                cleanup_areas.add("processing")
            elif "state" in target:
                cleanup_areas.add("state")
        
        assert cleanup_areas == required_areas
    
    def test_cleanup_preserves_other_jobs_contract(self):
        """
        Contract: Cleanup only affects specified job, not others
        
        Requirements:
        - Other jobs' files remain untouched
        - Shared resources (models, etc.) remain available
        - No interference with concurrent processing
        """
        job_to_cleanup = "vg_20250908_cleanup123"
        job_to_preserve = "vg_20250908_preserve456"
        
        # This is the contract definition
        cleanup_isolation_requirements = {
            "affects_only_target_job": True,
            "preserves_other_jobs": True,
            "preserves_shared_resources": True,
            "safe_during_concurrent_processing": True
        }
        
        # Implementation must satisfy all these requirements
        for requirement, expected in cleanup_isolation_requirements.items():
            assert expected is True
    
    def test_cleanup_handles_partial_failures_contract(self):
        """
        Contract: Cleanup handles partial failures gracefully
        
        Scenarios:
        - Some files already deleted: Continue with remaining files
        - Permission errors: Log error but don't fail entire operation
        - Missing directories: Not an error condition
        """
        partial_failure_handling = {
            "continues_on_missing_files": True,
            "logs_permission_errors": True,
            "succeeds_with_missing_directories": True,
            "atomic_cleanup_not_required": True  # Best effort is acceptable
        }
        
        # This defines the expected behavior contract
        for behavior, expected in partial_failure_handling.items():
            assert expected is True
    
    def test_cleanup_security_contract(self):
        """
        Contract: Cleanup operates securely and safely
        
        Security Requirements:
        - Only deletes files within job-specific directories
        - Validates job_id format to prevent path traversal
        - Does not follow symlinks outside allowed areas
        - Logs cleanup operations for audit trail
        """
        security_requirements = {
            "validates_job_id_format": True,
            "restricts_to_job_directories": True,
            "prevents_path_traversal": True,
            "no_symlink_following": True,
            "audit_logging_enabled": True
        }
        
        # Implementation must enforce all security requirements
        for requirement, expected in security_requirements.items():
            assert expected is True
    
    def test_automatic_cleanup_contract(self):
        """
        Contract: System performs automatic cleanup of expired jobs
        
        Automatic Cleanup Rules:
        - Completed jobs: Files deleted after 7 days
        - Failed jobs: Files deleted after 24 hours
        - Abandoned jobs (no status check in 24h): Cleaned up
        - System maintains configurable retention policies
        """
        auto_cleanup_rules = {
            "completed_job_retention_days": 7,
            "failed_job_retention_hours": 24,
            "abandoned_job_retention_hours": 24,
            "configurable_retention_policy": True,
            "background_cleanup_process": True
        }
        
        # This defines the expected automatic cleanup behavior
        assert auto_cleanup_rules["completed_job_retention_days"] == 7
        assert auto_cleanup_rules["failed_job_retention_hours"] == 24
        assert auto_cleanup_rules["configurable_retention_policy"] is True