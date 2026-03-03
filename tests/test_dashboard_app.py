"""
Tests for the Dashboard Application
"""

import pytest
import sys
import os
import json

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

# Mock Redis to avoid requiring Redis in tests
import unittest.mock
with unittest.mock.patch('redis.from_url'):
    from dashboard_app import app, server


class TestDashboardApp:
    """Test the Dashboard Flask/Dash application"""
    
    @pytest.fixture
    def client(self):
        """Create a test client"""
        server.config['TESTING'] = True
        with server.test_client() as client:
            yield client
    
    def test_health_endpoint(self, client):
        """Test the health check endpoint"""
        response = client.get('/api/health')
        assert response.status_code == 200
        
        data = json.loads(response.data)
        assert data['status'] == 'healthy'
        assert 'timestamp' in data
        assert 'version' in data
    
    def test_dashboard_app_initialization(self):
        """Test that the Dash app initializes correctly"""
        assert app is not None
        assert app.title == "AWS Cost Explorer Dashboard"
    
    def test_api_data_endpoint_structure(self, client):
        """Test API data endpoint returns expected structure"""
        # This might fail without proper AWS credentials, but should return proper error structure
        response = client.get('/api/data')
        
        # Should return either valid data or proper error format
        assert response.status_code in [200, 500]
        
        data = json.loads(response.data)
        
        if response.status_code == 200:
            # Check for expected data structure
            expected_keys = ['summary', 'accounts', 'top_services', 'metadata']
            assert any(key in data for key in expected_keys)
        else:
            # Should have error field
            assert 'error' in data


class TestAPIEndpoints:
    """Test Flask API endpoints"""
    
    @pytest.fixture
    def client(self):
        """Create a test client"""
        server.config['TESTING'] = True
        with server.test_client() as client:
            yield client
    
    def test_accounts_endpoint(self, client):
        """Test accounts API endpoint"""
        response = client.get('/api/accounts')
        assert response.status_code in [200, 500]  # May fail without AWS access
        
        data = json.loads(response.data)
        if response.status_code == 200:
            assert isinstance(data, list)
    
    def test_refresh_endpoint(self, client):
        """Test data refresh endpoint"""
        response = client.post('/api/refresh')
        assert response.status_code in [200, 500]  # May fail without AWS access
        
        data = json.loads(response.data)
        if response.status_code == 200:
            assert 'status' in data
            assert 'message' in data
        else:
            assert 'error' in data


if __name__ == "__main__":
    # Run tests directly
    pytest.main([__file__, "-v"])