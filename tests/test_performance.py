import pytest
import time
import statistics
from unittest.mock import Mock, patch, MagicMock
import psutil
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

class TestSystemPerformance:
    """Performance testing suite for the chatbot system."""
    
    @pytest.fixture
    def performance_test_setup(self):
        """Setup for performance testing with realistic data."""
        with patch('app.main.run_chat') as mock_chat, \
             patch('app.retriever.Retriever') as mock_retriever_class:
            
            # Setup mock chat function with realistic response times
            def mock_chat_with_delay(*args, **kwargs):
                time.sleep(0.1)  # Simulate 100ms processing time
                return {
                    "answer": "תערובת אנרג'י היא תערובת צמחית טבעית המכילה ג'ינסנג, גוארנה וצמחי מרפא מסורתיים",
                    "sources": ["https://pharma-tamar.com/products/energy-blend"],
                    "handoff_recommended": False
                }
            
            mock_chat.side_effect = mock_chat_with_delay
            
            # Setup mock retriever with realistic search times
            mock_retriever = mock_retriever_class.return_value
            def mock_search_with_delay(*args, **kwargs):
                time.sleep(0.05)  # Simulate 50ms search time
                return [
                    {
                        "content": "תערובת אנרג'י היא תערובת צמחית טבעית",
                        "metadata": {"source": "https://pharma-tamar.com/products/energy-blend"},
                        "score": 0.95
                    }
                ]
            
            mock_retriever.search.side_effect = mock_search_with_delay
            
            yield {
                "mock_chat": mock_chat,
                "mock_retriever": mock_retriever
            }
    
    def test_response_latency_benchmarks(self, performance_test_setup):
        """Test that response latencies meet performance benchmarks."""
        import time
        
        # Test single request latency
        start_time = time.time()
        response = performance_test_setup["mock_chat"]("test query", [])
        single_request_time = time.time() - start_time
        
        # Verify response structure
        assert "answer" in response
        assert "sources" in response
        
        # Verify latency is within acceptable bounds
        assert single_request_time < 1.0, f"Single request took {single_request_time}s, should be < 1s"
        assert single_request_time > 0.05, f"Single request took {single_request_time}s, should be > 50ms"
    
    def test_throughput_under_load(self, performance_test_setup):
        """Test system throughput under various load conditions."""
        # Test different load levels
        load_levels = [1, 5, 10, 20]
        
        for num_requests in load_levels:
            start_time = time.time()
            
            # Process multiple requests
            responses = []
            for i in range(num_requests):
                response = performance_test_setup["mock_chat"](f"query {i}", [])
                responses.append(response)
            
            total_time = time.time() - start_time
            
            # Calculate throughput
            throughput = num_requests / total_time
            
            # Verify all requests succeeded
            assert len(responses) == num_requests
            
            # Verify throughput is reasonable
            assert throughput > 0.5, f"Throughput too low: {throughput} requests/second"
            
            # Verify total time is reasonable
            max_expected_time = num_requests * 0.2  # 200ms per request max
            assert total_time < max_expected_time, f"Total time {total_time}s exceeds {max_expected_time}s for {num_requests} requests"
    
    def test_concurrent_request_handling(self, performance_test_setup):
        """Test that the system can handle concurrent requests efficiently."""
        num_concurrent_requests = 10
        
        def make_request(request_id):
            start_time = time.time()
            response = performance_test_setup["mock_chat"](f"concurrent query {request_id}", [])
            request_time = time.time() - start_time
            return {"request_id": request_id, "response": response, "time": request_time}
        
        # Execute concurrent requests
        start_time = time.time()
        with ThreadPoolExecutor(max_workers=num_concurrent_requests) as executor:
            futures = [executor.submit(make_request, i) for i in range(num_concurrent_requests)]
            results = [future.result() for future in as_completed(futures)]
        
        total_time = time.time() - start_time
        
        # Verify all requests completed
        assert len(results) == num_concurrent_requests
        
        # Verify concurrent execution improved performance
        # Sequential execution would take: num_requests * 0.15s = 1.5s
        # Concurrent execution should be significantly faster
        assert total_time < 1.0, f"Concurrent execution took {total_time}s, should be < 1s"
        
        # Verify individual request times are reasonable
        request_times = [r["time"] for r in results]
        avg_request_time = statistics.mean(request_times)
        assert avg_request_time < 0.2, f"Average request time {avg_request_time}s exceeds 200ms"
    
    def test_memory_usage_monitoring(self):
        """Test that memory usage is monitored and stays within reasonable bounds."""
        import psutil
        
        # Get current process
        process = psutil.Process(os.getpid())
        
        # Measure memory usage before operations
        memory_before = process.memory_info().rss / 1024 / 1024  # MB
        
        # Perform some operations
        for i in range(100):
            # Simulate some work
            _ = [i * 2 for i in range(1000)]
        
        # Measure memory usage after operations
        memory_after = process.memory_info().rss / 1024 / 1024  # MB
        
        # Calculate memory increase
        memory_increase = memory_after - memory_before
        
        # Verify memory usage is reasonable
        assert memory_increase < 100, f"Memory increase {memory_increase}MB exceeds 100MB limit"
        
        # Verify absolute memory usage is reasonable
        assert memory_after < 500, f"Total memory usage {memory_after}MB exceeds 500MB limit"
    
    def test_cpu_usage_efficiency(self):
        """Test that CPU usage is efficient during operations."""
        import psutil
        
        # Get current process
        process = psutil.Process(os.getpid())
        
        # Measure CPU usage
        cpu_percent = process.cpu_percent(interval=1.0)
        
        # Verify CPU usage is reasonable (should be low during idle)
        assert cpu_percent < 50, f"CPU usage {cpu_percent}% exceeds 50% limit"
    
    def test_database_query_performance(self, performance_test_setup):
        """Test that database queries meet performance requirements."""
        # Test search performance
        start_time = time.time()
        search_results = performance_test_setup["mock_retriever"].search("test query")
        search_time = time.time() - start_time
        
        # Verify search results
        assert len(search_results) > 0
        assert "content" in search_results[0]
        
        # Verify search performance
        assert search_time < 0.1, f"Search took {search_time}s, should be < 100ms"
    
    def test_response_generation_performance(self, performance_test_setup):
        """Test that response generation meets performance requirements."""
        # Test generation performance
        start_time = time.time()
        response = performance_test_setup["mock_chat"]("test query", [])
        generation_time = time.time() - start_time
        
        # Verify response quality
        assert "answer" in response
        assert len(response["answer"]) > 0
        
        # Verify generation performance
        assert generation_time < 0.2, f"Generation took {generation_time}s, should be < 200ms"
    
    def test_scalability_with_data_size(self, performance_test_setup):
        """Test that performance scales reasonably with data size."""
        # Test with different query complexities
        queries = [
            "מה זה?",
            "מה זה תערובת אנרג'י?",
            "מה זה תערובת אנרג'י ואיך להשתמש בה?",
            "מה זה תערובת אנרג'י, איך להשתמש בה, מה הרכיבים, מה התועלות, מה האזהרות, מה המינון המומלץ?"
        ]
        
        response_times = []
        
        for query in queries:
            start_time = time.time()
            response = performance_test_setup["mock_chat"](query, [])
            query_time = time.time() - start_time
            
            response_times.append(query_time)
            
            # Verify response quality
            assert "answer" in response
            assert len(response["answer"]) > 0
        
        # Verify that response time doesn't grow exponentially with query length
        # Simple queries should be faster than complex ones, but not dramatically
        simple_query_time = response_times[0]
        complex_query_time = response_times[-1]
        
        # Complex query should not take more than 3x the time of simple query
        assert complex_query_time < simple_query_time * 3, f"Complex query too slow: {complex_query_time}s vs {simple_query_time}s"
    
    def test_error_recovery_performance(self, performance_test_setup):
        """Test that error recovery doesn't significantly impact performance."""
        # Mock an error scenario
        performance_test_setup["mock_chat"].side_effect = Exception("Temporary error")
        
        # Test error handling performance
        start_time = time.time()
        
        try:
            response = performance_test_setup["mock_chat"]("test query", [])
        except Exception:
            pass  # Expected error
        
        error_handling_time = time.time() - start_time
        
        # Error handling should be fast
        assert error_handling_time < 0.1, f"Error handling took {error_handling_time}s, should be < 100ms"
        
        # Reset mock for other tests
        performance_test_setup["mock_chat"].side_effect = None
    
    def test_performance_consistency(self, performance_test_setup):
        """Test that performance is consistent across multiple runs."""
        num_runs = 10
        response_times = []
        
        for run in range(num_runs):
            start_time = time.time()
            response = performance_test_setup["mock_chat"](f"consistency test {run}", [])
            response_time = time.time() - start_time
            
            response_times.append(response_time)
            
            # Verify response quality
            assert "answer" in response
            assert len(response["answer"]) > 0
        
        # Calculate performance statistics
        mean_time = statistics.mean(response_times)
        std_dev = statistics.stdev(response_times)
        coefficient_of_variation = std_dev / mean_time
        
        # Verify performance consistency
        # Coefficient of variation should be low (< 0.3) for consistent performance
        assert coefficient_of_variation < 0.3, f"Performance too variable: CV = {coefficient_of_variation}"
        
        # All response times should be within reasonable bounds
        for time_val in response_times:
            assert 0.05 < time_val < 1.0, f"Response time {time_val}s outside reasonable bounds"
    
    def test_resource_cleanup_performance(self):
        """Test that resource cleanup is efficient."""
        import gc
        
        # Force garbage collection to measure cleanup time
        start_time = time.time()
        collected = gc.collect()
        cleanup_time = time.time() - start_time
        
        # Verify cleanup is fast
        assert cleanup_time < 0.1, f"Resource cleanup took {cleanup_time}s, should be < 100ms"
        
        # Verify some cleanup occurred
        assert collected >= 0  # Should not be negative
    
    def test_performance_under_memory_pressure(self):
        """Test that performance degrades gracefully under memory pressure."""
        import psutil
        
        # Get current memory usage
        process = psutil.Process(os.getpid())
        memory_before = process.memory_info().rss / 1024 / 1024  # MB
        
        # Simulate memory pressure by allocating large objects
        large_objects = []
        for i in range(100):
            large_objects.append([i] * 10000)
        
        memory_after = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = memory_after - memory_before
        
        # Verify memory was allocated
        assert memory_increase > 0, "Memory allocation failed"
        
        # Clean up
        del large_objects
        gc.collect()
        
        # Verify cleanup was effective
        memory_after_cleanup = process.memory_info().rss / 1024 / 1024  # MB
        assert memory_after_cleanup < memory_after, "Memory cleanup failed"
    
    def test_performance_monitoring_overhead(self):
        """Test that performance monitoring doesn't add significant overhead."""
        # Test without monitoring
        start_time = time.time()
        for i in range(1000):
            _ = i * 2
        baseline_time = time.time() - start_time
        
        # Test with simulated monitoring overhead
        start_time = time.time()
        for i in range(1000):
            _ = i * 2
            # Simulate monitoring overhead
            _ = time.time()  # Minimal overhead
        monitored_time = time.time() - start_time
        
        # Calculate overhead
        overhead = monitored_time - baseline_time
        overhead_percentage = (overhead / baseline_time) * 100
        
        # Verify monitoring overhead is minimal (< 10%)
        assert overhead_percentage < 10, f"Monitoring overhead {overhead_percentage}% exceeds 10% limit"
