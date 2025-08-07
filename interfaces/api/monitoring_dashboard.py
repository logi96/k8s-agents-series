"""Real-time Performance Monitoring Dashboard API - Phase 2.3.

Provides comprehensive metrics and monitoring for K8s agent system performance.
Target: Support 3.0s response time goal with real-time visibility.
"""

import asyncio
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

# Import the enhanced collector
from agents.shared.mcp_state_collector_v2 import get_state_collector_v2


class PerformanceMetrics(BaseModel):
    """Performance metrics response model."""
    timestamp: datetime
    overview: Dict[str, Any]
    mcp_servers: Dict[str, Dict[str, float]]
    query_distribution: Dict[str, int]
    optimization: Dict[str, Any]
    alerts: List[str]


class AlertThreshold(BaseModel):
    """Alert threshold configuration."""
    response_time_ms: float = 4000.0  # Alert if > 4 seconds
    cache_hit_rate: float = 30.0  # Alert if < 30%
    success_rate: float = 90.0  # Alert if < 90%
    mcp_timeout_rate: float = 10.0  # Alert if > 10% timeouts


class HealthStatus(BaseModel):
    """System health status."""
    status: str  # "healthy", "degraded", "critical"
    response_time_ok: bool
    cache_hit_ok: bool
    success_rate_ok: bool
    mcp_servers_ok: bool
    recommendations: List[str]


class TrendData(BaseModel):
    """Trend data for visualization."""
    time_series: List[Dict[str, Any]]
    hourly_averages: Dict[str, float]
    daily_summary: Dict[str, Any]


