"""PEE Error & Retry Manager - Intelligent Error Recovery System.

Extracted from 2,105-line monolith pee_cycle_manager.py for maintainability.
Handles error classification, adaptive retry strategies, and circuit breaker patterns.

Phase 6A: Clean Architecture refactoring for intelligent agent system.
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from .cluster_state_models import ClusterState
from .pee_interfaces import PEEErrorRetryManager
from .pee_models import PEEPhase


class DefaultPEEErrorRetryManager(PEEErrorRetryManager):
    """Default implementation of PEE Error & Retry Manager.
    
    Provides intelligent error handling with:
    - Advanced error classification and categorization
    - Adaptive retry strategies with exponential backoff
    - Circuit breaker pattern for cascading failure prevention
    - Error statistics and pattern analysis
    - Context-aware recovery strategies
    """
    
    def __init__(self):
        """Initialize Error & Retry Manager."""
        self.logger = logging.getLogger(__name__)
        
        # Error classification patterns
        self.error_patterns = {
            "network": [
                r"connection.*timeout", r"network.*unreachable", r"dns.*resolution",
                r"connection.*refused", r"socket.*timeout", r"http.*timeout"
            ],
            "authentication": [
                r"unauthorized", r"forbidden", r"authentication.*failed",
                r"invalid.*token", r"credential.*invalid", r"permission.*denied"
            ],
            "resource": [
                r"not.*found", r"resource.*unavailable", r"insufficient.*capacity",
                r"quota.*exceeded", r"limit.*reached", r"resource.*busy"
            ],
            "kubernetes": [
                r"kubectl.*failed", r"api.*server.*unavailable", r"etcd.*error",
                r"kubelet.*not.*ready", r"node.*not.*ready", r"pod.*failed"
            ],
            "temporary": [
                r"temporary.*failure", r"service.*unavailable", r"try.*again",
                r"timeout", r"busy", r"rate.*limit"
            ],
            "configuration": [
                r"invalid.*config", r"syntax.*error", r"malformed",
                r"schema.*validation", r"configuration.*error"
            ],
            "system": [
                r"out.*of.*memory", r"disk.*full", r"cpu.*overload",
                r"system.*overload", r"resource.*exhausted"
            ]
        }
        
        # Retry strategies configuration
        self.retry_strategies = {
            "exponential_backoff": {
                "base_delay": 2,
                "max_delay": 300,
                "multiplier": 2.0,
                "jitter": True
            },
            "linear_backoff": {
                "base_delay": 5,
                "max_delay": 120,
                "increment": 5,
                "jitter": False
            },
            "immediate_retry": {
                "base_delay": 0,
                "max_delay": 5,
                "multiplier": 1.0,
                "jitter": False
            },
            "aggressive_retry": {
                "base_delay": 1,
                "max_delay": 60,
                "multiplier": 1.5,
                "jitter": True
            }
        }
        
        # Circuit breaker state
        self.circuit_breakers = {}  # error_type -> {state, failure_count, last_failure_time}
        self.circuit_breaker_config = {
            "failure_threshold": 5,
            "timeout_seconds": 300,  # 5 minutes
            "success_threshold": 3
        }
        
        # Error statistics
        self.error_stats = {
            "total_errors": 0,
            "errors_by_type": {},
            "errors_by_phase": {},
            "retry_success_rate": {},
            "circuit_breaker_trips": 0
        }
        
        # Retry success tracking
        self.retry_tracking = {
            "total_retries": 0,
            "successful_retries": 0,
            "failed_retries": 0,
            "strategy_success_rate": {}
        }
    
    def classify_error(self, error_message: str) -> Tuple[str, Dict[str, Any]]:
        """Classify error type and determine handling strategy."""
        import re
        
        error_lower = error_message.lower()
        error_context = {
            "original_message": error_message,
            "classification_timestamp": datetime.now().isoformat(),
            "matched_patterns": []
        }
        
        # Score each error type based on pattern matching
        type_scores = {}
        
        for error_type, patterns in self.error_patterns.items():
            score = 0
            matches = []
            
            for pattern in patterns:
                if re.search(pattern, error_lower):
                    score += 1
                    matches.append(pattern)
            
            if score > 0:
                type_scores[error_type] = score
                error_context["matched_patterns"].extend(matches)
        
        # Determine primary error type
        if type_scores:
            primary_type = max(type_scores.keys(), key=lambda k: type_scores[k])
            confidence = type_scores[primary_type] / len(self.error_patterns[primary_type])
        else:
            primary_type = "unknown"
            confidence = 0.0
        
        # Enrich context with classification details
        error_context.update({
            "primary_type": primary_type,
            "confidence": confidence,
            "all_matches": type_scores,
            "severity": self._assess_error_severity(primary_type, error_message),
            "recoverability": self._assess_error_recoverability(primary_type),
            "urgency": self._assess_error_urgency(primary_type, error_message)
        })
        
        # Update error statistics
        self._update_error_classification_stats(primary_type)
        
        self.logger.debug(
            f"Error classified as '{primary_type}' with {confidence:.2f} confidence: "
            f"{error_message[:100]}..."
        )
        
        return primary_type, error_context
    
    def calculate_backoff_delay(
        self, 
        retry_count: int, 
        strategy: str, 
        base_delay: int = 5
    ) -> float:
        """Calculate adaptive backoff delay for retries."""
        strategy_config = self.retry_strategies.get(strategy, self.retry_strategies["exponential_backoff"])
        
        base_delay = strategy_config.get("base_delay", base_delay)
        max_delay = strategy_config.get("max_delay", 300)
        
        if strategy == "exponential_backoff":
            multiplier = strategy_config.get("multiplier", 2.0)
            delay = base_delay * (multiplier ** retry_count)
        elif strategy == "linear_backoff":
            increment = strategy_config.get("increment", 5)
            delay = base_delay + (increment * retry_count)
        elif strategy == "immediate_retry":
            delay = 0
        elif strategy == "aggressive_retry":
            multiplier = strategy_config.get("multiplier", 1.5)
            delay = base_delay * (multiplier ** retry_count)
        else:
            # Default exponential backoff
            delay = base_delay * (2 ** retry_count)
        
        # Apply maximum delay limit
        delay = min(delay, max_delay)
        
        # Add jitter if configured
        if strategy_config.get("jitter", False):
            import random
            jitter_range = delay * 0.1  # 10% jitter
            delay += random.uniform(-jitter_range, jitter_range)
        
        return max(0.1, delay)  # Minimum 0.1 second delay
    
    def select_retry_strategy(
        self,
        error_type: str,
        failed_phase: PEEPhase,
        retry_count: int,
        cluster_state: ClusterState
    ) -> str:
        """Select optimal retry strategy based on error and context."""
        # Strategy selection based on error type
        strategy_map = {
            "network": "exponential_backoff",
            "temporary": "aggressive_retry", 
            "resource": "linear_backoff",
            "kubernetes": "exponential_backoff",
            "authentication": "immediate_retry",  # Often credential refresh helps
            "configuration": "immediate_retry",   # No point in waiting for config errors
            "system": "linear_backoff",          # System issues may need time
            "unknown": "exponential_backoff"
        }
        
        base_strategy = strategy_map.get(error_type, "exponential_backoff")
        
        # Adjust strategy based on retry count
        if retry_count > 3:
            # Switch to more conservative approach after multiple failures
            if base_strategy == "aggressive_retry":
                base_strategy = "exponential_backoff"
            elif base_strategy == "immediate_retry":
                base_strategy = "linear_backoff"
        
        # Adjust strategy based on phase
        if failed_phase == PEEPhase.EXECUTING:
            # Execution failures are more critical, use conservative approach
            if base_strategy == "immediate_retry":
                base_strategy = "exponential_backoff"
        elif failed_phase == PEEPhase.PLANNING:
            # Planning failures might be immediate (config issues)
            if base_strategy == "exponential_backoff" and error_type == "configuration":
                base_strategy = "immediate_retry"
        
        # Consider cluster state
        if cluster_state and len(cluster_state.nodes) < 2:
            # Single node cluster - be more conservative
            base_strategy = "exponential_backoff"
        
        self.logger.info(
            f"Selected retry strategy '{base_strategy}' for error_type='{error_type}', "
            f"phase='{failed_phase.value}', retry_count={retry_count}"
        )
        
        return base_strategy
    
    def is_circuit_breaker_open(self, error_type: str) -> bool:
        """Check if circuit breaker is open for given error type."""
        breaker = self.circuit_breakers.get(error_type)
        if not breaker:
            return False
        
        config = self.circuit_breaker_config
        
        # Check if circuit breaker should be reset
        if breaker["state"] == "open":
            time_since_failure = time.time() - breaker["last_failure_time"]
            if time_since_failure > config["timeout_seconds"]:
                # Move to half-open state
                breaker["state"] = "half_open"
                self.logger.info(f"Circuit breaker for '{error_type}' moved to half-open state")
                return False
            return True
        
        return False
    
    def update_error_stats(self, error_type: str, failed_phase: PEEPhase) -> None:
        """Update error statistics for monitoring and analysis."""
        self.error_stats["total_errors"] += 1
        
        # Update by error type
        if error_type not in self.error_stats["errors_by_type"]:
            self.error_stats["errors_by_type"][error_type] = 0
        self.error_stats["errors_by_type"][error_type] += 1
        
        # Update by phase
        phase_name = failed_phase.value
        if phase_name not in self.error_stats["errors_by_phase"]:
            self.error_stats["errors_by_phase"][phase_name] = 0
        self.error_stats["errors_by_phase"][phase_name] += 1
        
        # Update circuit breaker
        self._update_circuit_breaker(error_type)
        
        self.logger.debug(f"Updated error stats - Type: {error_type}, Phase: {phase_name}")
    
    def record_retry_attempt(self, error_type: str, strategy: str, success: bool) -> None:
        """Record retry attempt for success rate tracking."""
        self.retry_tracking["total_retries"] += 1
        
        if success:
            self.retry_tracking["successful_retries"] += 1
            self._record_circuit_breaker_success(error_type)
        else:
            self.retry_tracking["failed_retries"] += 1
        
        # Update strategy-specific success rate
        strategy_key = f"{error_type}_{strategy}"
        if strategy_key not in self.retry_tracking["strategy_success_rate"]:
            self.retry_tracking["strategy_success_rate"][strategy_key] = {"attempts": 0, "successes": 0}
        
        tracking = self.retry_tracking["strategy_success_rate"][strategy_key]
        tracking["attempts"] += 1
        if success:
            tracking["successes"] += 1
    
    def get_error_statistics(self) -> Dict[str, Any]:
        """Get comprehensive error statistics."""
        # Calculate overall retry success rate
        total_retries = self.retry_tracking["total_retries"]
        overall_success_rate = 0.0
        if total_retries > 0:
            overall_success_rate = self.retry_tracking["successful_retries"] / total_retries
        
        # Calculate strategy-specific success rates
        strategy_rates = {}
        for strategy_key, data in self.retry_tracking["strategy_success_rate"].items():
            if data["attempts"] > 0:
                rate = data["successes"] / data["attempts"]
                strategy_rates[strategy_key] = {
                    "success_rate": rate,
                    "attempts": data["attempts"],
                    "successes": data["successes"]
                }
        
        return {
            "error_statistics": self.error_stats.copy(),
            "retry_statistics": {
                "total_retries": total_retries,
                "successful_retries": self.retry_tracking["successful_retries"],
                "failed_retries": self.retry_tracking["failed_retries"],
                "overall_success_rate": overall_success_rate,
                "strategy_success_rates": strategy_rates
            },
            "circuit_breaker_status": self._get_circuit_breaker_status(),
            "recommendations": self._generate_error_recommendations()
        }
    
    def reset_circuit_breaker(self, error_type: str) -> bool:
        """Manually reset circuit breaker for specific error type."""
        if error_type in self.circuit_breakers:
            self.circuit_breakers[error_type] = {
                "state": "closed",
                "failure_count": 0,
                "last_failure_time": 0,
                "success_count": 0
            }
            self.logger.info(f"Circuit breaker for '{error_type}' manually reset")
            return True
        return False
    
    def get_retry_recommendations(self, error_type: str, retry_count: int) -> List[str]:
        """Get specific retry recommendations based on error analysis."""
        recommendations = []
        
        # Basic recommendations based on error type
        if error_type == "network":
            recommendations.extend([
                "Check network connectivity to Kubernetes API server",
                "Verify DNS resolution for cluster endpoints",
                "Consider increasing network timeout settings"
            ])
        elif error_type == "authentication":
            recommendations.extend([
                "Refresh authentication credentials",
                "Verify RBAC permissions for the operation",
                "Check if service account token is valid"
            ])
        elif error_type == "resource":
            recommendations.extend([
                "Check cluster resource availability",
                "Review resource quotas and limits",
                "Consider scaling cluster capacity"
            ])
        elif error_type == "kubernetes":
            recommendations.extend([
                "Verify Kubernetes API server status",
                "Check cluster node health",
                "Review cluster events for issues"
            ])
        elif error_type == "temporary":
            recommendations.extend([
                "Wait for temporary condition to resolve",
                "Check system load and capacity",
                "Monitor for service recovery"
            ])
        
        # Retry-count specific recommendations
        if retry_count > 3:
            recommendations.append("Consider manual intervention - multiple retries failed")
        elif retry_count > 1:
            recommendations.append("Pattern indicates persistent issue - investigate root cause")
        
        # Circuit breaker recommendations
        if self.is_circuit_breaker_open(error_type):
            recommendations.append(f"Circuit breaker open for {error_type} - consider alternative approach")
        
        return recommendations
    
    # Private helper methods
    
    def _assess_error_severity(self, error_type: str, error_message: str) -> str:
        """Assess error severity level."""
        high_severity_keywords = ["critical", "fatal", "emergency", "disaster"]
        medium_severity_keywords = ["error", "failed", "timeout", "unavailable"]
        
        error_lower = error_message.lower()
        
        if any(keyword in error_lower for keyword in high_severity_keywords):
            return "high"
        elif error_type in ["system", "kubernetes", "authentication"]:
            return "high"
        elif any(keyword in error_lower for keyword in medium_severity_keywords):
            return "medium"
        elif error_type in ["temporary", "network"]:
            return "medium"
        else:
            return "low"
    
    def _assess_error_recoverability(self, error_type: str) -> str:
        """Assess how recoverable the error is."""
        recoverable_types = ["temporary", "network", "resource"]
        partially_recoverable = ["kubernetes", "system"]
        non_recoverable = ["configuration", "authentication"]
        
        if error_type in recoverable_types:
            return "high"
        elif error_type in partially_recoverable:
            return "medium"
        elif error_type in non_recoverable:
            return "low"
        else:
            return "unknown"
    
    def _assess_error_urgency(self, error_type: str, error_message: str) -> str:
        """Assess how urgently the error needs to be addressed."""
        urgent_keywords = ["emergency", "critical", "down", "outage"]
        error_lower = error_message.lower()
        
        if any(keyword in error_lower for keyword in urgent_keywords):
            return "high"
        elif error_type in ["system", "kubernetes"]:
            return "high"
        elif error_type in ["authentication", "resource"]:
            return "medium"
        else:
            return "low"
    
    def _update_error_classification_stats(self, error_type: str) -> None:
        """Update error classification statistics."""
        if "classification_accuracy" not in self.error_stats:
            self.error_stats["classification_accuracy"] = {}
        
        if error_type not in self.error_stats["classification_accuracy"]:
            self.error_stats["classification_accuracy"][error_type] = 0
        
        self.error_stats["classification_accuracy"][error_type] += 1
    
    def _update_circuit_breaker(self, error_type: str) -> None:
        """Update circuit breaker state based on error."""
        if error_type not in self.circuit_breakers:
            self.circuit_breakers[error_type] = {
                "state": "closed",
                "failure_count": 0,
                "last_failure_time": 0,
                "success_count": 0
            }
        
        breaker = self.circuit_breakers[error_type]
        breaker["failure_count"] += 1
        breaker["last_failure_time"] = time.time()
        breaker["success_count"] = 0  # Reset success count on failure
        
        config = self.circuit_breaker_config
        
        # Check if circuit breaker should open
        if (breaker["state"] == "closed" and 
            breaker["failure_count"] >= config["failure_threshold"]):
            breaker["state"] = "open"
            self.error_stats["circuit_breaker_trips"] += 1
            self.logger.warning(
                f"Circuit breaker opened for error type '{error_type}' "
                f"after {breaker['failure_count']} failures"
            )
    
    def _record_circuit_breaker_success(self, error_type: str) -> None:
        """Record successful operation for circuit breaker."""
        if error_type not in self.circuit_breakers:
            return
        
        breaker = self.circuit_breakers[error_type]
        breaker["success_count"] += 1
        
        config = self.circuit_breaker_config
        
        # Check if circuit breaker should close (from half-open to closed)
        if (breaker["state"] == "half_open" and 
            breaker["success_count"] >= config["success_threshold"]):
            breaker["state"] = "closed"
            breaker["failure_count"] = 0
            self.logger.info(f"Circuit breaker closed for error type '{error_type}' after successful operations")
    
    def _get_circuit_breaker_status(self) -> Dict[str, Any]:
        """Get current circuit breaker status."""
        status = {}
        
        for error_type, breaker in self.circuit_breakers.items():
            status[error_type] = {
                "state": breaker["state"],
                "failure_count": breaker["failure_count"],
                "success_count": breaker["success_count"],
                "last_failure_time": breaker["last_failure_time"],
                "is_open": breaker["state"] == "open"
            }
        
        return status
    
    def _generate_error_recommendations(self) -> List[str]:
        """Generate general recommendations based on error patterns."""
        recommendations = []
        
        # Check for high error rates
        if self.error_stats["total_errors"] > 50:
            recommendations.append("High error rate detected - investigate system stability")
        
        # Check for circuit breaker trips
        if self.error_stats["circuit_breaker_trips"] > 0:
            recommendations.append("Circuit breakers have tripped - review error patterns")
        
        # Check retry success rate
        total_retries = self.retry_tracking["total_retries"]
        if total_retries > 0:
            success_rate = self.retry_tracking["successful_retries"] / total_retries
            if success_rate < 0.5:
                recommendations.append("Low retry success rate - consider adjusting retry strategies")
        
        # Check for dominant error types
        if self.error_stats["errors_by_type"]:
            most_common_error = max(
                self.error_stats["errors_by_type"].keys(),
                key=lambda k: self.error_stats["errors_by_type"][k]
            )
            count = self.error_stats["errors_by_type"][most_common_error]
            if count > self.error_stats["total_errors"] * 0.5:
                recommendations.append(
                    f"Dominant error type '{most_common_error}' ({count} occurrences) - "
                    "focus on root cause resolution"
                )
        
        return recommendations
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of error and retry system."""
        try:
            current_time = time.time()
            
            # Check circuit breaker health
            circuit_breaker_health = "healthy"
            open_breakers = [
                error_type for error_type, breaker in self.circuit_breakers.items()
                if breaker["state"] == "open"
            ]
            
            if open_breakers:
                circuit_breaker_health = "degraded"
            
            # Calculate recent error rate (last hour)
            recent_error_rate = 0
            # Implementation would track errors by timestamp
            
            return {
                "status": "healthy",
                "component": "PEEErrorRetryManager",
                "error_statistics": self.get_error_statistics(),
                "circuit_breaker_health": circuit_breaker_health,
                "open_circuit_breakers": open_breakers,
                "recent_error_rate_per_hour": recent_error_rate,
                "total_errors_handled": self.error_stats["total_errors"],
                "total_retries_processed": self.retry_tracking["total_retries"],
                "last_check": datetime.now().isoformat(),
                "ready": True
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "component": "PEEErrorRetryManager", 
                "error": str(e),
                "ready": False
            }