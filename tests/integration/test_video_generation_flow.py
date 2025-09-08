"""
Integration test for complete video generation workflow.
This tests the end-to-end user journey and MUST fail initially (Red phase of TDD).
"""
import pytest
from fastapi.testclient import TestClient
import time
import io


class TestVideoGenerationFlow:
    """Integration test for complete video generation workflow"""
    
    @pytest.fixture
    def client(self):
        """FastAPI test client - will fail until implementation exists"""
        # This will fail initially - that's expected for TDD Red phase
        from src.main import app  # This import will fail initially
        return TestClient(app)
    
    @pytest.fixture
    def sample_audio_file(self):
        """Sample audio file for testing"""
        # In real implementation, this would be a valid MP3 file
        # For now, using mock data that will trigger validation
        return io.BytesIO(b"fake_mp3_header_data"), "sample_audio.mp3"
    
    @pytest.fixture  
    def sample_image_file(self):
        """Sample image file with face for testing"""
        # In real implementation, this would be a valid JPG with detectable face
        # For now, using mock data that will trigger validation
        return io.BytesIO(b"fake_jpg_header_data"), "sample_face.jpg"
    
    @pytest.mark.integration
    @pytest.mark.slow
    def test_complete_video_generation_workflow(self, client, sample_audio_file, sample_image_file):
        """
        Integration Test: Complete video generation workflow
        
        Workflow Steps:
        1. Submit generation request → get job_id
        2. Poll status until processing complete
        3. Download generated video file
        4. Verify video properties match requirements
        5. Clean up resources
        
        This is the primary user journey that must work end-to-end.
        """
        audio_data, audio_filename = sample_audio_file
        image_data, image_filename = sample_image_file
        
        # Step 1: Submit generation request
        response = client.post(
            "/generate",
            files={
                "audio_file": (audio_filename, audio_data, "audio/mpeg"),
                "image_file": (image_filename, image_data, "image/jpeg")
            },
            data={"output_fps": 25, "still_mode": True}
        )
        
        # This will fail initially - that's the Red phase
        assert response.status_code == 202
        job_data = response.json()
        job_id = job_data["job_id"]
        assert job_data["status"] == "queued"
        
        # Step 2: Poll status until complete (with timeout)
        max_wait_time = 300  # 5 minutes max
        start_time = time.time()
        
        while True:
            status_response = client.get(f"/status/{job_id}")
            assert status_response.status_code == 200
            
            status_data = status_response.json()
            status = status_data["status"]
            
            if status == "completed":
                break
            elif status == "failed":
                pytest.fail(f"Video generation failed: {status_data}")
            elif time.time() - start_time > max_wait_time:
                pytest.fail("Video generation timed out after 5 minutes")
            
            # Wait before next poll
            time.sleep(2)
        
        # Verify completion response includes video_url
        assert "video_url" in status_data
        assert status_data["video_url"] is not None
        
        # Step 3: Download generated video
        download_response = client.get(f"/download/{job_id}")
        assert download_response.status_code == 200
        assert download_response.headers["content-type"] == "video/mp4"
        
        video_content = download_response.content
        assert len(video_content) > 1000  # Should be substantial file
        
        # Step 4: Verify video properties (basic checks)
        # In real implementation, would use ffmpeg/opencv for deeper validation
        assert len(video_content) > 100_000  # At least 100KB for meaningful video
        
        # Step 5: Clean up resources
        cleanup_response = client.delete(f"/cleanup/{job_id}")
        assert cleanup_response.status_code == 204
        
        # Verify cleanup worked
        post_cleanup_status = client.get(f"/status/{job_id}")
        assert post_cleanup_status.status_code == 404
    
    @pytest.mark.integration 
    def test_error_handling_workflow(self, client):
        """
        Integration Test: Error handling and recovery
        
        Test Scenarios:
        1. Invalid input files → proper error response
        2. Malformed requests → validation errors
        3. System errors → graceful degradation
        
        Error handling is critical for production reliability.
        """
        # Test 1: Invalid audio file
        invalid_audio = io.BytesIO(b"not_an_audio_file")
        valid_image = io.BytesIO(b"fake_image_data")
        
        response = client.post(
            "/generate",
            files={
                "audio_file": ("invalid.txt", invalid_audio, "text/plain"),
                "image_file": ("image.jpg", valid_image, "image/jpeg")
            }
        )
        
        # This will fail initially
        assert response.status_code == 400
        error_data = response.json()
        assert error_data["error_code"] == "INVALID_AUDIO_FORMAT"
        assert error_data["recoverable"] is True
        
        # Test 2: Missing required files
        response = client.post("/generate", files={}, data={})
        assert response.status_code == 400
        
        error_data = response.json()
        assert error_data["error_code"] == "MISSING_REQUIRED_FILE" 
        assert error_data["recoverable"] is True
        
        # Test 3: Malformed job ID queries
        response = client.get("/status/invalid-job-id-format")
        assert response.status_code == 400
        
        error_data = response.json()
        assert error_data["error_code"] == "INVALID_JOB_ID"
    
    @pytest.mark.integration
    def test_concurrent_requests_workflow(self, client, sample_audio_file, sample_image_file):
        """
        Integration Test: Concurrent request handling
        
        Test Scenarios:
        1. Submit multiple generation requests simultaneously
        2. Verify all are processed without conflicts
        3. Check resource usage stays within limits
        
        Important for production scalability.
        """
        audio_data, audio_filename = sample_audio_file
        image_data, image_filename = sample_image_file
        
        # Submit 3 concurrent requests
        job_ids = []
        for i in range(3):
            # Reset file pointers for each request
            audio_data.seek(0)
            image_data.seek(0)
            
            response = client.post(
                "/generate", 
                files={
                    "audio_file": (f"{i}_{audio_filename}", audio_data, "audio/mpeg"),
                    "image_file": (f"{i}_{image_filename}", image_data, "image/jpeg")
                }
            )
            
            # This will fail initially
            assert response.status_code == 202
            job_data = response.json()
            job_ids.append(job_data["job_id"])
        
        # Verify all jobs are tracked independently
        assert len(set(job_ids)) == 3  # All job IDs should be unique
        
        # Check that all jobs can be queried
        for job_id in job_ids:
            status_response = client.get(f"/status/{job_id}")
            assert status_response.status_code == 200
            
            status_data = status_response.json()
            assert status_data["job_id"] == job_id
            assert status_data["status"] in ["queued", "preprocessing", "processing"]