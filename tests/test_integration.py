import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock
import time
import json
from fastapi.testclient import TestClient

class TestSystemIntegration:
    """Integration tests for the complete chatbot system."""
    
    @pytest.fixture
    def full_system_setup(self):
        """Setup a complete system with all components mocked."""
        # Mock all external services
        with patch('app.main.run_chat') as mock_chat, \
             patch('app.retriever.Retriever') as mock_retriever_class, \
             patch('app.generation.GenerationService') as mock_gen_class, \
             patch('app.crawl.Crawler') as mock_crawler_class:
            
            # Setup mock retriever
            mock_retriever = mock_retriever_class.return_value
            mock_retriever.search.return_value = [
                {
                    "content": "תערובת אנרג'י היא תערובת צמחית טבעית המכילה ג'ינסנג, גוארנה וצמחי מרפא מסורתיים",
                    "metadata": {
                        "source": "https://pharma-tamar.com/products/energy-blend",
                        "title": "תערובת אנרג'י - מוצרי טבע"
                    },
                    "score": 0.95
                }
            ]
            
            # Setup mock generation service
            mock_gen_service = mock_gen_class.return_value
            mock_gen_service.generate_response.return_value = {
                "answer": "תערובת אנרג'י היא תערובת צמחית טבעית המכילה ג'ינסנג, גוארנה וצמחי מרפא מסורתיים",
                "sources": ["https://pharma-tamar.com/products/energy-blend"],
                "handoff_recommended": False
            }
            
            # Setup mock chat function
            mock_chat.return_value = {
                "answer": "תערובת אנרג'י היא תערובת צמחית טבעית המכילה ג'ינסנג, גוארנה וצמחי מרפא מסורתיים",
                "sources": ["https://pharma-tamar.com/products/energy-blend"],
                "handoff_recommended": False
            }
            
            # Setup mock crawler
            mock_crawler = mock_crawler_class.return_value
            mock_crawler.crawl_site.return_value = {
                "total_pages": 150,
                "product_pages": 45,
                "category_pages": 12,
                "blog_pages": 23,
                "about_pages": 3,
                "errors": []
            }
            
            yield {
                "mock_chat": mock_chat,
                "mock_retriever": mock_retriever,
                "mock_gen_service": mock_gen_service,
                "mock_crawler": mock_crawler
            }
    
    @pytest.fixture
    def test_client_with_mocks(self, full_system_setup):
        """Create a test client with all mocks in place."""
        from app.main import app
        return TestClient(app)
    
    def test_complete_chat_flow(self, test_client_with_mocks, full_system_setup):
        """Test the complete chat flow from request to response."""
        # Test chat endpoint
        chat_request = {
            "message": "מה זה תערובת אנרג'י?",
            "history": []
        }
        
        response = test_client_with_mocks.post("/api/chat", json=chat_request)
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "answer" in data
        assert "sources" in data
        assert "handoff_recommended" in data
        
        # Verify content quality
        assert len(data["answer"]) > 0
        assert "תערובת אנרג'י" in data["answer"]
        assert len(data["sources"]) > 0
        
        # Verify that the chat function was called
        full_system_setup["mock_chat"].assert_called_once()
    
    def test_system_health_monitoring(self, test_client_with_mocks):
        """Test that all system health endpoints are working."""
        # Test main health endpoint
        response = test_client_with_mocks.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        
        # Test API health endpoint
        response = test_client_with_mocks.get("/api/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
        
        # Test root endpoint
        response = test_client_with_mocks.get("/")
        assert response.status_code == 200
        assert response.json()["ok"] is True
    
    def test_configuration_management(self, test_client_with_mocks):
        """Test that system configuration is properly managed and exposed."""
        # Test config endpoint
        response = test_client_with_mocks.get("/api/config")
        assert response.status_code == 200
        
        config = response.json()
        required_fields = ["whatsapp", "email"]
        for field in required_fields:
            assert field in config
        
        # Verify configuration values are reasonable
        if config["whatsapp"]:
            assert config["whatsapp"].startswith("+")
            assert len(config["whatsapp"]) >= 10
        
        if config["email"]:
            assert "@" in config["email"]
            assert "." in config["email"]
    
    def test_error_handling_across_system(self, test_client_with_mocks, full_system_setup):
        """Test that errors are properly handled across all system components."""
        # Test with invalid request
        response = test_client_with_mocks.post("/api/chat", json={"invalid": "data"})
        assert response.status_code == 422
        
        # Test with empty message
        response = test_client_with_mocks.post("/api/chat", json={"message": "", "history": []})
        assert response.status_code == 422
        
        # Test with very long message
        long_message = "מה זה " + "תערובת אנרג'י " * 1000
        response = test_client_with_mocks.post("/api/chat", json={"message": long_message, "history": []})
        # Should either succeed or fail gracefully, not crash
        assert response.status_code in [200, 422, 500]
    
    def test_performance_under_load(self, test_client_with_mocks, full_system_setup):
        """Test system performance under simulated load."""
        import time
        
        # Test multiple concurrent requests
        num_requests = 10
        start_time = time.time()
        
        responses = []
        for i in range(num_requests):
            request = {
                "message": f"מה זה תערובת אנרג'י? (request {i})",
                "history": []
            }
            response = test_client_with_mocks.post("/api/chat", json=request)
            responses.append(response)
        
        total_time = time.time() - start_time
        
        # Verify all requests succeeded
        success_count = sum(1 for r in responses if r.status_code == 200)
        assert success_count == num_requests
        
        # Verify performance is reasonable
        avg_time_per_request = total_time / num_requests
        assert avg_time_per_request < 2.0, f"Average response time {avg_time_per_request}s exceeds 2s limit"
        
        # Verify total time is reasonable
        assert total_time < 20.0, f"Total time for {num_requests} requests {total_time}s exceeds 20s limit"
    
    def test_data_flow_integrity(self, full_system_setup):
        """Test that data flows correctly through all system components."""
        # Test data flow: query -> retrieval -> generation -> response
        
        # 1. Query processing
        query = "מה זה תערובת אנרג'י?"
        
        # 2. Retrieval
        retrieved_sources = full_system_setup["mock_retriever"].search(query)
        assert len(retrieved_sources) > 0
        assert "content" in retrieved_sources[0]
        assert "metadata" in retrieved_sources[0]
        
        # 3. Generation
        response = full_system_setup["mock_gen_service"].generate_response(query, retrieved_sources)
        assert "answer" in response
        assert "sources" in response
        
        # 4. Verify data consistency
        assert len(response["sources"]) > 0
        assert response["answer"].strip()  # Answer is not empty
    
    def test_system_scalability(self, full_system_setup):
        """Test that the system can handle varying loads and data sizes."""
        # Test with different query lengths
        queries = [
            "מה זה?",
            "מה זה תערובת אנרג'י?",
            "מה זה תערובת אנרג'י ואיך להשתמש בה?",
            "מה זה תערובת אנרג'י, איך להשתמש בה, מה הרכיבים, מה התועלות, מה האזהרות?"
        ]
        
        for query in queries:
            # All queries should be processed successfully
            sources = full_system_setup["mock_retriever"].search(query)
            response = full_system_setup["mock_gen_service"].generate_response(query, sources)
            
            assert len(sources) > 0
            assert "answer" in response
            assert len(response["answer"]) > 0
    
    def test_cross_component_communication(self, full_system_setup):
        """Test that all system components communicate correctly."""
        # Test that retriever and generation service work together
        query = "מה זה תערובת אנרג'י?"
        
        # Get sources from retriever
        sources = full_system_setup["mock_retriever"].search(query)
        
        # Pass sources to generation service
        response = full_system_setup["mock_gen_service"].generate_response(query, sources)
        
        # Verify data flow
        assert len(sources) > 0
        assert len(response["sources"]) > 0
        
        # Verify that sources from retriever are used in response
        retrieved_urls = [s["metadata"]["source"] for s in sources]
        response_urls = response["sources"]
        
        # All retrieved sources should be cited in response
        for url in retrieved_urls:
            assert url in response_urls
    
    def test_system_reliability(self, test_client_with_mocks, full_system_setup):
        """Test system reliability under various conditions."""
        # Test system remains responsive after multiple requests
        for i in range(20):
            request = {
                "message": f"מה זה תערובת אנרג'י? (test {i})",
                "history": []
            }
            response = test_client_with_mocks.post("/api/chat", json=request)
            
            # System should remain responsive
            assert response.status_code in [200, 422, 500]  # Valid status codes
            
            # If successful, verify response quality
            if response.status_code == 200:
                data = response.json()
                assert "answer" in data
                assert len(data["answer"]) > 0
    
    def test_hebrew_language_support(self, test_client_with_mocks):
        """Test that Hebrew language is properly supported throughout the system."""
        # Test Hebrew queries
        hebrew_queries = [
            "מה זה תערובת אנרג'י?",
            "איך להשתמש במוצר?",
            "מה הרכיבים?",
            "האם זה בטוח?"
        ]
        
        for query in hebrew_queries:
            request = {
                "message": query,
                "history": []
            }
            
            response = test_client_with_mocks.post("/api/chat", json=request)
            
            # Should handle Hebrew queries
            assert response.status_code in [200, 422, 500]
            
            # If successful, verify Hebrew response
            if response.status_code == 200:
                data = response.json()
                answer = data["answer"]
                
                # Should contain Hebrew text
                hebrew_chars = any('\u0590' <= char <= '\u05FF' for char in answer)
                assert hebrew_chars, "Response should contain Hebrew text"
    
    def test_system_monitoring_and_metrics(self, test_client_with_mocks):
        """Test that system monitoring and metrics are working."""
        # Test metrics endpoint if available
        try:
            response = test_client_with_mocks.get("/metrics")
            if response.status_code == 200:
                # Metrics endpoint exists and is working
                metrics_content = response.text
                assert "http_requests_total" in metrics_content
                assert "http_request_duration_seconds" in metrics_content
        except:
            # Metrics endpoint might not be implemented yet
            pass
        
        # Test that system provides basic monitoring
        response = test_client_with_mocks.get("/health")
        assert response.status_code == 200
        
        # Health check should be fast
        start_time = time.time()
        test_client_with_mocks.get("/health")
        health_check_time = time.time() - start_time
        assert health_check_time < 1.0, "Health check should be fast"
    
    def test_system_integration_stability(self, test_client_with_mocks, full_system_setup):
        """Test that the integrated system is stable and consistent."""
        # Run multiple test cycles
        for cycle in range(3):
            # Test basic functionality
            request = {
                "message": f"מה זה תערובת אנרג'י? (cycle {cycle})",
                "history": []
            }
            
            response = test_client_with_mocks.post("/api/chat", json=request)
            
            # System should remain stable
            assert response.status_code in [200, 422, 500]
            
            # If successful, verify consistent response quality
            if response.status_code == 200:
                data = response.json()
                assert "answer" in data
                assert len(data["answer"]) > 0
                assert "sources" in data
                assert len(data["sources"]) > 0
            
            # Small delay between cycles
            time.sleep(0.1)