class MonitoringDashboard:
    """Performance monitoring dashboard with alerting."""
    
    def __init__(self):
        self.router = APIRouter(prefix="/metrics", tags=["monitoring"])
        self.alert_thresholds = AlertThreshold()
        self.historical_metrics: List[Dict[str, Any]] = []
        self.max_history = 1000  # Keep last 1000 data points
        
        # Alert state tracking
        self.active_alerts: Dict[str, Dict[str, Any]] = {}
        self.alert_history: List[Dict[str, Any]] = []
        
        # Setup routes
        self._setup_routes()
    
    def _setup_routes(self):
        """Setup API routes for monitoring dashboard."""
        
        @self.router.get("/dashboard", response_model=PerformanceMetrics)
        async def get_dashboard():
            """Get real-time performance dashboard metrics."""
            collector = await get_state_collector_v2()
            metrics = collector.get_performance_metrics()
            
            # Check for alerts
            alerts = self._check_alerts(metrics)
            
            # Store historical data
            self._store_metrics(metrics)
            
            return PerformanceMetrics(
                timestamp=datetime.now(),
                overview=metrics["overview"],
                mcp_servers=metrics["mcp_servers"],
                query_distribution=metrics["query_distribution"],
                optimization=metrics["optimization"],
                alerts=alerts
            )
        
        @self.router.get("/health", response_model=HealthStatus)
        async def get_health_status():
            """Get system health status with recommendations."""
            collector = await get_state_collector_v2()
            metrics = collector.get_performance_metrics()
            
            # Evaluate health
            health = self._evaluate_health(metrics)
            
            return health
        
        @self.router.get("/trends", response_model=TrendData)
        async def get_trends(
            hours: int = Query(default=24, description="Hours of trend data to retrieve")
        ):
            """Get historical trend data for analysis."""
            trends = self._calculate_trends(hours)
            return trends
        
        @self.router.get("/cache/status")
        async def get_cache_status():
            """Get detailed cache status and statistics."""
            collector = await get_state_collector_v2()
            return collector.get_cache_status()
        
        @self.router.post("/cache/clear")
        async def clear_cache():
            """Clear all cached data."""
            collector = await get_state_collector_v2()
            collector.clear_cache()
            return {"status": "success", "message": "Cache cleared"}
        
        @self.router.get("/alerts/active")
        async def get_active_alerts():
            """Get currently active alerts."""
            return {
                "active_alerts": list(self.active_alerts.values()),
                "total_count": len(self.active_alerts)
            }
        
        @self.router.get("/alerts/history")
        async def get_alert_history(
            limit: int = Query(default=100, description="Number of historical alerts")
        ):
            """Get alert history."""
            return {
                "alerts": self.alert_history[-limit:],
                "total_count": len(self.alert_history)
            }
        
        @self.router.put("/alerts/thresholds", response_model=AlertThreshold)
        async def update_alert_thresholds(thresholds: AlertThreshold):
            """Update alert thresholds."""
            self.alert_thresholds = thresholds
            return thresholds
        
        @self.router.get("/performance/summary")
        async def get_performance_summary():
            """Get comprehensive performance summary."""
            collector = await get_state_collector_v2()
            metrics = collector.get_performance_metrics()
            
            # Calculate key performance indicators
            kpis = self._calculate_kpis(metrics)
            
            return {
                "current_performance": kpis,
                "target_goals": {
                    "response_time_ms": 3000,
                    "cache_hit_rate": 40,
                    "success_rate": 95,
                    "concurrent_capacity": 10
                },
                "achievement": self._calculate_achievement(kpis)
            }
        
        @self.router.get("/mcp/latencies")
        async def get_mcp_latencies():
            """Get detailed MCP server latency breakdown."""
            collector = await get_state_collector_v2()
            metrics = collector.get_performance_metrics()
            
            latencies = {}
            for server, stats in metrics["mcp_servers"].items():
                latencies[server] = {
                    "current_ms": stats.get("avg_latency_ms", 0),
                    "max_ms": stats.get("max_latency_ms", 0),
                    "min_ms": stats.get("min_latency_ms", 0),
                    "request_count": stats.get("request_count", 0),
                    "status": self._get_latency_status(stats.get("avg_latency_ms", 0))
                }
            
            return latencies
        
        @self.router.post("/test/simulate-load")
        async def simulate_load(
            requests: int = Query(default=10, description="Number of test requests"),
            parallel: bool = Query(default=True, description="Run requests in parallel")
        ):
            """Simulate load for performance testing."""
            collector = await get_state_collector_v2()
            
            start_time = time.time()
            results = []
            
            if parallel:
                # Parallel execution
                tasks = []
                for i in range(requests):
                    query = self._get_test_query(i)
                    task = collector.collect_cluster_state(query=query)
                    tasks.append(task)
                
                states = await asyncio.gather(*tasks, return_exceptions=True)
                
                for i, state in enumerate(states):
                    if isinstance(state, Exception):
                        results.append({"request": i, "status": "failed", "error": str(state)})
                    else:
                        results.append({
                            "request": i,
                            "status": "success",
                            "duration_ms": state.collection_duration_ms
                        })
            else:
                # Sequential execution
                for i in range(requests):
                    query = self._get_test_query(i)
                    try:
                        state = await collector.collect_cluster_state(query=query)
                        results.append({
                            "request": i,
                            "status": "success",
                            "duration_ms": state.collection_duration_ms
                        })
                    except Exception as e:
                        results.append({"request": i, "status": "failed", "error": str(e)})
            
            # Calculate statistics
            total_time = (time.time() - start_time) * 1000
            successful = sum(1 for r in results if r["status"] == "success")
            durations = [r["duration_ms"] for r in results if "duration_ms" in r]
            
            return {
                "test_summary": {
                    "total_requests": requests,
                    "successful": successful,
                    "failed": requests - successful,
                    "success_rate": f"{(successful/requests)*100:.1f}%",
                    "total_time_ms": f"{total_time:.1f}",
                    "avg_response_ms": f"{sum(durations)/len(durations):.1f}" if durations else "0",
                    "execution_mode": "parallel" if parallel else "sequential"
                },
                "results": results,
                "performance_metrics": collector.get_performance_metrics()
            }
    
    def _check_alerts(self, metrics: Dict[str, Any]) -> List[str]:
        """Check metrics against thresholds and generate alerts."""
        alerts = []
        timestamp = datetime.now()
        
        # Check response time
        avg_response = float(metrics["overview"].get("avg_response_time_ms", "0").replace("ms", ""))
        if avg_response > self.alert_thresholds.response_time_ms:
            alert = f"⚠️ High response time: {avg_response:.1f}ms (threshold: {self.alert_thresholds.response_time_ms}ms)"
            alerts.append(alert)
            self._add_alert("high_response_time", alert, timestamp)
        
        # Check cache hit rate
        cache_hit_rate = float(metrics["overview"].get("cache_hit_rate", "0%").replace("%", ""))
        if cache_hit_rate < self.alert_thresholds.cache_hit_rate:
            alert = f"⚠️ Low cache hit rate: {cache_hit_rate:.1f}% (threshold: {self.alert_thresholds.cache_hit_rate}%)"
            alerts.append(alert)
            self._add_alert("low_cache_hit", alert, timestamp)
        
        # Check MCP server health
        failed_servers = []
        for server, stats in metrics["mcp_servers"].items():
            if stats.get("avg_latency_ms", 0) > 1000:  # 1 second threshold
                failed_servers.append(server)
        
        if failed_servers:
            alert = f"🚨 Slow MCP servers: {', '.join(failed_servers)}"
            alerts.append(alert)
            self._add_alert("slow_mcp_servers", alert, timestamp)
        
        return alerts
    
    def _add_alert(self, alert_type: str, message: str, timestamp: datetime):
        """Add or update an alert."""
        alert_data = {
            "type": alert_type,
            "message": message,
            "timestamp": timestamp.isoformat(),
            "severity": self._get_alert_severity(alert_type)
        }
        
        # Update active alerts
        self.active_alerts[alert_type] = alert_data
        
        # Add to history
        self.alert_history.append(alert_data)
        if len(self.alert_history) > 1000:  # Keep last 1000 alerts
            self.alert_history = self.alert_history[-1000:]
    
    def _get_alert_severity(self, alert_type: str) -> str:
        """Determine alert severity."""
        severity_map = {
            "high_response_time": "warning",
            "low_cache_hit": "info",
            "slow_mcp_servers": "critical",
            "low_success_rate": "critical"
        }
        return severity_map.get(alert_type, "info")
    
    def _evaluate_health(self, metrics: Dict[str, Any]) -> HealthStatus:
        """Evaluate overall system health."""
        recommendations = []
        
        # Check response time
        avg_response = float(metrics["overview"].get("avg_response_time_ms", "0").replace("ms", ""))
        response_time_ok = avg_response <= self.alert_thresholds.response_time_ms
        if not response_time_ok:
            recommendations.append("Consider increasing cache TTL or reducing MCP timeout")
        
        # Check cache hit rate
        cache_hit_rate = float(metrics["overview"].get("cache_hit_rate", "0%").replace("%", ""))
        cache_hit_ok = cache_hit_rate >= self.alert_thresholds.cache_hit_rate
        if not cache_hit_ok:
            recommendations.append("Increase cache TTL for frequently accessed data")
        
        # Check success rate (simplified - would need actual success rate tracking)
        success_rate_ok = True  # Placeholder
        
        # Check MCP servers
        mcp_servers_ok = all(
            stats.get("avg_latency_ms", 0) < 1000
            for stats in metrics["mcp_servers"].values()
        )
        if not mcp_servers_ok:
            recommendations.append("Investigate slow MCP servers or network issues")
        
        # Determine overall status
        if all([response_time_ok, cache_hit_ok, success_rate_ok, mcp_servers_ok]):
            status = "healthy"
        elif any([not mcp_servers_ok, not success_rate_ok]):
            status = "critical"
        else:
            status = "degraded"
        
        return HealthStatus(
            status=status,
            response_time_ok=response_time_ok,
            cache_hit_ok=cache_hit_ok,
            success_rate_ok=success_rate_ok,
            mcp_servers_ok=mcp_servers_ok,
            recommendations=recommendations
        )
    
    def _store_metrics(self, metrics: Dict[str, Any]):
        """Store metrics for historical tracking."""
        data_point = {
            "timestamp": datetime.now().isoformat(),
            "metrics": metrics
        }
        
        self.historical_metrics.append(data_point)
        
        # Limit history size
        if len(self.historical_metrics) > self.max_history:
            self.historical_metrics = self.historical_metrics[-self.max_history:]
    
    def _calculate_trends(self, hours: int) -> TrendData:
        """Calculate trend data for the specified time period."""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        # Filter relevant data points
        relevant_data = [
            dp for dp in self.historical_metrics
            if datetime.fromisoformat(dp["timestamp"]) > cutoff_time
        ]
        
        # Calculate hourly averages
        hourly_averages = {}
        # Simplified - would need proper hourly bucketing
        
        return TrendData(
            time_series=relevant_data[-100:],  # Last 100 points
            hourly_averages=hourly_averages,
            daily_summary={
                "total_requests": len(relevant_data),
                "avg_metrics": self._calculate_average_metrics(relevant_data)
            }
        )
    
    def _calculate_average_metrics(self, data_points: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate average metrics from data points."""
        if not data_points:
            return {}
        
        # Simplified average calculation
        return {
            "avg_response_time": "N/A",
            "avg_cache_hit_rate": "N/A"
        }
    
    def _calculate_kpis(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate key performance indicators."""
        return {
            "avg_response_time_ms": float(metrics["overview"].get("avg_response_time_ms", "0").replace("ms", "")),
            "p95_response_time_ms": float(metrics["overview"].get("p95_response_time_ms", "0").replace("ms", "")),
            "cache_hit_rate": float(metrics["overview"].get("cache_hit_rate", "0%").replace("%", "")),
            "servers_utilized": len(metrics["mcp_servers"]),
            "optimization_savings_ms": metrics["optimization"].get("total_time_saved_ms", 0)
        }
    
    def _calculate_achievement(self, kpis: Dict[str, Any]) -> Dict[str, str]:
        """Calculate goal achievement percentages."""
        achievements = {}
        
        # Response time goal: 3000ms
        if kpis["avg_response_time_ms"] > 0:
            achievement = min(100, (3000 / kpis["avg_response_time_ms"]) * 100)
            achievements["response_time"] = f"{achievement:.1f}%"
        
        # Cache hit rate goal: 40%
        achievements["cache_hit_rate"] = f"{min(100, (kpis['cache_hit_rate'] / 40) * 100):.1f}%"
        
        return achievements
    
    def _get_latency_status(self, latency_ms: float) -> str:
        """Get status based on latency."""
        if latency_ms < 500:
            return "excellent"
        elif latency_ms < 1000:
            return "good"
        elif latency_ms < 2000:
            return "degraded"
        else:
            return "critical"
    
    def _get_test_query(self, index: int) -> str:
        """Get test query for load simulation."""
        test_queries = [
            "클러스터 성능 분석",
            "보안 취약점 스캔",
            "배포 상태 확인",
            "운영 로그 분석",
            "전체 상태 확인"
        ]
        return test_queries[index % len(test_queries)]


# Create dashboard instance
monitoring_dashboard = MonitoringDashboard()

# Export router for FastAPI app
dashboard_router = monitoring_dashboard.router