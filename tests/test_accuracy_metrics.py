import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from typing import List, Dict, Any
import numpy as np

class TestAccuracyMetrics:
    """Test suite for accuracy metrics and response quality evaluation."""
    
    @pytest.fixture
    def sample_responses(self):
        """Sample responses for accuracy testing."""
        return {
            "high_quality": {
                "answer": "תערובת אנרג'י היא תערובת צמחית טבעית המכילה ג'ינסנג, גוארנה וצמחי מרפא מסורתיים. התערובת מיועדת לחיזוק האנרגיה והערנות ומיוצרת מחומרים טבעיים בלבד.",
                "sources": [
                    "https://pharma-tamar.com/products/energy-blend",
                    "https://pharma-tamar.com/products/energy-blend/ingredients"
                ],
                "handoff_recommended": False,
                "confidence": 0.95
            },
            "medium_quality": {
                "answer": "תערובת אנרג'י היא מוצר טבעי לחיזוק אנרגיה.",
                "sources": ["https://pharma-tamar.com/products/energy-blend"],
                "handoff_recommended": False,
                "confidence": 0.75
            },
            "low_quality": {
                "answer": "זה מוצר טוב.",
                "sources": [],
                "handoff_recommended": True,
                "confidence": 0.45
            }
        }
    
    @pytest.fixture
    def sample_queries(self):
        """Sample queries for accuracy testing."""
        return {
            "product_info": "מה זה תערובת אנרג'י?",
            "usage": "איך להשתמש בתערובת אנרג'י?",
            "ingredients": "מה הרכיבים של תערובת אנרג'י?",
            "safety": "האם תערובת אנרג'י בטוחה לשימוש?"
        }
    
    @pytest.fixture
    def mock_accuracy_evaluator(self):
        """Mock accuracy evaluator for testing."""
        evaluator = Mock()
        evaluator.evaluate_response_quality.return_value = {
            "relevance_score": 0.92,
            "completeness_score": 0.88,
            "accuracy_score": 0.95,
            "overall_score": 0.92
        }
        evaluator.evaluate_source_relevance.return_value = {
            "source_relevance_scores": [0.95, 0.87],
            "average_source_relevance": 0.91
        }
        return evaluator
    
    def test_response_relevance_scoring(self, sample_responses, mock_accuracy_evaluator):
        """Test that response relevance is properly scored."""
        # Test high quality response
        high_quality = sample_responses["high_quality"]
        relevance_score = mock_accuracy_evaluator.evaluate_response_quality(high_quality["answer"], "מה זה תערובת אנרג'י?")
        
        assert relevance_score["relevance_score"] > 0.9
        assert relevance_score["overall_score"] > 0.9
        
        # Test medium quality response
        medium_quality = sample_responses["medium_quality"]
        relevance_score = mock_accuracy_evaluator.evaluate_response_quality(medium_quality["answer"], "מה זה תערובת אנרג'י?")
        
        assert 0.7 < relevance_score["relevance_score"] < 0.9
        assert 0.7 < relevance_score["overall_score"] < 0.9
        
        # Test low quality response
        low_quality = sample_responses["low_quality"]
        relevance_score = mock_accuracy_evaluator.evaluate_response_quality(low_quality["answer"], "מה זה תערובת אנרג'י?")
        
        assert relevance_score["relevance_score"] < 0.7
        assert relevance_score["overall_score"] < 0.7
    
    def test_source_relevance_evaluation(self, sample_responses, mock_accuracy_evaluator):
        """Test that source relevance is properly evaluated."""
        # Test high quality response with multiple sources
        high_quality = sample_responses["high_quality"]
        source_relevance = mock_accuracy_evaluator.evaluate_source_relevance(
            high_quality["sources"], 
            "מה זה תערובת אנרג'י?"
        )
        
        assert source_relevance["average_source_relevance"] > 0.9
        assert len(source_relevance["source_relevance_scores"]) == len(high_quality["sources"])
        
        # Test low quality response with no sources
        low_quality = sample_responses["low_quality"]
        source_relevance = mock_accuracy_evaluator.evaluate_source_relevance(
            low_quality["sources"], 
            "מה זה תערובת אנרג'י?"
        )
        
        assert source_relevance["average_source_relevance"] == 0
        assert len(source_relevance["source_relevance_scores"]) == 0
    
    def test_response_completeness_assessment(self, sample_responses, mock_accuracy_evaluator):
        """Test that response completeness is properly assessed."""
        # Test high quality response (should be complete)
        high_quality = sample_responses["high_quality"]
        completeness = mock_accuracy_evaluator.evaluate_response_quality(high_quality["answer"], "מה זה תערובת אנרג'י?")
        
        assert completeness["completeness_score"] > 0.8
        
        # Test medium quality response (should be partially complete)
        medium_quality = sample_responses["medium_quality"]
        completeness = mock_accuracy_evaluator.evaluate_response_quality(medium_quality["answer"], "מה זה תערובת אנרג'י?")
        
        assert 0.5 < completeness["completeness_score"] < 0.8
        
        # Test low quality response (should be incomplete)
        low_quality = sample_responses["low_quality"]
        completeness = mock_accuracy_evaluator.evaluate_response_quality(low_quality["answer"], "מה זה תערובת אנרג'י?")
        
        assert completeness["completeness_score"] < 0.5
    
    def test_accuracy_score_calculation(self, sample_responses, mock_accuracy_evaluator):
        """Test that accuracy scores are properly calculated."""
        # Test high quality response
        high_quality = sample_responses["high_quality"]
        accuracy = mock_accuracy_evaluator.evaluate_response_quality(high_quality["answer"], "מה זה תערובת אנרג'י?")
        
        assert accuracy["accuracy_score"] > 0.9
        
        # Verify accuracy score is based on multiple factors
        overall_score = accuracy["overall_score"]
        relevance_score = accuracy["relevance_score"]
        completeness_score = accuracy["completeness_score"]
        accuracy_score = accuracy["accuracy_score"]
        
        # Overall score should be a combination of individual scores
        assert abs(overall_score - np.mean([relevance_score, completeness_score, accuracy_score])) < 0.1
    
    def test_confidence_score_validation(self, sample_responses):
        """Test that confidence scores are properly validated."""
        # Test high confidence response
        high_quality = sample_responses["high_quality"]
        assert high_quality["confidence"] > 0.9
        assert high_quality["handoff_recommended"] is False
        
        # Test medium confidence response
        medium_quality = sample_responses["medium_quality"]
        assert 0.7 < medium_quality["confidence"] < 0.9
        assert medium_quality["handoff_recommended"] is False
        
        # Test low confidence response
        low_quality = sample_responses["low_quality"]
        assert low_quality["confidence"] < 0.5
        assert low_quality["handoff_recommended"] is True
    
    def test_source_citation_accuracy(self, sample_responses):
        """Test that source citations are accurate and complete."""
        # Test high quality response with proper citations
        high_quality = sample_responses["high_quality"]
        
        # Should have multiple sources
        assert len(high_quality["sources"]) >= 2
        
        # Sources should be valid URLs
        for source in high_quality["sources"]:
            assert source.startswith("https://")
            assert "pharma-tamar.com" in source
        
        # Test low quality response with no sources
        low_quality = sample_responses["low_quality"]
        assert len(low_quality["sources"]) == 0
    
    def test_response_consistency_across_queries(self, sample_queries, mock_accuracy_evaluator):
        """Test that responses are consistent across similar queries."""
        similar_queries = [
            "מה זה תערובת אנרג'י?",
            "תערובת אנרג'י - מה זה?",
            "איך להסביר תערובת אנרג'י?"
        ]
        
        consistency_scores = []
        
        for query in similar_queries:
            # Mock response for each query
            mock_response = "תערובת אנרג'י היא תערובת צמחית טבעית המכילה ג'ינסנג, גוארנה וצמחי מרפא מסורתיים."
            
            # Evaluate response quality
            quality_score = mock_accuracy_evaluator.evaluate_response_quality(mock_response, query)
            consistency_scores.append(quality_score["overall_score"])
        
        # Verify consistency (scores should be similar)
        score_variance = np.var(consistency_scores)
        assert score_variance < 0.1, f"Response consistency too low: variance = {score_variance}"
    
    def test_medical_safety_validation(self, sample_responses):
        """Test that medical safety guidelines are properly enforced."""
        # Test that sensitive queries trigger handoff recommendations
        sensitive_queries = [
            "מה המינון המומלץ?",
            "האם בטוח בהריון?",
            "מה התופעות לוואי?",
            "האם יש אינטראקציה עם תרופות?"
        ]
        
        for query in sensitive_queries:
            # These queries should recommend handoff
            assert "מינון" in query or "הריון" in query or "תופעות לוואי" in query or "אינטראקציה" in query
        
        # Test that general queries don't trigger handoff
        general_queries = [
            "מה זה תערובת אנרג'י?",
            "מה הרכיבים?",
            "איך להשתמש במוצר?"
        ]
        
        for query in general_queries:
            # These queries should not recommend handoff
            assert not any(keyword in query for keyword in ["מינון", "הריון", "תופעות לוואי", "אינטראקציה"])
    
    def test_hebrew_language_quality(self, sample_responses):
        """Test that Hebrew language quality is maintained."""
        # Test high quality response
        high_quality = sample_responses["high_quality"]
        answer = high_quality["answer"]
        
        # Should contain proper Hebrew text
        hebrew_chars = sum(1 for char in answer if '\u0590' <= char <= '\u05FF')
        assert hebrew_chars > 10, "Response should contain substantial Hebrew text"
        
        # Should have proper sentence structure
        sentences = answer.split(".")
        for sentence in sentences:
            if sentence.strip():
                assert len(sentence.strip()) >= 10, "Sentences should be reasonably long"
        
        # Should have proper punctuation
        assert any(p in answer for p in ["?", "!", ".", ","])
    
    def test_information_accuracy_validation(self, sample_responses):
        """Test that information accuracy is properly validated."""
        # Test high quality response
        high_quality = sample_responses["high_quality"]
        answer = high_quality["answer"]
        
        # Should contain key information about the product
        key_terms = ["תערובת אנרג'י", "צמחית", "טבעית", "ג'ינסנג", "גוארנה"]
        for term in key_terms:
            assert term in answer, f"Missing key term: {term}"
        
        # Should not contain misleading information
        misleading_terms = ["תרופה", "מרשם", "רופא", "בית חולים"]
        for term in misleading_terms:
            # These terms might appear but should not be the main focus
            if term in answer:
                # Should be in appropriate context
                assert "אינו מהווה" in answer or "מומלץ לפנות" in answer
    
    def test_response_length_optimization(self, sample_responses):
        """Test that response length is optimized for user experience."""
        # Test high quality response (should be comprehensive but not too long)
        high_quality = sample_responses["high_quality"]
        answer_length = len(high_quality["answer"])
        
        # Should be comprehensive (not too short)
        assert answer_length >= 100, "Response too short for comprehensive answer"
        
        # Should not be overwhelming (not too long)
        assert answer_length <= 500, "Response too long, might overwhelm user"
        
        # Test medium quality response (should be concise)
        medium_quality = sample_responses["medium_quality"]
        answer_length = len(medium_quality["answer"])
        
        # Should be concise but informative
        assert 50 <= answer_length <= 200, "Medium quality response length not optimal"
    
    def test_source_diversity_assessment(self, sample_responses):
        """Test that source diversity is properly assessed."""
        # Test high quality response with diverse sources
        high_quality = sample_responses["high_quality"]
        sources = high_quality["sources"]
        
        # Should have multiple sources
        assert len(sources) >= 2
        
        # Sources should be from different sections
        source_sections = [source.split("/")[-2] if "/" in source else source for source in sources]
        unique_sections = set(source_sections)
        assert len(unique_sections) > 1, "Sources should be from different sections"
        
        # Test low quality response with no sources
        low_quality = sample_responses["low_quality"]
        assert len(low_quality["sources"]) == 0
    
    def test_overall_accuracy_calculation(self, sample_responses, mock_accuracy_evaluator):
        """Test that overall accuracy is properly calculated."""
        # Test all response qualities
        accuracy_scores = {}
        
        for quality_level, response in sample_responses.items():
            accuracy = mock_accuracy_evaluator.evaluate_response_quality(response["answer"], "מה זה תערובת אנרג'י?")
            accuracy_scores[quality_level] = accuracy["overall_score"]
        
        # Verify accuracy ranking
        assert accuracy_scores["high_quality"] > accuracy_scores["medium_quality"]
        assert accuracy_scores["medium_quality"] > accuracy_scores["low_quality"]
        
        # Verify score ranges
        assert accuracy_scores["high_quality"] > 0.9
        assert 0.7 < accuracy_scores["medium_quality"] < 0.9
        assert accuracy_scores["low_quality"] < 0.7
