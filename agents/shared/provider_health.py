"""Provider Health Management for Flash LLM Evaluator.

Real-time provider health monitoring with circuit breaker pattern,
rate limiting, cost management, and intelligent backoff strategies.

Extracted from flash_llm_evaluator.py for better modularity and testability.
"""

import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class ProviderStatus(Enum):
    """Provider circuit breaker status."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    FAILED = "failed"
    CIRCUIT_OPEN = "circuit_open"


class ProviderHealth:
    """Real-time provider health monitoring with rate limiting and cost management."""
    
    def __init__(self, provider_name: str):
        self.provider_name = provider_name
        self.status = ProviderStatus.HEALTHY
        
        # Health metrics
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.recent_response_times: List[float] = []  # Last 10 response times
        self.last_success_time = datetime.now()
        self.last_failure_time: Optional[datetime] = None
        
        # Circuit breaker settings
        self.failure_threshold = 10  # Failures needed to open circuit (완화됨: 5→10)
        self.consecutive_failures = 0
        self.circuit_open_time: Optional[datetime] = None
        self.circuit_timeout_seconds = 10  # 10 seconds timeout (Phase 2.2 optimization: 30→10) - fast recovery
        
        # Performance tracking
        self.average_response_time = 0.0
        self.error_rate = 0.0
        self.availability_score = 1.0  # 0.0 to 1.0
        
        # Phase 2: Rate Limiting & Request Management
        self.requests_per_minute = 60  # Default rate limit
        self.request_timestamps: List[datetime] = []  # Recent request times for rate limiting
        self.max_concurrent_requests = 3  # Maximum concurrent requests
        self.current_concurrent_requests = 0
        
        # Phase 2: Cost Management
        self.total_cost_usd = 0.0
        self.daily_cost_limit = 10.0  # $10 daily limit per provider
        self.cost_reset_time = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Phase 2: Backoff Strategy
        self.backoff_multiplier = 2.0  # Exponential backoff multiplier
        self.base_backoff_seconds = 1.0  # Base backoff time
        self.max_backoff_seconds = 300.0  # Maximum backoff (5 minutes)
        self.next_retry_time: Optional[datetime] = None
        
    def record_success(self, response_time_ms: float) -> None:
        """Record successful API call."""
        self.total_requests += 1
        self.successful_requests += 1
        self.consecutive_failures = 0
        self.last_success_time = datetime.now()
        
        # Update response times (keep last 10)
        self.recent_response_times.append(response_time_ms)
        if len(self.recent_response_times) > 10:
            self.recent_response_times.pop(0)
        
        # Recalculate metrics
        self._update_metrics()
        
        # Reset circuit if was open
        if self.status == ProviderStatus.CIRCUIT_OPEN:
            self.status = ProviderStatus.HEALTHY
            self.circuit_open_time = None
            
    def record_failure(self, error_type: str = "unknown") -> None:
        """Record failed API call."""
        self.total_requests += 1
        self.failed_requests += 1
        self.consecutive_failures += 1
        self.last_failure_time = datetime.now()
        
        # Update status based on failures
        if self.consecutive_failures >= self.failure_threshold:
            self.status = ProviderStatus.CIRCUIT_OPEN
            self.circuit_open_time = datetime.now()
        elif self.consecutive_failures > 2:
            self.status = ProviderStatus.DEGRADED
        
        self._update_metrics()
    
    def can_make_request(self) -> bool:
        """Phase 2: Check if provider can accept new request based on all limits."""
        current_time = datetime.now()
        
        # 1. Circuit breaker check
        if not self.is_available():
            return False
        
        # 2. Backoff check
        if self.next_retry_time and current_time < self.next_retry_time:
            return False
        
        # 3. Rate limiting check
        if not self._check_rate_limit():
            return False
        
        # 4. Concurrent request limit check
        if self.current_concurrent_requests >= self.max_concurrent_requests:
            return False
        
        # 5. Daily cost limit check
        if not self._check_cost_limit():
            return False
        
        return True
    
    def _check_rate_limit(self) -> bool:
        """Check if provider is within rate limits."""
        current_time = datetime.now()
        one_minute_ago = current_time - timedelta(minutes=1)
        
        # Clean old timestamps
        self.request_timestamps = [
            ts for ts in self.request_timestamps if ts > one_minute_ago
        ]
        
        # Check if we're under the rate limit
        return len(self.request_timestamps) < self.requests_per_minute
    
    def _check_cost_limit(self) -> bool:
        """Check if provider is within daily cost limits."""
        current_time = datetime.now()
        
        # Reset daily cost if it's a new day
        if current_time.date() > self.cost_reset_time.date():
            self.total_cost_usd = 0.0
            self.cost_reset_time = current_time.replace(hour=0, minute=0, second=0, microsecond=0)
        
        return self.total_cost_usd < self.daily_cost_limit
    
    def start_request(self, estimated_cost: float = 0.0) -> bool:
        """Start a new request if limits allow."""
        if not self.can_make_request():
            return False
        
        # Record request start
        current_time = datetime.now()
        self.request_timestamps.append(current_time)
        self.current_concurrent_requests += 1
        
        # Add estimated cost
        self.total_cost_usd += estimated_cost
        
        return True
    
    def complete_request(self, success: bool, response_time_ms: float, actual_cost: float = 0.0, error_type: str = None) -> None:
        """Complete a request and update all metrics."""
        self.current_concurrent_requests = max(0, self.current_concurrent_requests - 1)
        
        # Adjust cost if actual cost is provided
        if actual_cost > 0:
            # Remove estimated cost and add actual cost
            # This assumes start_request was called with an estimate
            pass  # Cost tracking is cumulative, so we don't need to subtract
        
        if success:
            self.record_success(response_time_ms)
            # Reset backoff on success
            self.next_retry_time = None
        else:
            self.record_failure(error_type or "unknown")
            # Set backoff time
            self._set_backoff_time()
    
    def _set_backoff_time(self) -> None:
        """Set backoff time based on consecutive failures."""
        if self.consecutive_failures <= 1:
            return  # No backoff for first failure
        
        # Exponential backoff: base_time * (multiplier ^ (failures - 1))
        backoff_seconds = min(
            self.base_backoff_seconds * (self.backoff_multiplier ** (self.consecutive_failures - 1)),
            self.max_backoff_seconds
        )
        
        self.next_retry_time = datetime.now() + timedelta(seconds=backoff_seconds)
    
    def get_backoff_remaining_seconds(self) -> float:
        """Get remaining backoff time in seconds."""
        if not self.next_retry_time:
            return 0.0
        
        remaining = (self.next_retry_time - datetime.now()).total_seconds()
        return max(0.0, remaining)
    
    def get_rate_limit_status(self) -> Dict[str, Any]:
        """Get current rate limiting status."""
        current_time = datetime.now()
        one_minute_ago = current_time - timedelta(minutes=1)
        
        # Clean old timestamps
        self.request_timestamps = [
            ts for ts in self.request_timestamps if ts > one_minute_ago
        ]
        
        return {
            "requests_last_minute": len(self.request_timestamps),
            "rate_limit": self.requests_per_minute,
            "rate_limit_available": self.requests_per_minute - len(self.request_timestamps),
            "concurrent_requests": self.current_concurrent_requests,
            "max_concurrent": self.max_concurrent_requests,
            "can_make_request": self.can_make_request(),
            "backoff_remaining_seconds": self.get_backoff_remaining_seconds()
        }
    
    def get_cost_status(self) -> Dict[str, Any]:
        """Get current cost management status."""
        return {
            "total_cost_today": round(self.total_cost_usd, 4),
            "daily_limit": self.daily_cost_limit,
            "cost_remaining": round(self.daily_cost_limit - self.total_cost_usd, 4),
            "cost_utilization_percent": round((self.total_cost_usd / self.daily_cost_limit) * 100, 1),
            "cost_limit_reached": self.total_cost_usd >= self.daily_cost_limit,
            "cost_reset_time": self.cost_reset_time.isoformat()
        }
    
    def _update_metrics(self) -> None:
        """Update calculated metrics."""
        if self.total_requests > 0:
            self.error_rate = self.failed_requests / self.total_requests
            self.availability_score = self.successful_requests / self.total_requests
            
        if self.recent_response_times:
            self.average_response_time = sum(self.recent_response_times) / len(self.recent_response_times)
    
    def is_available(self) -> bool:
        """Check if provider is available for requests."""
        if self.status == ProviderStatus.CIRCUIT_OPEN:
            # Check if circuit should be reset
            if (self.circuit_open_time and 
                datetime.now() - self.circuit_open_time > timedelta(seconds=self.circuit_timeout_seconds)):
                self.status = ProviderStatus.DEGRADED  # Try half-open state
                self.circuit_open_time = None
                return True
            return False
            
        return self.status in [ProviderStatus.HEALTHY, ProviderStatus.DEGRADED]
    
    def get_health_score(self) -> float:
        """Get overall health score (0.0 to 1.0)."""
        if not self.is_available():
            return 0.0
            
        # Weighted scoring: availability (60%) + response time (25%) + recency (15%)
        availability_component = self.availability_score * 0.6
        
        # Response time component (faster = better, normalized against 3000ms target)
        response_time_component = max(0, 1.0 - (self.average_response_time / 3000.0)) * 0.25
        
        # Recency component (recent success = better)
        time_since_success = (datetime.now() - self.last_success_time).total_seconds()
        recency_component = max(0, 1.0 - (time_since_success / 300.0)) * 0.15  # 5 min decay
        
        return min(1.0, availability_component + response_time_component + recency_component)
    
    def get_status_summary(self) -> Dict[str, Any]:
        """Get detailed status summary with Phase 2 enhancements."""
        base_summary = {
            "provider_name": self.provider_name,
            "status": self.status.value,
            "is_available": self.is_available(),
            "health_score": round(self.get_health_score(), 3),
            "total_requests": self.total_requests,
            "success_rate": round(self.availability_score * 100, 1),
            "error_rate": round(self.error_rate * 100, 1),
            "average_response_time_ms": round(self.average_response_time, 1),
            "consecutive_failures": self.consecutive_failures,
            "last_success": self.last_success_time.isoformat(),
            "last_failure": self.last_failure_time.isoformat() if self.last_failure_time else None,
            "circuit_open": self.status == ProviderStatus.CIRCUIT_OPEN,
            "circuit_open_time": self.circuit_open_time.isoformat() if self.circuit_open_time else None
        }
        
        # Phase 2: Add rate limiting and cost management status
        base_summary.update({
            "can_make_request": self.can_make_request(),
            "rate_limit_status": self.get_rate_limit_status(),
            "cost_status": self.get_cost_status()
        })
        
        return base_summary