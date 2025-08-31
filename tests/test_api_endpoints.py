import pytest
import json
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock

class TestAPIEndpoints:
    """Test suite for API endpoints functionality and accuracy."""
    
    def test_health_endpoint(self, api_client):
        """Test health endpoint returns healthy status."""
        response = api_client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
    
    def test_config_endpoint(self, api_client, mock_env_vars):
        """Test config endpoint returns correct agent contact information."""
        response = api_client.get("/config")
        assert response.status_code == 200
        data = response.json()
        assert "whatsapp" in data
        assert "email" in data
        assert data["whatsapp"] == "+972501234567"
        assert data["email"] == "support@pharma-tamar.com"
    
    def test_api_root(self, api_client):
        """Test API root endpoint returns service information."""
        response = api_client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["ok"] is True
        assert data["service"] == "pharma-tamar-chatbot"
        assert "version" in data
    
    @patch('app.main.run_chat')
    def test_chat_endpoint_product_info(self, mock_run_chat, api_client, sample_chat_requests):
        """Test chat endpoint with product information request."""
        # Mock the chat function response
        mock_run_chat.return_value = {
            "answer": "תערובת אנרג'י היא תערובת צמחית טבעית המכילה צמחי מרפא מסורתיים",
            "sources": [
                {
                    "source": "https://pharma-tamar.com/products/energy-blend",
                    "title": "תערובת אנרג'י - מוצרי טבע"
                }
            ],
            "handoff_recommended": False
        }
        
        request_data = sample_chat_requests["product_info"]
        response = api_client.post("/chat", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert "sources" in data
        assert "handoff_recommended" in data
        assert len(data["sources"]) > 0
        assert "תערובת אנרג'י" in data["answer"]
        
        # Verify sources have required fields
        for source in data["sources"]:
            assert "source" in source
            assert "title" in source
    
    @patch('app.main.run_chat')
    def test_chat_endpoint_sensitive_query(self, mock_run_chat, api_client, sample_chat_requests):
        """Test chat endpoint with sensitive medical query triggers handoff recommendation."""
        mock_run_chat.return_value = {
            "answer": "לשאלות על מינון ותופעות לוואי, מומלץ לפנות לרופא או נציג",
            "sources": [],
            "handoff_recommended": True
        }
        
        request_data = sample_chat_requests["sensitive"]
        response = api_client.post("/chat", json=request_data)
        
        assert response.status_code == 200
        data = response.json()
        assert data["handoff_recommended"] is True
        assert "מינון" in request_data["message"] or "תופעות לוואי" in request_data["message"]
    
    @patch('app.main.run_chat')
    def test_chat_endpoint_with_history(self, mock_run_chat, api_client):
        """Test chat endpoint with conversation history context."""
        mock_run_chat.return_value = {
            "answer": "תבסס על השיחה הקודמת, תערובת אנרג'י מתאימה לך",
            "sources": [{"source": "https://pharma-tamar.com/products/energy-blend", "title": "תערובת אנרג'י"}],
            "handoff_recommended": False
        }
        
        request_data = {
            "message": "האם זה מתאים לי?",
            "history": ["מה זה תערובת אנרג'י?", "תערובת אנרג'י היא תערובת צמחית טבעית"]
        }
        
        response = api_client.post("/chat", json=request_data)
        assert response.status_code == 200
        
        # Verify that history was passed to the chat function
        mock_run_chat.assert_called_once()
        call_args = mock_run_chat.call_args
        assert "history" in call_args[1]
        assert len(call_args[1]["history"]) == 2
    
    def test_chat_endpoint_invalid_request(self, api_client):
        """Test chat endpoint with invalid request data."""
        # Missing message field
        response = api_client.post("/chat", json={"history": []})
        assert response.status_code == 422
        
        # Empty message
        response = api_client.post("/chat", json={"message": "", "history": []})
        assert response.status_code == 422
    
    @patch('app.main.run_chat')
    def test_chat_endpoint_error_handling(self, mock_run_chat, api_client):
        """Test chat endpoint handles errors gracefully."""
        # Mock an exception
        mock_run_chat.side_effect = Exception("Service temporarily unavailable")
        
        response = api_client.post("/chat", json={"message": "מה זה תערובת אנרג'י?", "history": []})
        assert response.status_code == 500
    
    def test_cors_headers(self, api_client):
        """Test CORS headers are properly set."""
        response = api_client.options("/chat", headers={"Origin": "https://pharma-tamar.com"})
        assert response.status_code == 200
        # CORS headers should be present
        assert "access-control-allow-origin" in response.headers
    
    def test_content_type_validation(self, api_client):
        """Test that content-type validation works correctly."""
        # Test with wrong content type
        response = api_client.post("/chat", data="not json", headers={"Content-Type": "text/plain"})
        assert response.status_code == 422
    
    @patch('app.main.run_chat')
    def test_chat_response_structure(self, mock_run_chat, api_client):
        """Test that chat response follows the expected schema structure."""
        mock_run_chat.return_value = {
            "answer": "תשובה לדוגמה",
            "sources": [{"source": "https://example.com", "title": "דוגמה"}],
            "handoff_recommended": False
        }
        
        response = api_client.post("/chat", json={"message": "שאלה לדוגמה", "history": []})
        assert response.status_code == 200
        
        data = response.json()
        required_fields = ["answer", "sources", "handoff_recommended"]
        for field in required_fields:
            assert field in data
        
        # Verify answer is not empty
        assert len(data["answer"]) > 0
        
        # Verify sources is a list
        assert isinstance(data["sources"], list)
        
        # Verify handoff_recommended is boolean
        assert isinstance(data["handoff_recommended"], bool)
