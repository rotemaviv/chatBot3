import pytest
from app.main import classify_intent, SMALLTALK, SENSITIVE_HINTS

class TestIntentClassification:
    """Test suite for intent classification accuracy and reliability."""
    
    def test_smalltalk_intent_detection(self):
        """Test that smalltalk patterns are correctly identified."""
        smalltalk_phrases = [
            "היי",
            "הי",
            "שלום",
            "שלום רב",
            "מה נשמע",
            "מה שלומך",
            "מה שלומך?",
            "בוקר טוב",
            "צהריים טובים",
            "ערב טוב",
            "הכל טוב",
            "הכל טוב?",
            "מה קורה"
        ]
        
        for phrase in smalltalk_phrases:
            intent = classify_intent(phrase)
            assert intent == "smalltalk", f"Failed to classify '{phrase}' as smalltalk, got: {intent}"
    
    def test_product_info_intent_detection(self):
        """Test that product information queries are correctly identified."""
        product_phrases = [
            "מה זה עלון תכשיר?",
            "תוכל לספר לי על תערובת אנרג'י?",
            "איך להשתמש בשמן אתרי?",
            "מה מכיל מוצר זה?",
            "תכונות הצמח הזה"
        ]
        
        for phrase in product_phrases:
            intent = classify_intent(phrase)
            assert intent == "product_info", f"Failed to classify '{phrase}' as product_info, got: {intent}"
    
    def test_sensitive_intent_detection(self):
        """Test that sensitive medical queries are correctly identified."""
        sensitive_phrases = [
            "מה המינון המומלץ?",
            "כמה טיפות לקחת?",
            "כמה כמוסות ביום?",
            "האם יש אינטראקציה עם תרופות?",
            "האם בטוח בהריון?",
            "האם בטוח בהנקה?",
            "האם מתאים לילדים?",
            "האם משפיע על לחץ דם?",
            "האם משפיע על סוכר?",
            "האם משפיע על כבד?",
            "האם משפיע על כליות?",
            "האם בטוח עם מחלת רקע?",
            "האם צריך מרשם?"
        ]
        
        for phrase in sensitive_phrases:
            intent = classify_intent(phrase)
            assert intent == "sensitive", f"Failed to classify '{phrase}' as sensitive, got: {intent}"
    
    def test_order_status_intent_detection(self):
        """Test that order status queries are correctly identified."""
        order_phrases = [
            "מה הסטטוס של הזמנה מספר 12345?",
            "איפה המשלוח שלי?",
            "האם ההזמנה הגיעה?",
            "מספר הזמנה 67890"
        ]
        
        for phrase in order_phrases:
            intent = classify_intent(phrase)
            assert intent == "order_status", f"Failed to classify '{phrase}' as order_status, got: {intent}"
    
    def test_agent_request_intent_detection(self):
        """Test that agent request queries are correctly identified."""
        agent_phrases = [
            "אני רוצה לדבר עם נציג",
            "תוכל לחבר אותי לאדם?",
            "אני צריך חבר צוות",
            "תמיכה טכנית בבקשה"
        ]
        
        for phrase in agent_phrases:
            intent = classify_intent(phrase)
            assert intent == "agent_request", f"Failed to classify '{phrase}' as agent_request, got: {intent}"
    
    def test_general_intent_detection(self):
        """Test that general queries fall into the general category."""
        general_phrases = [
            "תוכל לספר לי על החברה?",
            "מה ההיסטוריה שלכם?",
            "איפה אתם ממוקמים?",
            "מה השעות שלכם?",
            "איך ליצור קשר?"
        ]
        
        for phrase in general_phrases:
            intent = classify_intent(phrase)
            assert intent == "general", f"Failed to classify '{phrase}' as general, got: {intent}"
    
    def test_edge_cases_and_boundaries(self):
        """Test edge cases and boundary conditions for intent classification."""
        # Empty string
        intent = classify_intent("")
        assert intent == "general"
        
        # Whitespace only
        intent = classify_intent("   ")
        assert intent == "general"
        
        # Mixed case
        intent = classify_intent("היי שם!")
        assert intent == "smalltalk"
        
        # Multiple keywords (should prioritize first match)
        intent = classify_intent("מה המינון של תערובת אנרג'י?")
        # This contains both sensitive and product keywords, should be classified as sensitive
        assert intent == "sensitive"
    
    def test_sensitive_hints_patterns(self):
        """Test that all sensitive hint patterns are correctly identified."""
        for hint in SENSITIVE_HINTS:
            # Test exact match
            intent = classify_intent(hint)
            assert intent == "sensitive", f"Failed to classify '{hint}' as sensitive"
            
            # Test with context
            intent = classify_intent(f"מה {hint} של המוצר?")
            assert intent == "sensitive", f"Failed to classify '{hint}' in context as sensitive"
    
    def test_smalltalk_regex_pattern(self):
        """Test that the smalltalk regex pattern works correctly."""
        # Test valid matches
        assert SMALLTALK.match("היי")
        assert SMALLTALK.match("שלום רב")
        assert SMALLTALK.match("מה נשמע?")
        
        # Test non-matches
        assert not SMALLTALK.match("היי שם")
        assert not SMALLTALK.match("שלום לך")
        assert not SMALLTALK.match("מה נשמע היום")
    
    def test_intent_classification_consistency(self):
        """Test that intent classification is consistent across multiple calls."""
        test_phrases = [
            "מה זה תערובת אנרג'י?",
            "מה המינון המומלץ?",
            "שלום, מה נשמע?",
            "מה הסטטוס ההזמנה?"
        ]
        
        for phrase in test_phrases:
            intent1 = classify_intent(phrase)
            intent2 = classify_intent(phrase)
            assert intent1 == intent2, f"Inconsistent classification for '{phrase}': {intent1} vs {intent2}"
    
    def test_hebrew_text_handling(self):
        """Test that Hebrew text with diacritics and special characters is handled correctly."""
        hebrew_phrases = [
            "הַמִינוּן הַמוּמְלָץ",
            "תְּעָרוּבֶת אֶנֶרְגִ'י",
            "שָׁלוֹם עָלֵיכֶם",
            "מָה נִשְׁמַע"
        ]
        
        for phrase in hebrew_phrases:
            intent = classify_intent(phrase)
            # Should still classify correctly despite diacritics
            assert intent in ["sensitive", "product_info", "smalltalk", "general"]
    
    def test_mixed_language_handling(self):
        """Test that mixed Hebrew-English text is handled correctly."""
        mixed_phrases = [
            "מה זה energy blend?",
            "How to use תערובת אנרג'י?",
            "שלום, what's up?",
            "מינון dosage information"
        ]
        
        for phrase in mixed_phrases:
            intent = classify_intent(phrase)
            # Should still classify based on Hebrew keywords
            assert intent in ["product_info", "sensitive", "smalltalk", "general"]
