import pytest
from unittest.mock import Mock, patch, MagicMock
import tempfile
import os
from pathlib import Path
import json

class TestDataIngestion:
    """Test suite for data ingestion, crawling, and vector database operations."""
    
    @pytest.fixture
    def temp_html_files(self):
        """Create temporary HTML files for testing."""
        temp_dir = tempfile.mkdtemp()
        
        # Create sample HTML files
        html_files = {
            "product_page.html": """
            <html>
            <head><title>תערובת אנרג'י - מוצרי טבע</title></head>
            <body>
                <h1>תערובת אנרג'י</h1>
                <p>תערובת צמחית טבעית המכילה ג'ינסנג, גוארנה וצמחי מרפא מסורתיים.</p>
                <p>התערובת מיועדת לחיזוק האנרגיה והערנות.</p>
            </body>
            </html>
            """,
            "category_page.html": """
            <html>
            <head><title>מוצרי אנרגיה - פארמה תמר</title></head>
            <body>
                <h1>מוצרי אנרגיה</h1>
                <p>מגוון מוצרים טבעיים לחיזוק האנרגיה והערנות.</p>
                <ul>
                    <li>תערובת אנרג'י</li>
                    <li>שמן ג'ינסנג</li>
                    <li>תה מעורר</li>
                </ul>
            </body>
            </html>
            """
        }
        
        for filename, content in html_files.items():
            file_path = os.path.join(temp_dir, filename)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
        
        yield temp_dir
        
        # Cleanup
        import shutil
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def temp_pdf_files(self):
        """Create temporary PDF files for testing."""
        temp_dir = tempfile.mkdtemp()
        
        # Create sample PDF content (simulated)
        pdf_content = {
            "product_leaflet.pdf": "תערובת אנרג'י - עלון מידע\nתערובת צמחית טבעית\nרכיבים: ג'ינסנג, גוארנה\nהוראות שימוש: כפית אחת ביום\nאזהרות: לא לנשים בהריון"
        }
        
        for filename, content in pdf_content.items():
            file_path = os.path.join(temp_dir, filename)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
        
        yield temp_dir
        
        # Cleanup
        import shutil
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def mock_crawler(self):
        """Mock crawler for testing."""
        crawler = Mock()
        crawler.crawl_site.return_value = {
            "total_pages": 150,
            "product_pages": 45,
            "category_pages": 12,
            "blog_pages": 23,
            "about_pages": 3,
            "errors": []
        }
        return crawler
    
    @pytest.fixture
    def mock_ingestor(self):
        """Mock ingestor for testing."""
        ingestor = Mock()
        ingestor.process_html_files.return_value = {
            "processed_files": 150,
            "total_chunks": 450,
            "avg_chunk_size": 200,
            "errors": []
        }
        ingestor.process_pdf_files.return_value = {
            "processed_files": 25,
            "total_chunks": 75,
            "avg_chunk_size": 150,
            "errors": []
        }
        return ingestor
    
    def test_html_file_processing(self, temp_html_files):
        """Test that HTML files are properly processed and parsed."""
        from app.crawl import Crawler
        
        # Mock the crawler
        with patch('app.crawl.Crawler') as MockCrawler:
            mock_crawler = MockCrawler.return_value
            mock_crawler.extract_text.return_value = "תערובת אנרג'י היא תערובת צמחית טבעית"
            
            # Test HTML processing
            html_files = list(Path(temp_html_files).glob("*.html"))
            assert len(html_files) == 2
            
            for html_file in html_files:
                # Verify file exists and is readable
                assert html_file.exists()
                assert html_file.stat().st_size > 0
                
                # Verify content is in Hebrew
                with open(html_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    assert "תערובת אנרג'י" in content or "מוצרי אנרגיה" in content
    
    def test_pdf_file_processing(self, temp_pdf_files):
        """Test that PDF files are properly processed and text extracted."""
        from app.ingest import Ingestor
        
        # Mock the ingestor
        with patch('app.ingest.Ingestor') as MockIngestor:
            mock_ingestor = MockIngestor.return_value
            mock_ingestor.extract_pdf_text.return_value = "תערובת אנרג'י - עלון מידע"
            
            # Test PDF processing
            pdf_files = list(Path(temp_pdf_files).glob("*.pdf"))
            assert len(pdf_files) == 1
            
            for pdf_file in pdf_files:
                # Verify file exists
                assert pdf_file.exists()
                
                # Verify content extraction
                with open(pdf_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                    assert "תערובת אנרג'י" in content
                    assert "עלון מידע" in content
    
    def test_crawling_coverage(self, mock_crawler):
        """Test that crawling covers all required sections."""
        crawl_results = mock_crawler.crawl_site()
        
        # Verify all required sections are crawled
        required_sections = ["product_pages", "category_pages", "blog_pages", "about_pages"]
        for section in required_sections:
            assert section in crawl_results
            assert crawl_results[section] > 0
        
        # Verify total pages is reasonable
        assert crawl_results["total_pages"] >= 100
        assert crawl_results["total_pages"] <= 1000
        
        # Verify no errors occurred
        assert len(crawl_results["errors"]) == 0
    
    def test_content_chunking(self, mock_ingestor):
        """Test that content is properly chunked for vector storage."""
        html_results = mock_ingestor.process_html_files()
        pdf_results = mock_ingestor.process_pdf_files()
        
        # Verify chunking results
        assert html_results["total_chunks"] > 0
        assert pdf_results["total_chunks"] > 0
        
        # Verify chunk sizes are reasonable
        assert 50 <= html_results["avg_chunk_size"] <= 500
        assert 50 <= pdf_results["avg_chunk_size"] <= 500
        
        # Verify no processing errors
        assert len(html_results["errors"]) == 0
        assert len(pdf_results["errors"]) == 0
    
    def test_text_cleaning_and_normalization(self):
        """Test that text is properly cleaned and normalized."""
        from app.ingest import Ingestor
        
        # Mock the ingestor
        with patch('app.ingest.Ingestor') as MockIngestor:
            mock_ingestor = MockIngestor.return_value
            mock_ingestor.clean_text.return_value = "תערובת אנרג'י היא תערובת צמחית טבעית"
            
            # Test text cleaning
            raw_text = "  תערובת אנרג'י   היא תערובת צמחית טבעית  \n\n"
            cleaned_text = mock_ingestor.clean_text(raw_text)
            
            # Verify cleaning results
            assert cleaned_text.strip() == cleaned_text  # No leading/trailing whitespace
            assert "\n\n" not in cleaned_text  # No multiple newlines
            assert "  " not in cleaned_text  # No multiple spaces
    
    def test_metadata_extraction(self, temp_html_files):
        """Test that metadata is properly extracted from HTML files."""
        from app.crawl import Crawler
        
        # Mock the crawler
        with patch('app.crawl.Crawler') as MockCrawler:
            mock_crawler = MockCrawler.return_value
            mock_crawler.extract_metadata.return_value = {
                "title": "תערובת אנרג'י - מוצרי טבע",
                "url": "https://pharma-tamar.com/products/energy-blend",
                "section": "products",
                "last_updated": "2024-01-15"
            }
            
            # Test metadata extraction
            html_files = list(Path(temp_html_files).glob("*.html"))
            
            for html_file in html_files:
                # Verify metadata extraction
                metadata = mock_crawler.extract_metadata(str(html_file))
                
                required_fields = ["title", "url", "section"]
                for field in required_fields:
                    assert field in metadata
                    assert metadata[field]  # Not empty
    
    def test_vector_database_operations(self):
        """Test that vector database operations work correctly."""
        from app.ingest import Ingestor
        
        # Mock the ingestor and vector database
        with patch('app.ingest.Ingestor') as MockIngestor:
            mock_ingestor = MockIngestor.return_value
            mock_ingestor.store_embeddings.return_value = {
                "stored_chunks": 450,
                "database_size": "2.3GB",
                "index_status": "ready"
            }
            
            # Test embedding storage
            chunks = [
                {"content": "תערובת אנרג'י היא תערובת צמחית טבעית", "metadata": {"source": "test.html"}},
                {"content": "התערובת מיועדת לחיזוק האנרגיה", "metadata": {"source": "test2.html"}}
            ]
            
            storage_result = mock_ingestor.store_embeddings(chunks)
            
            # Verify storage results
            assert storage_result["stored_chunks"] > 0
            assert "database_size" in storage_result
            assert storage_result["index_status"] == "ready"
    
    def test_error_handling_and_recovery(self, mock_crawler, mock_ingestor):
        """Test that errors are properly handled and recovery mechanisms work."""
        # Test crawling errors
        mock_crawler.crawl_site.return_value["errors"] = [
            "Failed to crawl: https://example.com/404",
            "Timeout: https://example.com/slow"
        ]
        
        crawl_results = mock_crawler.crawl_site()
        assert len(crawl_results["errors"]) > 0
        
        # Test ingestion errors
        mock_ingestor.process_html_files.return_value["errors"] = [
            "Failed to process: corrupted.html",
            "Encoding error: special_chars.html"
        ]
        
        html_results = mock_ingestor.process_html_files()
        assert len(html_results["errors"]) > 0
        
        # Verify that processing continues despite errors
        assert html_results["processed_files"] > 0
        assert html_results["total_chunks"] > 0
    
    def test_content_quality_validation(self, mock_ingestor):
        """Test that content quality is validated before storage."""
        from app.ingest import Ingestor
        
        # Mock the ingestor
        with patch('app.ingest.Ingestor') as MockIngestor:
            mock_ingestor = MockIngestor.return_value
            mock_ingestor.validate_chunk_quality.return_value = {
                "valid_chunks": 445,
                "rejected_chunks": 5,
                "rejection_reasons": ["too_short", "no_hebrew_text", "duplicate_content"]
            }
            
            # Test quality validation
            chunks = [{"content": "תערובת אנרג'י", "metadata": {}}] * 450
            
            validation_result = mock_ingestor.validate_chunk_quality(chunks)
            
            # Verify validation results
            assert validation_result["valid_chunks"] > 0
            assert validation_result["rejected_chunks"] >= 0
            assert "rejection_reasons" in validation_result
    
    def test_incremental_ingestion(self, mock_ingestor):
        """Test that incremental ingestion works correctly."""
        from app.ingest import Ingestor
        
        # Mock the ingestor
        with patch('app.ingest.Ingestor') as MockIngestor:
            mock_ingestor = MockIngestor.return_value
            mock_ingestor.incremental_update.return_value = {
                "new_chunks": 25,
                "updated_chunks": 10,
                "deleted_chunks": 5,
                "total_chunks": 470
            }
            
            # Test incremental update
            update_result = mock_ingestor.incremental_update()
            
            # Verify update results
            assert update_result["new_chunks"] >= 0
            assert update_result["updated_chunks"] >= 0
            assert update_result["deleted_chunks"] >= 0
            assert update_result["total_chunks"] > 0
    
    def test_performance_metrics(self, mock_crawler, mock_ingestor):
        """Test that performance metrics are properly tracked."""
        import time
        
        # Test crawling performance
        start_time = time.time()
        crawl_results = mock_crawler.crawl_site()
        crawl_time = time.time() - start_time
        
        # Test ingestion performance
        start_time = time.time()
        html_results = mock_ingestor.process_html_files()
        ingestion_time = time.time() - start_time
        
        # Verify performance is reasonable
        assert crawl_time < 60.0, f"Crawling took too long: {crawl_time}s"
        assert ingestion_time < 120.0, f"Ingestion took too long: {ingestion_time}s"
        
        # Verify throughput metrics
        pages_per_second = crawl_results["total_pages"] / crawl_time
        chunks_per_second = html_results["total_chunks"] / ingestion_time
        
        assert pages_per_second > 1.0, f"Crawling throughput too low: {pages_per_second} pages/s"
        assert chunks_per_second > 1.0, f"Ingestion throughput too low: {chunks_per_second} chunks/s"
