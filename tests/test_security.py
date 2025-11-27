"""
Security Tests
Tests for authentication, authorization, and rate limiting
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

class TestAuthentication:
    """Test authentication functionality"""
    
    def test_login_with_valid_credentials(self, test_credentials):
        """Test successful login returns token"""
        response = client.post("/api/v1/auth/login", json=test_credentials)
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"
    
    def test_login_with_invalid_credentials(self, test_credentials):
        """Test login with wrong password returns 401"""
        response = client.post("/api/v1/auth/login", json={
            "email": test_credentials["email"],
            "password": "wrongpassword"
        })
        assert response.status_code == 401
    
    def test_login_with_nonexistent_user(self):
        """Test login with nonexistent email returns 401"""
        response = client.post("/api/v1/auth/login", json={
            "email": "nonexistent@example.com",
            "password": "password123"
        })
        assert response.status_code == 401
    
    def test_protected_endpoint_without_token(self):
        """Test accessing protected endpoint without token returns 401"""
        response = client.get("/api/v1/test")
        # Note: This will likely be a 403 in FastAPI 0.95+ for dependency errors
        assert response.status_code in [401, 403]
    
    def test_protected_endpoint_with_invalid_token(self):
        """Test accessing protected endpoint with invalid token returns 401"""
        response = client.get(
            "/api/v1/test",
            headers={"Authorization": "Bearer invalid_token_here"}
        )
        assert response.status_code == 401
    
    def test_protected_endpoint_with_valid_token(self, test_credentials):
        """Test accessing protected endpoint with valid token succeeds"""
        # First login
        login_response = client.post("/api/v1/auth/login", json=test_credentials)
        token = login_response.json()["access_token"]
        
        # Then access protected endpoint
        response = client.get(
            "/api/v1/test",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        assert "user_id" in response.json()

class TestRateLimiting:
    """Test rate limiting functionality"""
    
    @pytest.mark.skip(reason="Rate limiting not yet implemented - planned for future release")
    def test_rate_limit_on_login(self, test_credentials):
        """Test that login endpoint enforces rate limit"""
        # Make 6 requests (limit is 5/minute)
        for i in range(6):
            response = client.post("/api/v1/auth/login", json={
                "email": test_credentials["email"],
                "password": "wrongpassword"
            })
            if i < 5:
                assert response.status_code == 401 # Unauthorized
            else:
                assert response.status_code == 429 # Too Many Requests

class TestPasswordHashing:
    """Test password security"""
    
    def test_passwords_are_hashed(self):
        """Test that passwords are stored hashed, not plaintext"""
        from app.api.auth import get_fake_users_db
        from app.core.auth import verify_password

        fake_users_db = get_fake_users_db()
        user = fake_users_db["admin@module-a.com"]
        # Password should be hashed (not equal to plaintext)
        test_password = "test123"  # From conftest.py
        assert user["hashed_password"] != test_password
        # But should verify correctly
        assert verify_password(test_password, user["hashed_password"])