"""
Contract tests for health check endpoint.
These tests define the expected API behavior and MUST fail initially (Red phase of TDD).
"""
import pytest
from fastapi.testclient import TestClient


class TestHealthCheckContract:
    """Contract tests for GET /health endpoint"""
    
    @pytest.fixture
    def client(self):
        """FastAPI test client - will fail until implementation exists"""
        # This will fail initially - that's expected for TDD Red phase
        from src.main import app  # This import will fail initially
        return TestClient(app)
    
    @pytest.mark.contract
    def test_health_check_success_contract(self, client):
        """
        Contract: GET /health returns service status information
        
        Expected Response:
        - Status: 200 OK
        - Body: Health status with version and GPU availability
        - Content-Type: application/json
        - Response time: <1 second
        """
        response = client.get("/health")
        
        # This assertion will fail initially - that's the Red phase
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"
        
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert "gpu_available" in data
        assert data["status"] == "healthy"
        assert isinstance(data["gpu_available"], bool)
        assert isinstance(data["version"], str)
    
    @pytest.mark.contract
    def test_health_check_response_time_contract(self, client):
        """
        Contract: Health check should respond quickly (<1 second)
        
        Expected Behavior:
        - Response time under 1000ms
        - No heavy computations in health check
        - Always available even under load
        """
        import time
        
        start_time = time.time()
        response = client.get("/health")
        end_time = time.time()
        
        response_time = end_time - start_time
        
        # This will fail initially
        assert response.status_code == 200
        assert response_time < 1.0  # Less than 1 second
    
    @pytest.mark.contract
    def test_health_check_no_authentication_required(self, client):
        """
        Contract: Health endpoint should not require authentication
        
        Expected Behavior:
        - No authentication headers required
        - Always accessible for monitoring
        - Public endpoint for load balancers/health checks
        """
        # Call without any authentication
        response = client.get("/health")
        
        # This will fail initially
        assert response.status_code == 200
        # Should not return 401 Unauthorized or 403 Forbidden
        assert response.status_code not in [401, 403]
    
    @pytest.mark.contract
    def test_health_check_gpu_detection_contract(self, client):
        """
        Contract: Health check should accurately report GPU availability
        
        Expected Behavior:
        - gpu_available: true if CUDA GPU detected
        - gpu_available: false if no GPU or CPU-only mode
        - Consistent reporting across calls
        """
        response = client.get("/health")
        
        # This will fail initially  
        assert response.status_code == 200
        
        data = response.json()
        gpu_available = data["gpu_available"]
        
        # Make another call to verify consistency
        response2 = client.get("/health")
        data2 = response2.json()
        
        # GPU availability should be consistent
        assert data2["gpu_available"] == gpu_available
    
    @pytest.mark.contract
    def test_health_check_version_format_contract(self, client):
        """
        Contract: Version should follow semantic versioning format
        
        Expected Format:
        - Semantic versioning: MAJOR.MINOR.PATCH (e.g., "1.0.0")
        - No additional metadata in health check
        - Consistent across service restarts
        """
        response = client.get("/health")
        
        # This will fail initially
        assert response.status_code == 200
        
        data = response.json()
        version = data["version"]
        
        # Basic semantic versioning pattern check
        import re
        version_pattern = r'^\d+\.\d+\.\d+$'
        assert re.match(version_pattern, version), f"Version '{version}' doesn't match semantic versioning"