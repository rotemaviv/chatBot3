import pytest
import asyncio
import os
import sys
from pathlib import Path
from unittest.mock import Mock, patch
import tempfile
import shutil

# Add the app directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "app"))

from fastapi.testclient import TestClient
from app.main import app, api
from app.retriever import Retriever
from app.generation import GenerationService
from app.crawl import Crawler
from app.ingest import Ingestor

@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def test_client():
    """Create a test client for the FastAPI application."""
    return TestClient(app)

@pytest.fixture
def api_client():
    """Create a test client for the API sub-application."""
    return TestClient(api)

@pytest.fixture
def mock_env_vars():
    """Mock environment variables for testing."""
    with patch.dict(os.environ, {
        "OPENAI_API_KEY": "test-key-12345",
        "CORS_ORIGINS": "*",
        "API_BEARER_TOKEN": "",
        "AGENT_WHATSAPP": "+972501234567",
        "AGENT_EMAIL": "support@pharma-tamar.com"
    }):
        yield

@pytest.fixture
def temp_data_dir():
    """Create a temporary directory for test data."""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)

@pytest.fixture
def mock_retriever():
    """Mock retriever for testing."""
    retriever = Mock(spec=Retriever)
    retriever.search.return_value = [
        {
            "content": "תערובת אנרג'י היא תערובת צמחית טבעית המכילה צמחי מרפא מסורתיים",
            "metadata": {
                "source": "https://pharma-tamar.com/products/energy-blend",
                "title": "תערובת אנרג'י - מוצרי טבע"
            }
        }
    ]
    return retriever

@pytest.fixture
def mock_generation_service():
    """Mock generation service for testing."""
    service = Mock(spec=GenerationService)
    service.generate_response.return_value = {
        "answer": "תערובת אנרג'י היא תערובת צמחית טבעית המכילה צמחי מרפא מסורתיים",
        "sources": ["https://pharma-tamar.com/products/energy-blend"],
        "handoff_recommended": False
    }
    return service

@pytest.fixture
def sample_chat_requests():
    """Sample chat requests for testing different intents."""
    return {
        "product_info": {
            "message": "מה זה תערובת אנרג'י?",
            "history": []
        },
        "sensitive": {
            "message": "מה המינון המומלץ לתערובת אנרג'י?",
            "history": []
        },
        "order_status": {
            "message": "מה הסטטוס של הזמנה מספר 12345?",
            "history": []
        },
        "smalltalk": {
            "message": "שלום, מה נשמע?",
            "history": []
        },
        "general": {
            "message": "תוכל לספר לי על החברה?",
            "history": []
        }
    }

@pytest.fixture
def sample_hebrew_texts():
    """Sample Hebrew texts for testing RTL rendering and accuracy."""
    return {
        "product_name": "תערובת אנרג'י טבעית",
        "company_info": "פארמה תמר - מוצרי טבע איכותיים",
        "medical_disclaimer": "המידע אינו מהווה ייעוץ רפואי",
        "handoff_message": "לשאלות מורכבות, מומלץ לפנות לנציג"
    }

@pytest.fixture
def test_metrics():
    """Test metrics for monitoring system performance."""
    return {
        "response_time": 0.5,
        "retrieval_accuracy": 0.85,
        "generation_quality": 0.9,
        "user_satisfaction": 0.8
    }
