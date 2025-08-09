"""PEE Metrics Collector - Performance Tracking & Statistics Engine.

Extracted from 2,105-line monolith pee_cycle_manager.py for maintainability.
Handles metrics collection, performance tracking, and statistical analysis.

Phase 6A: Clean Architecture refactoring for intelligent agent system.
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from .pee_interfaces import PEEMetricsCollector
from .pee_models import PEECycleState, PEEPhase


class DefaultPEEMetricsCollector(PEEMetricsCollector):
    """Default implementation of PEE Metrics Collector."""
    
    def __init__(self):
        """Initialize Metrics Collector."""
        self.logger = logging.getLogger(__name__)
        
        # Core metrics
        self.cycle_metrics = {
            "total_cycles": 0,
            "successful_cycles": 0,
            "failed_cycles": 0,
            "avg_cycle_duration_ms": 0.0,
            "cycles_by_type": {}
        }
        
        # Phase performance tracking
        self.phase_metrics = {
            phase: {
                "executions": 0,
                "successes": 0,
                "failures": 0,
                "avg_duration_ms": 0.0,
                "total_duration_ms": 0.0
            } for phase in PEEPhase
        }
        
        # Recent cycles for analysis
        self.recent_cycles = []
        self.max_recent_cycles = 10
    
    def update_cycle_metrics(self, cycle_state: PEECycleState) -> None:
        """Update metrics based on cycle execution."""
        self.cycle_metrics["total_cycles"] += 1
        
        if cycle_state.success:
            self.cycle_metrics["successful_cycles"] += 1
        else:
            self.cycle_metrics["failed_cycles"] += 1
        
        # Update average duration
        duration = cycle_state.total_duration_ms
        if duration > 0:
            total_cycles = self.cycle_metrics["total_cycles"]
            current_avg = self.cycle_metrics["avg_cycle_duration_ms"]
            self.cycle_metrics["avg_cycle_duration_ms"] = (
                (current_avg * (total_cycles - 1) + duration) / total_cycles
            )
        
        # Track by plan type if available
        if cycle_state.plan and cycle_state.plan.plan_type:
            plan_type = cycle_state.plan.plan_type.value
            if plan_type not in self.cycle_metrics["cycles_by_type"]:
                self.cycle_metrics["cycles_by_type"][plan_type] = 0
            self.cycle_metrics["cycles_by_type"][plan_type] += 1
        
        # Add to recent cycles
        cycle_summary = {
            "cycle_id": cycle_state.cycle_id,
            "success": cycle_state.success,
            "duration_ms": duration,
            "phase_reached": cycle_state.current_phase.value,
            "timestamp": datetime.now().isoformat()
        }
        
        self.recent_cycles.append(cycle_summary)
        if len(self.recent_cycles) > self.max_recent_cycles:
            self.recent_cycles.pop(0)
    
    def record_phase_performance(
        self,
        phase: PEEPhase,
        duration_ms: float,
        success: bool,
        error_type: Optional[str] = None
    ) -> None:
        """Record performance metrics for individual phases."""
        metrics = self.phase_metrics[phase]
        
        metrics["executions"] += 1
        metrics["total_duration_ms"] += duration_ms
        
        if success:
            metrics["successes"] += 1
        else:
            metrics["failures"] += 1
        
        # Update average duration
        metrics["avg_duration_ms"] = (
            metrics["total_duration_ms"] / metrics["executions"]
        )
    
    def record_retry_success(self, error_type: str, retry_strategy: str) -> None:
        """Record successful retry events."""
        # Simple implementation - could be enhanced with detailed tracking
        self.logger.debug(f"Retry success recorded: {error_type} -> {retry_strategy}")
    
    def get_cycle_stats(self) -> Dict[str, Any]:
        """Get comprehensive PEE cycle statistics."""
        return {
            "cycle_metrics": self.cycle_metrics.copy(),
            "phase_metrics": {
                phase.value: metrics.copy() 
                for phase, metrics in self.phase_metrics.items()
            },
            "performance_summary": {
                "success_rate": (
                    self.cycle_metrics["successful_cycles"] / 
                    max(self.cycle_metrics["total_cycles"], 1)
                ),
                "avg_duration_seconds": self.cycle_metrics["avg_cycle_duration_ms"] / 1000.0,
                "most_active_phase": self._get_most_active_phase(),
                "bottleneck_phase": self._get_bottleneck_phase()
            }
        }
    
    def get_recent_cycles(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Get recent cycle summaries."""
        return self.recent_cycles[-limit:] if self.recent_cycles else []
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of metrics system."""
        try:
            return {
                "status": "healthy",
                "component": "PEEMetricsCollector",
                "cycles_tracked": self.cycle_metrics["total_cycles"],
                "recent_activity": len(self.recent_cycles),
                "last_check": datetime.now().isoformat(),
                "ready": True
            }
        except Exception as e:
            return {
                "status": "unhealthy", 
                "component": "PEEMetricsCollector",
                "error": str(e),
                "ready": False
            }
    
    def _get_most_active_phase(self) -> str:
        """Get the most frequently executed phase."""
        if not self.phase_metrics:
            return "none"
        
        most_active = max(
            self.phase_metrics.items(),
            key=lambda x: x[1]["executions"]
        )
        return most_active[0].value
    
    def _get_bottleneck_phase(self) -> str:
        """Get the phase with highest average duration."""
        if not self.phase_metrics:
            return "none"
        
        bottleneck = max(
            self.phase_metrics.items(),
            key=lambda x: x[1]["avg_duration_ms"]
        )
        return bottleneck[0].value