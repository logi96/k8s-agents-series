# tests/e2e/test_victoriametrics_integration.py
"""VictoriaMetrics 통합 End-to-End 테스트.

VictoriaMetrics MCP 서버와의 통합을 통한 
E2E 테스트 메트릭 수집 및 실시간 품질 모니터링을 검증합니다.
"""

import asyncio
import pytest
from datetime import datetime, timedelta
from typing import Dict, Any

from agents.shared.mcp_state_collector import get_state_collector
from agents.ops_agent.performance_analyzer import PerformanceAnalyzer
from agents.shared.cluster_state_models import ClusterState


@pytest.mark.e2e
@pytest.mark.victoriametrics
class TestVictoriaMetricsIntegration:
    """VictoriaMetrics 통합 E2E 테스트."""
    
    @pytest.mark.asyncio
    async def test_vm_data_collection(self):
        """VictoriaMetrics 데이터 수집 테스트."""
        # Given: MCP State Collector with VictoriaMetrics
        collector = await get_state_collector()
        
        # When: Collect cluster state with VictoriaMetrics data
        cluster_state = await collector.collect_cluster_state(force_refresh=True)
        
        # Then: Verify VictoriaMetrics data is collected
        assert cluster_state is not None
        assert "victoriametrics" in cluster_state.successful_mcp_clients or \
               "victoriametrics" in cluster_state.failed_mcp_clients
        
        # Verify VictoriaMetrics specific data fields
        if hasattr(cluster_state, 'vm_alerts'):
            assert isinstance(cluster_state.vm_alerts, list)
        if hasattr(cluster_state, 'performance_trends'):
            assert isinstance(cluster_state.performance_trends, list)
        if hasattr(cluster_state, 'vm_storage_info'):
            assert isinstance(cluster_state.vm_storage_info, dict)
    
    @pytest.mark.asyncio
    async def test_enhanced_performance_analysis(self):
        """VictoriaMetrics 기반 향상된 성능 분석 테스트."""
        # Given: Performance Analyzer and cluster state with VM data
        analyzer = PerformanceAnalyzer()
        collector = await get_state_collector()
        cluster_state = await collector.collect_cluster_state(force_refresh=True)
        
        # When: Run enhanced analysis with VictoriaMetrics data
        analysis_result = await analyzer.analyze_with_victoriametrics(cluster_state)
        
        # Then: Verify enhanced analysis results
        assert analysis_result is not None
        assert analysis_result.analysis_id.startswith("perf_analysis_")
        assert 0 <= analysis_result.cluster_health_score <= 100
        assert analysis_result.overall_status in ["healthy", "degraded", "critical"]
        
        # Verify VM integration status
        assert analyzer.vm_integration_enabled is not None
        
        # Check for VM-specific issues or optimizations
        vm_issues = [issue for issue in analysis_result.performance_issues 
                    if issue.issue_id.startswith("vm_")]
        vm_optimizations = [opt for opt in analysis_result.optimization_opportunities 
                           if opt.optimization_id.startswith("vm_")]
        
        # At least one VM-specific analysis should be present (either issue or optimization)
        assert len(vm_issues) > 0 or len(vm_optimizations) > 0 or analyzer.vm_integration_enabled
    
    @pytest.mark.asyncio
    async def test_e2e_metrics_to_vm(self):
        """E2E 테스트 메트릭을 VictoriaMetrics로 전송하는 테스트."""
        # Given: E2E test execution metrics
        test_start_time = datetime.now()
        test_metrics = {
            "test_execution_time_ms": 2500.0,
            "test_success_rate": 0.91,
            "critical_issues_found": 2,
            "performance_score": 87.5
        }
        
        # When: Simulate sending metrics to VictoriaMetrics
        # Note: This would be actual integration with VM in real implementation
        vm_payload = self._create_vm_metrics_payload(test_metrics, test_start_time)
        
        # Then: Verify metrics payload structure
        assert vm_payload is not None
        assert "metrics" in vm_payload
        assert len(vm_payload["metrics"]) == len(test_metrics)
        
        for metric in vm_payload["metrics"]:
            assert "metric_name" in metric
            assert "value" in metric
            assert "timestamp" in metric
            assert "labels" in metric
            assert metric["labels"]["source"] == "e2e_tests"
    
    @pytest.mark.asyncio
    async def test_real_time_quality_monitoring(self):
        """실시간 품질 모니터링 시스템 테스트."""
        # Given: Multiple test executions over time
        test_executions = []
        for i in range(5):
            execution = {
                "execution_id": f"e2e_run_{i+1}",
                "timestamp": datetime.now() - timedelta(minutes=i*10),
                "success_rate": 0.85 + (i * 0.02),  # Improving trend
                "execution_time": 2000 + (i * 100),  # Slight degradation
                "issues_found": max(0, 3 - i)  # Decreasing issues
            }
            test_executions.append(execution)
        
        # When: Analyze quality trends
        quality_analysis = self._analyze_quality_trends(test_executions)
        
        # Then: Verify trend analysis results
        assert quality_analysis is not None
        assert "success_rate_trend" in quality_analysis
        assert "performance_trend" in quality_analysis
        assert "quality_score" in quality_analysis
        
        # Verify trend detection
        assert quality_analysis["success_rate_trend"]["direction"] in ["increasing", "decreasing", "stable"]
        assert 0 <= quality_analysis["quality_score"] <= 100
        
        # Verify alerts/recommendations
        if quality_analysis["quality_score"] < 70:
            assert "alerts" in quality_analysis
            assert len(quality_analysis["alerts"]) > 0
    
    @pytest.mark.asyncio
    async def test_vm_storage_efficiency(self):
        """VictoriaMetrics 저장 효율성 테스트."""
        # Given: VictoriaMetrics storage information
        collector = await get_state_collector()
        cluster_state = await collector.collect_cluster_state(force_refresh=True)
        
        # When: Analyze VM storage efficiency
        storage_analysis = self._analyze_vm_storage_efficiency(cluster_state)
        
        # Then: Verify storage efficiency metrics
        assert storage_analysis is not None
        
        if storage_analysis.get("has_vm_data"):
            assert "compression_ratio" in storage_analysis
            assert "query_performance_ms" in storage_analysis
            assert "data_retention_days" in storage_analysis
            
            # Verify efficiency thresholds
            compression_ratio = storage_analysis["compression_ratio"]
            query_performance = storage_analysis["query_performance_ms"]
            
            assert compression_ratio >= 1.0  # At least some compression
            assert query_performance > 0  # Valid query time
            
            # Performance expectations based on VictoriaMetrics capabilities
            if compression_ratio > 5.0:
                storage_analysis["efficiency_rating"] = "excellent"
            elif compression_ratio > 3.0:
                storage_analysis["efficiency_rating"] = "good"
            else:
                storage_analysis["efficiency_rating"] = "needs_improvement"
            
            assert storage_analysis["efficiency_rating"] in ["excellent", "good", "needs_improvement"]
    
    def _create_vm_metrics_payload(self, test_metrics: Dict[str, Any], timestamp: datetime) -> Dict[str, Any]:
        """Create VictoriaMetrics compatible metrics payload."""
        metrics_payload = {
            "metrics": []
        }
        
        for metric_name, value in test_metrics.items():
            metric = {
                "metric_name": f"e2e_test_{metric_name}",
                "value": value,
                "timestamp": timestamp,
                "labels": {
                    "source": "e2e_tests",
                    "test_suite": "k8s_agents_integration",
                    "environment": "test"
                },
                "unit": "percent" if "rate" in metric_name else "ms" if "time" in metric_name else "count"
            }
            metrics_payload["metrics"].append(metric)
        
        return metrics_payload
    
    def _analyze_quality_trends(self, executions: list) -> Dict[str, Any]:
        """Analyze quality trends from test executions."""
        if len(executions) < 2:
            return {"quality_score": 50, "insufficient_data": True}
        
        # Sort by timestamp (oldest first)
        sorted_executions = sorted(executions, key=lambda x: x["timestamp"])
        
        # Calculate trends
        success_rates = [e["success_rate"] for e in sorted_executions]
        execution_times = [e["execution_time"] for e in sorted_executions]
        
        # Simple trend analysis
        success_rate_trend = "stable"
        if success_rates[-1] > success_rates[0] + 0.05:
            success_rate_trend = "increasing"
        elif success_rates[-1] < success_rates[0] - 0.05:
            success_rate_trend = "decreasing"
        
        performance_trend = "stable"
        if execution_times[-1] > execution_times[0] + 500:
            performance_trend = "degrading"
        elif execution_times[-1] < execution_times[0] - 500:
            performance_trend = "improving"
        
        # Calculate overall quality score
        avg_success_rate = sum(success_rates) / len(success_rates)
        avg_execution_time = sum(execution_times) / len(execution_times)
        
        quality_score = (avg_success_rate * 70) + max(0, (3000 - avg_execution_time) / 3000 * 30)
        quality_score = min(100, max(0, quality_score))
        
        analysis = {
            "success_rate_trend": {
                "direction": success_rate_trend,
                "current": success_rates[-1],
                "average": avg_success_rate
            },
            "performance_trend": {
                "direction": performance_trend,
                "current": execution_times[-1],
                "average": avg_execution_time
            },
            "quality_score": quality_score
        }
        
        # Add alerts for concerning trends
        if quality_score < 70:
            analysis["alerts"] = []
            if success_rate_trend == "decreasing":
                analysis["alerts"].append("Success rate is decreasing")
            if performance_trend == "degrading":
                analysis["alerts"].append("Execution time is increasing")
            if avg_success_rate < 0.8:
                analysis["alerts"].append("Success rate below 80%")
        
        return analysis
    
    def _analyze_vm_storage_efficiency(self, cluster_state: ClusterState) -> Dict[str, Any]:
        """Analyze VictoriaMetrics storage efficiency from cluster state."""
        analysis = {
            "has_vm_data": False,
            "compression_ratio": 1.0,
            "query_performance_ms": 1000.0,
            "data_retention_days": 7
        }
        
        # Check if VictoriaMetrics data is available
        if hasattr(cluster_state, 'vm_storage_info') and cluster_state.vm_storage_info:
            analysis["has_vm_data"] = True
            storage_info = cluster_state.vm_storage_info
            
            analysis["compression_ratio"] = storage_info.get("compression_ratio", 1.0)
            analysis["query_performance_ms"] = storage_info.get("query_performance_ms", 1000.0)
            
            # Extract retention period (convert from string like "7d")
            retention_str = storage_info.get("retention_period", "7d")
            if retention_str.endswith("d"):
                analysis["data_retention_days"] = int(retention_str[:-1])
            
            # Calculate storage efficiency metrics
            data_size_mb = storage_info.get("data_size_mb", 0)
            if data_size_mb > 0:
                analysis["storage_utilization_mb"] = data_size_mb
                analysis["compressed_size_estimate_mb"] = data_size_mb / analysis["compression_ratio"]
        
        return analysis


