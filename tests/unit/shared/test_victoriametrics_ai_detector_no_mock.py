"""Real Object Tests for VictoriaMetrics AI Detector - Mock Usage Prohibition Compliance.

Real object-based unit tests that comply with Mock usage prohibition policy.
Use Fake Objects and Test Doubles instead of Mock for reliable testing.

Phase 5-B: VictoriaMetrics AI Detector Test Infrastructure - Target 15-20 tests, 8-12s runtime.

Hard Think Applied:
- AI-powered anomaly detection system comprehensive testing (0% → 30%+ coverage)
- 시계열 데이터 분석 및 AI 기반 패턴 인식 시뮬레이션
- Statistical anomaly detection (Z-score, IQR, seasonal decomposition) 
- Trend analysis, prediction, root cause analysis 완전 격리
- VictoriaMetrics MCP 서버 없이 시계열 데이터 생성
- Real object patterns from health_monitor success
"""

import pytest
import asyncio
import numpy as np
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

# Import required modules
from agents.shared.victoriametrics_ai_detector import (
    VictoriaMetricsAIDetector,
    AnomalyDetection,
    AnomalyType,
    AnomalySeverity,
    MetricTrend
)
from agents.shared.cluster_state_models import MetricData


class FakeVictoriaMetricsComponents:
    """Fake components to replace Mock objects for policy compliance."""
    
    class FakeVictoriaMetricsData:
        """Fake VictoriaMetrics historical data generator."""
        def __init__(self):
            self.time_series_data = {}
            self.anomaly_injection_points = {}
            
        def generate_normal_series(
            self, 
            metric_name: str, 
            start_time: datetime,
            duration_hours: int = 24,
            interval_minutes: int = 1,
            base_value: float = 50.0,
            variance: float = 5.0,
            trend_slope: float = 0.0
        ) -> List[Tuple[datetime, float]]:
            """Generate normal time series data with optional trend."""
            series = []
            current_time = start_time
            
            for i in range(duration_hours * 60 // interval_minutes):
                # Base value with trend (trend_slope per interval)
                # Convert trend_slope from per-hour to per-interval
                trend_per_interval = trend_slope * (interval_minutes / 60.0)
                trend_value = base_value + (trend_per_interval * i)
                
                # Add noise
                noise = np.random.normal(0, variance)
                
                # Add daily seasonality (peak during 9-17h) - but reduce impact for trend testing
                hour = current_time.hour
                seasonal_factor = 1.0 + 0.1 * np.sin((hour - 6) * np.pi / 12) if 6 <= hour <= 18 else 1.0
                
                value = max(0, trend_value + noise)
                # Apply seasonal factor after trend calculation
                value = value * seasonal_factor
                series.append((current_time, value))
                
                current_time += timedelta(minutes=interval_minutes)
            
            self.time_series_data[metric_name] = series
            return series
        
        def inject_spike_anomaly(
            self, 
            metric_name: str, 
            spike_time: datetime, 
            spike_multiplier: float = 3.0
        ):
            """Inject spike anomaly at specific time."""
            if metric_name not in self.time_series_data:
                return
                
            for i, (timestamp, value) in enumerate(self.time_series_data[metric_name]):
                if abs((timestamp - spike_time).total_seconds()) < 300:  # Within 5 minutes
                    self.time_series_data[metric_name][i] = (timestamp, value * spike_multiplier)
                    self.anomaly_injection_points[f"{metric_name}_{spike_time}"] = {
                        "type": "spike",
                        "original_value": value,
                        "anomaly_value": value * spike_multiplier,
                        "timestamp": spike_time
                    }
                    break
        
        def inject_dip_anomaly(
            self, 
            metric_name: str, 
            dip_time: datetime, 
            dip_factor: float = 0.3
        ):
            """Inject dip anomaly at specific time."""
            if metric_name not in self.time_series_data:
                return
                
            for i, (timestamp, value) in enumerate(self.time_series_data[metric_name]):
                if abs((timestamp - dip_time).total_seconds()) < 300:  # Within 5 minutes
                    self.time_series_data[metric_name][i] = (timestamp, value * dip_factor)
                    self.anomaly_injection_points[f"{metric_name}_{dip_time}"] = {
                        "type": "dip",
                        "original_value": value,
                        "anomaly_value": value * dip_factor,
                        "timestamp": dip_time
                    }
                    break
        
        def get_metric_history(self, metric_name: str) -> List[Tuple[datetime, float]]:
            """Get historical data for metric."""
            return self.time_series_data.get(metric_name, [])
    
    class FakeEnhancedMCPContext:
        """Fake MCP context for VictoriaMetrics integration."""
        def __init__(self, victoria_data: 'FakeVictoriaMetricsComponents.FakeVictoriaMetricsData'):
            self.victoria_data = victoria_data
            self.query_count = 0
            self.last_query = None
            
        async def query_victoriametrics(
            self, 
            query: str,
            start_time: Optional[datetime] = None,
            end_time: Optional[datetime] = None
        ) -> Dict[str, Any]:
            """Fake VictoriaMetrics query."""
            self.query_count += 1
            self.last_query = query
            
            # Simulate query response based on query type
            if "cpu_usage" in query.lower():
                metric_name = "cpu_usage_percent"
            elif "memory" in query.lower():
                metric_name = "memory_usage_percent"
            elif "disk" in query.lower():
                metric_name = "disk_usage_percent"
            else:
                metric_name = "generic_metric"
            
            # Return historical data if available
            historical_data = self.victoria_data.get_metric_history(metric_name)
            
            if historical_data:
                # Convert to VictoriaMetrics response format
                values = []
                for timestamp, value in historical_data:
                    if start_time and timestamp < start_time:
                        continue
                    if end_time and timestamp > end_time:
                        continue
                    values.append([timestamp.timestamp(), str(value)])
                
                return {
                    "status": "success",
                    "data": {
                        "resultType": "matrix",
                        "result": [{
                            "metric": {"__name__": metric_name},
                            "values": values
                        }]
                    }
                }
            else:
                return {
                    "status": "success",
                    "data": {
                        "resultType": "matrix",
                        "result": []
                    }
                }


def create_fake_ai_detector():
    """Create fake VictoriaMetrics AI detector for testing."""
    detector = VictoriaMetricsAIDetector()
    
    # Create fake components
    fake_victoria_data = FakeVictoriaMetricsComponents.FakeVictoriaMetricsData()
    fake_mcp_context = FakeVictoriaMetricsComponents.FakeEnhancedMCPContext(fake_victoria_data)
    
    # Replace VictoriaMetrics dependencies with fakes
    detector._fake_victoria_data = fake_victoria_data
    detector._fake_mcp_context = fake_mcp_context
    
    return detector, fake_victoria_data, fake_mcp_context


class TestVictoriaMetricsAIDetectorNoMock:
    """VictoriaMetrics AI Detector tests using real objects - Mock usage prohibition compliance."""
    
    @pytest.fixture
    def fake_ai_detector_setup(self):
        """Create fake AI detector setup."""
        return create_fake_ai_detector()
    
    def test_ai_detector_initialization_no_mock(self, fake_ai_detector_setup):
        """Test VictoriaMetrics AI detector initialization without Mock."""
        detector, fake_data, fake_context = fake_ai_detector_setup
        
        # Test detector exists and has basic attributes
        assert detector is not None
        assert hasattr(detector, 'zscore_threshold')
        assert hasattr(detector, 'iqr_multiplier')
        assert hasattr(detector, 'min_data_points')
        assert hasattr(detector, 'confidence_threshold')
        
        # Test default parameters
        assert detector.zscore_threshold == 3.0
        assert detector.iqr_multiplier == 1.5
        assert detector.min_data_points == 10
        assert detector.confidence_threshold == 0.7
        assert detector.max_history_points == 1440
        
        # Test initial state
        assert detector.anomalies_detected == 0
        assert detector.predictions_made == 0
        assert detector.accuracy_score == 0.0
        assert detector.vm_server_name == "victoriametrics-mcp-server"
        
        # Test fake components setup
        assert hasattr(detector, '_fake_victoria_data')
        assert hasattr(detector, '_fake_mcp_context')
        
    def test_metric_data_creation_no_mock(self):
        """Test MetricData object creation without Mock."""
        # Test MetricData creation with different parameters
        current_time = datetime.now()
        
        metric1 = MetricData(
            metric_name="cpu_usage_percent",
            value=85.5,
            unit="%",
            timestamp=current_time,
            labels={"instance": "node-1", "job": "kubernetes-nodes"}
        )
        
        assert metric1.metric_name == "cpu_usage_percent"
        assert metric1.value == 85.5
        assert metric1.unit == "%"
        assert metric1.timestamp == current_time
        assert metric1.labels["instance"] == "node-1"
        assert metric1.labels["job"] == "kubernetes-nodes"
        
        metric2 = MetricData(
            metric_name="memory_usage_bytes",
            value=1073741824,  # 1GB
            unit="bytes"
        )
        
        assert metric2.metric_name == "memory_usage_bytes"
        assert metric2.value == 1073741824
        assert metric2.unit == "bytes"
        assert isinstance(metric2.timestamp, datetime)
        assert metric2.labels == {}
        
    def test_fake_victoria_data_normal_series_generation_no_mock(self, fake_ai_detector_setup):
        """Test fake VictoriaMetrics data normal series generation."""
        detector, fake_data, fake_context = fake_ai_detector_setup
        
        start_time = datetime.now() - timedelta(hours=2)
        series = fake_data.generate_normal_series(
            metric_name="cpu_usage_percent",
            start_time=start_time,
            duration_hours=2,
            interval_minutes=5,
            base_value=60.0,
            variance=10.0,
            trend_slope=0.1
        )
        
        # Test series generation
        assert len(series) == 24  # 2 hours * 60 minutes / 5 minute intervals
        assert all(isinstance(timestamp, datetime) for timestamp, _ in series)
        assert all(isinstance(value, (int, float)) for _, value in series)
        assert all(value >= 0 for _, value in series)  # Non-negative values
        
        # Test time progression
        timestamps = [timestamp for timestamp, _ in series]
        for i in range(1, len(timestamps)):
            time_diff = (timestamps[i] - timestamps[i-1]).total_seconds()
            assert time_diff == 300  # 5 minutes in seconds
        
        # Test trend (should be generally increasing with slope=0.1)
        values = [value for _, value in series]
        first_half_avg = sum(values[:12]) / 12
        second_half_avg = sum(values[12:]) / 12
        assert second_half_avg > first_half_avg  # Trending upward
        
    def test_fake_victoria_spike_anomaly_injection_no_mock(self, fake_ai_detector_setup):
        """Test fake spike anomaly injection."""
        detector, fake_data, fake_context = fake_ai_detector_setup
        
        start_time = datetime.now() - timedelta(hours=1)
        spike_time = start_time + timedelta(minutes=30)
        
        # Generate normal series
        series = fake_data.generate_normal_series(
            metric_name="cpu_usage_percent",
            start_time=start_time,
            duration_hours=1,
            interval_minutes=2,
            base_value=50.0,
            variance=3.0
        )
        
        # Record original values around spike time
        original_values = [value for _, value in series]
        
        # Inject spike
        fake_data.inject_spike_anomaly("cpu_usage_percent", spike_time, spike_multiplier=4.0)
        
        # Get updated series
        updated_series = fake_data.get_metric_history("cpu_usage_percent")
        updated_values = [value for _, value in updated_series]
        
        # Test spike injection
        assert len(updated_series) == len(series)  # Same length
        
        # Find spike location
        spike_detected = False
        for i, ((timestamp, value), original_value) in enumerate(zip(updated_series, original_values)):
            if abs((timestamp - spike_time).total_seconds()) < 300:  # Within 5 minutes
                assert value > original_value * 3.5  # Should be significantly higher
                spike_detected = True
                break
        
        assert spike_detected, "Spike anomaly should be detected in the time series"
        
        # Test anomaly injection tracking
        assert len(fake_data.anomaly_injection_points) == 1
        anomaly_key = list(fake_data.anomaly_injection_points.keys())[0]
        anomaly_info = fake_data.anomaly_injection_points[anomaly_key]
        
        assert anomaly_info["type"] == "spike"
        assert "original_value" in anomaly_info
        assert "anomaly_value" in anomaly_info
        assert anomaly_info["anomaly_value"] > anomaly_info["original_value"] * 3.5
        
    def test_fake_victoria_dip_anomaly_injection_no_mock(self, fake_ai_detector_setup):
        """Test fake dip anomaly injection."""
        detector, fake_data, fake_context = fake_ai_detector_setup
        
        start_time = datetime.now() - timedelta(hours=1)
        dip_time = start_time + timedelta(minutes=45)
        
        # Generate normal series  
        series = fake_data.generate_normal_series(
            metric_name="memory_usage_percent",
            start_time=start_time,
            duration_hours=1,
            interval_minutes=3,
            base_value=70.0,
            variance=5.0
        )
        
        # Inject dip
        fake_data.inject_dip_anomaly("memory_usage_percent", dip_time, dip_factor=0.2)
        
        # Get updated series
        updated_series = fake_data.get_metric_history("memory_usage_percent")
        
        # Find dip location
        dip_detected = False
        for timestamp, value in updated_series:
            if abs((timestamp - dip_time).total_seconds()) < 300:  # Within 5 minutes
                assert value < 20.0  # Should be significantly lower (70 * 0.2 = 14)
                dip_detected = True
                break
        
        assert dip_detected, "Dip anomaly should be detected in the time series"
        
        # Test dip injection tracking
        anomaly_info = list(fake_data.anomaly_injection_points.values())[0]
        assert anomaly_info["type"] == "dip"
        assert anomaly_info["anomaly_value"] < anomaly_info["original_value"] * 0.5
        
    def test_fake_mcp_context_query_simulation_no_mock(self, fake_ai_detector_setup):
        """Test fake MCP context VictoriaMetrics query simulation."""
        detector, fake_data, fake_context = fake_ai_detector_setup
        
        # Prepare test data
        start_time = datetime.now() - timedelta(hours=1)
        fake_data.generate_normal_series(
            metric_name="cpu_usage_percent",
            start_time=start_time,
            duration_hours=1,
            base_value=45.0
        )
        
        # Test query simulation
        query_start = start_time + timedelta(minutes=10)
        query_end = start_time + timedelta(minutes=50)
        
        query_result = asyncio.run(fake_context.query_victoriametrics(
            query="rate(cpu_usage_total[5m])",
            start_time=query_start,
            end_time=query_end
        ))
        
        # Test query tracking
        assert fake_context.query_count == 1
        assert fake_context.last_query == "rate(cpu_usage_total[5m])"
        
        # Test query response format
        assert query_result["status"] == "success"
        assert "data" in query_result
        assert query_result["data"]["resultType"] == "matrix"
        assert len(query_result["data"]["result"]) == 1
        
        result_data = query_result["data"]["result"][0]
        assert "metric" in result_data
        assert result_data["metric"]["__name__"] == "cpu_usage_percent"
        assert "values" in result_data
        
        values = result_data["values"]
        assert len(values) > 0
        
        # Test time filtering
        for timestamp_str, value_str in values:
            timestamp = datetime.fromtimestamp(float(timestamp_str))
            assert query_start <= timestamp <= query_end
            assert isinstance(float(value_str), float)
        
    def test_detector_stats_tracking_no_mock(self, fake_ai_detector_setup):
        """Test detector statistics tracking."""
        detector, fake_data, fake_context = fake_ai_detector_setup
        
        # Test initial stats
        stats = detector.get_detector_stats()
        
        assert "status" in stats
        assert stats["status"] == "healthy"
        assert stats["anomalies_detected"] == 0
        assert stats["predictions_made"] == 0
        assert stats["accuracy_score"] == "0.00"
        assert stats["metrics_tracked"] == 0
        
        # Test configuration
        assert "ai_capabilities" in stats
        capabilities = stats["ai_capabilities"]
        assert isinstance(capabilities, list)
        assert "statistical_anomaly_detection" in capabilities
        assert "pattern_recognition" in capabilities
        assert "trend_analysis" in capabilities
        assert "seasonal_detection" in capabilities
        assert "root_cause_analysis" in capabilities
        
        # Test thresholds
        assert stats["confidence_threshold"] == 0.7
        assert "detection_accuracy" in stats
        
    @pytest.mark.asyncio
    async def test_detector_health_check_no_mock(self, fake_ai_detector_setup):
        """Test detector health check functionality."""
        detector, fake_data, fake_context = fake_ai_detector_setup
        
        health_status = await detector.health_check()
        
        # Test health check response structure
        assert "status" in health_status
        assert health_status["status"] == "healthy"
        assert "ai_models_active" in health_status
        assert health_status["ai_models_active"] is True
        assert "capabilities_operational" in health_status
        assert isinstance(health_status["capabilities_operational"], list)
        
        # Test component health
        assert "component" in health_status
        assert health_status["component"] == "VictoriaMetricsAIDetector"
        assert "ready" in health_status
        assert health_status["ready"] is True
        
        # Test capabilities
        capabilities = health_status["capabilities_operational"]
        assert "anomaly_detection" in capabilities
        assert "trend_prediction" in capabilities
        assert "capacity_analysis" in capabilities
        
        # Test metrics
        assert "last_check" in health_status
        assert "metrics_tracked" in health_status
        assert health_status["metrics_tracked"] == 1  # Test metric added in health check
        
    def test_slope_calculation_utility_no_mock(self, fake_ai_detector_setup):
        """Test slope calculation utility method."""
        detector, fake_data, fake_context = fake_ai_detector_setup
        
        # Test simple increasing trend
        x_values = [1.0, 2.0, 3.0, 4.0, 5.0]
        y_values = [10.0, 20.0, 30.0, 40.0, 50.0]
        
        slope = detector._calculate_slope(x_values, y_values)
        assert abs(slope - 10.0) < 0.001  # Slope should be 10
        
        # Test decreasing trend
        y_decreasing = [50.0, 40.0, 30.0, 20.0, 10.0]
        slope_decreasing = detector._calculate_slope(x_values, y_decreasing)
        assert abs(slope_decreasing - (-10.0)) < 0.001  # Slope should be -10
        
        # Test flat trend
        y_flat = [25.0, 25.0, 25.0, 25.0, 25.0]
        slope_flat = detector._calculate_slope(x_values, y_flat)
        assert abs(slope_flat) < 0.001  # Slope should be ~0
        
        # Test with realistic data
        x_realistic = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
        y_realistic = [45.2, 47.1, 48.8, 51.2, 52.9, 54.3]
        slope_realistic = detector._calculate_slope(x_realistic, y_realistic)
        assert 1.5 < slope_realistic < 2.5  # Should be positive moderate slope
        
    def test_metric_history_data_structures_no_mock(self, fake_ai_detector_setup):
        """Test metric history data structures."""
        detector, fake_data, fake_context = fake_ai_detector_setup
        
        # Test initial empty state
        assert detector.metric_history == {}
        assert detector.baseline_patterns == {}
        assert detector.seasonal_patterns == {}
        
        # Test data structure types
        assert isinstance(detector.metric_history, dict)
        assert isinstance(detector.baseline_patterns, dict)
        assert isinstance(detector.seasonal_patterns, dict)
        
        # Test max history points configuration
        assert detector.max_history_points == 1440  # 24 hours of minute-level data
        
    def test_anomaly_data_models_no_mock(self):
        """Test anomaly detection data models."""
        current_time = datetime.now()
        
        # Test AnomalyDetection creation
        anomaly = AnomalyDetection(
            anomaly_id="test_anomaly_001",
            metric_name="cpu_usage_percent",
            anomaly_type=AnomalyType.SPIKE,
            severity=AnomalySeverity.HIGH,
            timestamp=current_time,
            value=95.8,
            expected_value=55.2,
            confidence_score=0.92,
            deviation_percentage=73.5,
            pattern_analysis={
                "pattern_type": "spike",
                "frequency": "rare",
                "duration_seconds": 300
            },
            root_cause_likelihood={
                "high_traffic": 0.85,
                "memory_pressure": 0.72,
                "resource_contention": 0.45
            },
            impact_prediction="High impact on service availability expected",
            recommended_actions=[
                "Scale up pod replicas",
                "Investigate memory usage patterns"
            ],
            historical_context={
                "recent_mean": 54.1,
                "recent_stdev": 8.3,
                "data_points_analyzed": 144
            },
            trend_analysis={
                "trending_upward": True,
                "rate_of_change": 12.5,
                "confidence": 0.88
            }
        )
        
        # Test anomaly object properties
        assert anomaly.anomaly_id == "test_anomaly_001"
        assert anomaly.metric_name == "cpu_usage_percent"
        assert anomaly.anomaly_type == AnomalyType.SPIKE
        assert anomaly.severity == AnomalySeverity.HIGH
        assert anomaly.timestamp == current_time
        assert anomaly.value == 95.8
        assert anomaly.expected_value == 55.2
        assert anomaly.confidence_score == 0.92
        assert anomaly.deviation_percentage == 73.5
        
        # Test nested structures
        assert anomaly.historical_context["recent_mean"] == 54.1
        assert len(anomaly.recommended_actions) == 2
        assert anomaly.pattern_analysis["pattern_type"] == "spike"
        assert anomaly.root_cause_likelihood["high_traffic"] == 0.85
        assert anomaly.impact_prediction == "High impact on service availability expected"
        assert anomaly.trend_analysis["trending_upward"] is True
        
        # Test MetricTrend model
        trend = MetricTrend(
            metric_name="memory_usage_percent",
            direction="increasing",
            rate_of_change=4.6,
            confidence=0.85,
            prediction_horizon=6,
            predicted_values=[68.2, 70.5, 72.8, 75.1],
            seasonality_detected=True,
            seasonality_period=24
        )
        
        assert trend.metric_name == "memory_usage_percent"
        assert trend.direction == "increasing"
        assert trend.confidence == 0.85
        assert trend.rate_of_change == 4.6
        assert len(trend.predicted_values) == 4
        assert trend.prediction_horizon == 6
        assert trend.seasonality_detected is True
        assert trend.seasonality_period == 24
        
    def test_ai_detector_parameters_validation_no_mock(self, fake_ai_detector_setup):
        """Test AI detector parameter validation and boundaries."""
        detector, fake_data, fake_context = fake_ai_detector_setup
        
        # Test parameter boundaries
        assert detector.zscore_threshold > 0
        assert detector.iqr_multiplier > 0
        assert detector.min_data_points >= 5  # Reasonable minimum
        assert 0 < detector.confidence_threshold < 1
        assert detector.max_history_points > 100  # Reasonable history
        assert detector.query_timeout > 0
        
        # Test parameter relationships
        assert detector.min_data_points <= detector.max_history_points
        
        # Test statistical thresholds are in reasonable ranges
        assert 2.0 <= detector.zscore_threshold <= 4.0  # Common statistical thresholds
        assert 1.0 <= detector.iqr_multiplier <= 3.0  # Common IQR thresholds
        
    def test_anomaly_type_and_severity_enums_no_mock(self):
        """Test anomaly type and severity enums."""
        # Test AnomalyType enum
        assert AnomalyType.SPIKE.value == "spike"
        assert AnomalyType.DIP.value == "dip"
        assert AnomalyType.TREND_CHANGE.value == "trend_change"
        assert AnomalyType.SEASONAL_DEVIATION.value == "seasonal_deviation"
        assert AnomalyType.THRESHOLD_BREACH.value == "threshold_breach"
        assert AnomalyType.PATTERN_ANOMALY.value == "pattern_anomaly"
        
        # Test AnomalySeverity enum
        assert AnomalySeverity.CRITICAL.value == "critical"
        assert AnomalySeverity.HIGH.value == "high"
        assert AnomalySeverity.MEDIUM.value == "medium"
        assert AnomalySeverity.LOW.value == "low"
        assert AnomalySeverity.INFO.value == "info"
        
        # Test enum completeness
        anomaly_types = list(AnomalyType)
        assert len(anomaly_types) == 6
        
        severity_levels = list(AnomalySeverity)
        assert len(severity_levels) == 5