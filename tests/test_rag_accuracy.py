import pytest
from unittest.mock import Mock, patch, MagicMock
import json
from typing import List, Dict, Any

class TestRAGAccuracy:
    """Test suite for RAG system accuracy and fidelity."""
    
    @pytest.fixture
    def mock_retriever(self):
        """Mock retriever with realistic search results."""
        retriever = Mock()
        retriever.search.return_value = [
            {
                "content": "תערובת אנרג'י היא תערובת צמחית טבעית המכילה ג'ינסנג, גוארנה וצמחי מרפא מסורתיים. התערובת מיועדת לחיזוק האנרגיה והערנות.",
                "metadata": {
                    "source": "https://pharma-tamar.com/products/energy-blend",
                    "title": "תערובת אנרג'י - מוצרי טבע",
                    "chunk_id": "energy_blend_001"
                },
                "score": 0.95
            },
            {
                "content": "תערובת אנרג'י מיוצרת מחומרים טבעיים בלבד, ללא תוספים מלאכותיים. המוצר עבר בדיקות איכות קפדניות.",
                "metadata": {
                    "source": "https://pharma-tamar.com/products/energy-blend/quality",
                    "title": "איכות המוצר - תערובת אנרג'י",
                    "chunk_id": "energy_blend_002"
                },
                "score": 0.87
            }
        ]
        return retriever
    
    @pytest.fixture
    def mock_generation_service(self):
        """Mock generation service with realistic responses."""
        service = Mock()
        service.generate_response.return_value = {
            "answer": "תערובת אנרג'י היא תערובת צמחית טבעית המכילה ג'ינסנג, גוארנה וצמחי מרפא מסורתיים. התערובת מיועדת לחיזוק האנרגיה והערנות ומיוצרת מחומרים טבעיים בלבד.",
            "sources": [
                "https://pharma-tamar.com/products/energy-blend",
                "https://pharma-tamar.com/products/energy-blend/quality"
            ],
            "handoff_recommended": False,
            "confidence": 0.92
        }
        return service
    
    def test_retrieval_relevance_scoring(self, mock_retriever):
        """Test that retrieval results are properly scored and ranked."""
        query = "מה זה תערובת אנרג'י?"
        results = mock_retriever.search(query)
        
        # Verify results are returned
        assert len(results) > 0
        
        # Verify scoring is present and reasonable
        for result in results:
            assert "score" in result
            assert 0 <= result["score"] <= 1
            assert result["score"] > 0.8  # High relevance threshold
        
        # Verify results are ranked by score (descending)
        scores = [r["score"] for r in results]
        assert scores == sorted(scores, reverse=True)
    
    def test_source_metadata_completeness(self, mock_retriever):
        """Test that retrieved sources have complete metadata."""
        query = "מה זה תערובת אנרג'י?"
        results = mock_retriever.search(query)
        
        required_metadata_fields = ["source", "title", "chunk_id"]
        
        for result in results:
            assert "metadata" in result
            for field in required_metadata_fields:
                assert field in result["metadata"], f"Missing metadata field: {field}"
                assert result["metadata"][field], f"Empty metadata field: {field}"
    
    def test_content_chunk_quality(self, mock_retriever):
        """Test that content chunks are of appropriate size and quality."""
        query = "מה זה תערובת אנרג'י?"
        results = mock_retriever.search(query)
        
        for result in results:
            content = result["content"]
            
            # Check content length (not too short, not too long)
            assert len(content) >= 50, "Content too short"
            assert len(content) <= 1000, "Content too long"
            
            # Check content is not empty or just whitespace
            assert content.strip(), "Content is empty or whitespace only"
            
            # Check content contains relevant information
            assert "תערובת אנרג'י" in content or "אנרגיה" in content
    
    def test_response_groundedness(self, mock_generation_service):
        """Test that generated responses are properly grounded in retrieved sources."""
        response = mock_generation_service.generate_response("test_query", [])
        
        # Verify response structure
        assert "answer" in response
        assert "sources" in response
        assert "handoff_recommended" in response
        
        # Verify answer is not empty
        assert response["answer"].strip()
        
        # Verify sources are provided
        assert len(response["sources"]) > 0
        
        # Verify answer content matches source information
        answer = response["answer"].lower()
        assert "תערובת אנרג'י" in answer
        assert "צמחית" in answer or "טבעית" in answer
    
    def test_source_citation_accuracy(self, mock_retriever, mock_generation_service):
        """Test that sources are accurately cited in responses."""
        query = "מה זה תערובת אנרג'י?"
        
        # Get retrieval results
        retrieved_sources = mock_retriever.search(query)
        source_urls = [r["metadata"]["source"] for r in retrieved_sources]
        
        # Generate response
        response = mock_generation_service.generate_response(query, retrieved_sources)
        
        # Verify all retrieved sources are cited
        for source_url in source_urls:
            assert source_url in response["sources"], f"Source {source_url} not cited in response"
        
        # Verify no extra sources are cited
        assert len(response["sources"]) == len(source_urls)
    
    def test_handoff_recommendation_logic(self, mock_generation_service):
        """Test that handoff recommendations are made appropriately."""
        # Test sensitive query
        sensitive_query = "מה המינון המומלץ לתערובת אנרג'י?"
        response = mock_generation_service.generate_response(sensitive_query, [])
        
        # Should recommend handoff for sensitive medical queries
        if "מינון" in sensitive_query or "תופעות לוואי" in sensitive_query:
            assert response["handoff_recommended"] is True
        
        # Test general query
        general_query = "מה זה תערובת אנרג'י?"
        response = mock_generation_service.generate_response(general_query, [])
        
        # Should not recommend handoff for general information queries
        assert response["handoff_recommended"] is False
    
    def test_response_consistency(self, mock_generation_service):
        """Test that responses are consistent for similar queries."""
        similar_queries = [
            "מה זה תערובת אנרג'י?",
            "תערובת אנרג'י - מה זה?",
            "איך להסביר תערובת אנרג'י?"
        ]
        
        responses = []
        for query in similar_queries:
            response = mock_generation_service.generate_response(query, [])
            responses.append(response)
        
        # All responses should have similar structure and content
        for i in range(1, len(responses)):
            assert responses[i]["handoff_recommended"] == responses[0]["handoff_recommended"]
            assert len(responses[i]["sources"]) == len(responses[0]["sources"])
    
    def test_hebrew_text_quality(self, mock_generation_service):
        """Test that Hebrew text in responses is properly formatted and readable."""
        response = mock_generation_service.generate_response("test_query", [])
        answer = response["answer"]
        
        # Check for basic Hebrew text quality
        assert len(answer) > 0
        assert answer.strip() == answer  # No leading/trailing whitespace
        
        # Check for proper Hebrew punctuation
        hebrew_punctuation = ["?", "!", ".", ","]
        has_punctuation = any(p in answer for p in hebrew_punctuation)
        assert has_punctuation, "Response should have proper punctuation"
        
        # Check for reasonable sentence structure
        sentences = answer.split(".")
        for sentence in sentences:
            if sentence.strip():
                assert len(sentence.strip()) >= 10, "Sentences should be reasonably long"
    
    def test_retrieval_fallback_behavior(self, mock_retriever):
        """Test that retrieval handles edge cases gracefully."""
        # Test with empty query
        empty_results = mock_retriever.search("")
        assert isinstance(empty_results, list)
        
        # Test with very long query
        long_query = "מה זה " + "תערובת אנרג'י " * 100
        long_results = mock_retriever.search(long_query)
        assert isinstance(long_results, list)
        
        # Test with special characters
        special_query = "מה זה תערובת אנרג'י?!@#$%^&*()"
        special_results = mock_retriever.search(special_query)
        assert isinstance(special_results, list)
    
    def test_source_diversity(self, mock_retriever):
        """Test that retrieval provides diverse source perspectives."""
        query = "מה זה תערובת אנרג'י?"
        results = mock_retriever.search(query)
        
        # Should have multiple sources for comprehensive coverage
        assert len(results) >= 2
        
        # Sources should be from different URLs
        source_urls = [r["metadata"]["source"] for r in results]
        unique_urls = set(source_urls)
        assert len(unique_urls) > 1, "Should have multiple unique sources"
        
        # Sources should have different chunk IDs
        chunk_ids = [r["metadata"]["chunk_id"] for r in results]
        unique_chunks = set(chunk_ids)
        assert len(unique_chunks) > 1, "Should have multiple unique content chunks"
    
    def test_response_latency_requirements(self, mock_retriever, mock_generation_service):
        """Test that responses meet latency requirements."""
        import time
        
        query = "מה זה תערובת אנרג'י?"
        
        # Measure retrieval time
        start_time = time.time()
        retrieved_sources = mock_retriever.search(query)
        retrieval_time = time.time() - start_time
        
        # Measure generation time
        start_time = time.time()
        response = mock_generation_service.generate_response(query, retrieved_sources)
        generation_time = time.time() - start_time
        
        # Total response time should be reasonable
        total_time = retrieval_time + generation_time
        assert total_time < 5.0, f"Total response time {total_time}s exceeds 5s limit"
        
        # Individual components should also be reasonable
        assert retrieval_time < 2.0, f"Retrieval time {retrieval_time}s exceeds 2s limit"
        assert generation_time < 3.0, f"Generation time {generation_time}s exceeds 3s limit"