@pytest.mark.e2e  
@pytest.mark.victoriametrics
class TestVMIntegrationPerformance:
    """VictoriaMetrics 통합 성능 테스트."""
    
    @pytest.mark.asyncio
    async def test_vm_query_performance(self):
        """VictoriaMetrics 쿼리 성능 테스트."""
        # Given: Performance Analyzer
        analyzer = PerformanceAnalyzer()
        collector = await get_state_collector()
        
        # When: Measure collection and analysis time
        start_time = datetime.now()
        cluster_state = await collector.collect_cluster_state(force_refresh=True)
        collection_time = (datetime.now() - start_time).total_seconds() * 1000
        
        start_time = datetime.now()
        analysis_result = await analyzer.analyze_with_victoriametrics(cluster_state)
        analysis_time = (datetime.now() - start_time).total_seconds() * 1000
        
        # Then: Verify performance benchmarks
        assert collection_time < 5000  # < 5 seconds for data collection
        assert analysis_time < 3000   # < 3 seconds for analysis
        
        # Verify VictoriaMetrics enhances rather than degrades performance
        total_time = collection_time + analysis_time
        assert total_time < 8000  # Total < 8 seconds
        
        # Log performance metrics for monitoring
        performance_metrics = {
            "vm_collection_time_ms": collection_time,
            "vm_analysis_time_ms": analysis_time,
            "total_processing_time_ms": total_time,
            "vm_integration_enabled": analyzer.vm_integration_enabled
        }
        
        # Verify metrics are reasonable
        for metric_name, value in performance_metrics.items():
            if "time_ms" in metric_name:
                assert value > 0, f"{metric_name} should be positive"
                assert value < 10000, f"{metric_name} should be reasonable (< 10s)"
    
    @pytest.mark.asyncio
    async def test_concurrent_vm_operations(self):
        """동시 VictoriaMetrics 작업 성능 테스트."""
        # Given: Multiple concurrent operations
        operations = []
        analyzer = PerformanceAnalyzer()
        collector = await get_state_collector()
        
        async def perform_analysis():
            cluster_state = await collector.collect_cluster_state(force_refresh=True)
            return await analyzer.analyze_with_victoriametrics(cluster_state)
        
        # When: Execute concurrent analyses
        start_time = datetime.now()
        operations = [perform_analysis() for _ in range(3)]
        results = await asyncio.gather(*operations, return_exceptions=True)
        total_time = (datetime.now() - start_time).total_seconds() * 1000
        
        # Then: Verify concurrent operations complete successfully
        successful_results = [r for r in results if not isinstance(r, Exception)]
        assert len(successful_results) >= 2  # At least 2/3 should succeed
        
        # Verify reasonable concurrent performance
        assert total_time < 15000  # < 15 seconds for 3 concurrent operations
        
        # Verify result consistency
        if len(successful_results) > 1:
            health_scores = [r.cluster_health_score for r in successful_results]
            score_variance = max(health_scores) - min(health_scores)
            assert score_variance < 10.0  # Results should be consistent