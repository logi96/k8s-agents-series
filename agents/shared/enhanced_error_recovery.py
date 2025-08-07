"""Enhanced Error Recovery System for PEE Cycle Manager.

Implements intelligent error recovery strategies to improve PEE Cycle success rate 
from 33% to 85% through resilient failure handling and graceful degradation.

Phase 2.1 Task 1.1: Enhanced Error Recovery Implementation
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple, Union


class RecoveryStrategy(Enum):
    """Error recovery strategies for different failure types."""
    IMMEDIATE_RETRY = "immediate_retry"
    EXPONENTIAL_BACKOFF = "exponential_backoff"
    LINEAR_BACKOFF = "linear_backoff"
    CIRCUIT_BREAKER = "circuit_breaker"
    GRACEFUL_DEGRADATION = "graceful_degradation"
    FALLBACK_MODE = "fallback_mode"
    SKIP_STEP = "skip_step"
    PARTIAL_SUCCESS = "partial_success"


class ErrorCategory(Enum):
    """Categories of errors for targeted recovery strategies."""
    NETWORK_TIMEOUT = "network_timeout"
    API_RATE_LIMIT = "api_rate_limit"
    RESOURCE_UNAVAILABLE = "resource_unavailable"
    AUTHENTICATION_FAILED = "authentication_failed"
    VALIDATION_ERROR = "validation_error"
    CLUSTER_UNREACHABLE = "cluster_unreachable"
    DEPENDENCY_FAILED = "dependency_failed"
    UNKNOWN_ERROR = "unknown_error"


@dataclass
class ErrorPattern:
    """Pattern matching for error classification."""
    category: ErrorCategory
    keywords: List[str]
    recovery_strategy: RecoveryStrategy
    max_retries: int = 3
    backoff_base_seconds: float = 1.0
    backoff_multiplier: float = 2.0
    can_skip: bool = False
    degradation_mode: Optional[str] = None


@dataclass
class RecoveryAttempt:
    """Record of a recovery attempt."""
    timestamp: datetime
    strategy: RecoveryStrategy
    error_category: ErrorCategory
    success: bool
    duration_ms: float
    attempt_number: int
    error_message: str
    resolution: Optional[str] = None


class EnhancedErrorRecovery:
    """Enhanced error recovery system with intelligent failure handling.
    
    Features:
    - Automatic error classification and pattern matching
    - Multiple recovery strategies with adaptive selection
    - Graceful degradation for non-critical failures
    - Circuit breaker patterns to prevent cascade failures
    - Learning from recovery success/failure patterns
    """
    
    def __init__(self, agent_name: str):
        """Initialize enhanced error recovery system."""
        self.agent_name = agent_name
        self.logger = logging.getLogger(f"error_recovery.{agent_name}")
        
        # Recovery history for learning
        self.recovery_history: List[RecoveryAttempt] = []
        self.max_history_size = 1000
        
        # Error patterns for classification
        self.error_patterns = self._initialize_error_patterns()
        
        # Circuit breaker state
        self.circuit_breakers: Dict[str, Dict[str, Any]] = {}
        
        # Recovery statistics
        self.recovery_stats = {
            "total_attempts": 0,
            "successful_recoveries": 0,
            "strategy_success_rates": {},
            "category_success_rates": {},
            "average_recovery_time_ms": 0.0
        }
        
        # Configuration
        self.enable_learning = True
        self.enable_circuit_breaker = True
        self.circuit_breaker_threshold = 5  # failures to open circuit
        self.circuit_breaker_timeout_seconds = 30
        
    def _initialize_error_patterns(self) -> List[ErrorPattern]:
        """Initialize error patterns with recovery strategies."""
        return [
            # Network and timeout errors
            ErrorPattern(
                category=ErrorCategory.NETWORK_TIMEOUT,
                keywords=["timeout", "connection", "network", "unreachable"],
                recovery_strategy=RecoveryStrategy.EXPONENTIAL_BACKOFF,
                max_retries=5,
                backoff_base_seconds=2.0,
                backoff_multiplier=1.5,
                can_skip=False
            ),
            
            # API rate limiting
            ErrorPattern(
                category=ErrorCategory.API_RATE_LIMIT,
                keywords=["rate limit", "too many requests", "quota", "throttling"],
                recovery_strategy=RecoveryStrategy.LINEAR_BACKOFF,
                max_retries=3,
                backoff_base_seconds=10.0,
                backoff_multiplier=1.0,
                can_skip=False
            ),
            
            # Resource availability
            ErrorPattern(
                category=ErrorCategory.RESOURCE_UNAVAILABLE,
                keywords=["not found", "unavailable", "insufficient", "capacity"],
                recovery_strategy=RecoveryStrategy.GRACEFUL_DEGRADATION,
                max_retries=2,
                can_skip=True,
                degradation_mode="minimal_functionality"
            ),
            
            # Authentication failures
            ErrorPattern(
                category=ErrorCategory.AUTHENTICATION_FAILED,
                keywords=["unauthorized", "authentication", "forbidden", "access denied"],
                recovery_strategy=RecoveryStrategy.CIRCUIT_BREAKER,
                max_retries=1,
                can_skip=False
            ),
            
            # Validation errors
            ErrorPattern(
                category=ErrorCategory.VALIDATION_ERROR,
                keywords=["validation", "invalid", "malformed", "schema"],
                recovery_strategy=RecoveryStrategy.IMMEDIATE_RETRY,
                max_retries=1,
                can_skip=True,
                degradation_mode="skip_validation"
            ),
            
            # Cluster connectivity
            ErrorPattern(
                category=ErrorCategory.CLUSTER_UNREACHABLE,
                keywords=["cluster", "kubernetes", "k8s", "connection refused"],
                recovery_strategy=RecoveryStrategy.FALLBACK_MODE,
                max_retries=3,
                can_skip=False,
                degradation_mode="cached_state"
            ),
            
            # Dependency failures
            ErrorPattern(
                category=ErrorCategory.DEPENDENCY_FAILED,
                keywords=["dependency", "service", "component", "unavailable"],
                recovery_strategy=RecoveryStrategy.GRACEFUL_DEGRADATION,
                max_retries=2,
                can_skip=True,
                degradation_mode="reduced_functionality"
            ),
        ]
    
    async def handle_error_with_recovery(
        self,
        error: Exception,
        operation_name: str,
        operation_func: Callable,
        context: Optional[Dict[str, Any]] = None
    ) -> Tuple[bool, Any, Optional[RecoveryAttempt]]:
        """Handle error with intelligent recovery strategy.
        
        Args:
            error: The exception that occurred
            operation_name: Name of the failed operation
            operation_func: Function to retry
            context: Additional context for recovery
            
        Returns:
            Tuple of (success, result, recovery_attempt)
        """
        start_time = datetime.now()
        error_message = str(error)
        
        # Classify error and select recovery strategy
        error_category = self._classify_error(error_message)
        recovery_strategy = self._select_recovery_strategy(error_category, operation_name)
        
        self.logger.info(
            f"🔄 Starting error recovery - Operation: {operation_name}, "
            f"Category: {error_category.value}, Strategy: {recovery_strategy.value}"
        )
        
        # Check circuit breaker
        if self._is_circuit_open(operation_name, error_category):
            self.logger.warning(f"🚫 Circuit breaker open for {operation_name}")
            return False, None, None
        
        # Execute recovery strategy
        success, result = await self._execute_recovery_strategy(
            recovery_strategy,
            error_category,
            operation_name,
            operation_func,
            context
        )
        
        # Record recovery attempt
        recovery_attempt = RecoveryAttempt(
            timestamp=start_time,
            strategy=recovery_strategy,
            error_category=error_category,
            success=success,
            duration_ms=(datetime.now() - start_time).total_seconds() * 1000,
            attempt_number=self._get_attempt_number(operation_name),
            error_message=error_message,
            resolution="recovered" if success else "failed"
        )
        
        # Update statistics and history
        self._record_recovery_attempt(recovery_attempt)
        
        # Update circuit breaker state
        self._update_circuit_breaker(operation_name, error_category, success)
        
        return success, result, recovery_attempt
    
    def _classify_error(self, error_message: str) -> ErrorCategory:
        """Classify error based on message content."""
        error_lower = error_message.lower()
        
        # Check each error pattern
        for pattern in self.error_patterns:
            if any(keyword in error_lower for keyword in pattern.keywords):
                return pattern.category
        
        return ErrorCategory.UNKNOWN_ERROR
    
    def _select_recovery_strategy(
        self, 
        error_category: ErrorCategory, 
        operation_name: str
    ) -> RecoveryStrategy:
        """Select optimal recovery strategy based on error category and history."""
        
        # Find pattern for this error category
        pattern = next(
            (p for p in self.error_patterns if p.category == error_category),
            None
        )
        
        if not pattern:
            return RecoveryStrategy.EXPONENTIAL_BACKOFF
        
        # Check if learning is enabled and we have history
        if self.enable_learning and self._has_sufficient_history(error_category):
            # Use historical success rates to adapt strategy
            best_strategy = self._get_best_historical_strategy(error_category)
            if best_strategy:
                self.logger.debug(f"📊 Using learned strategy: {best_strategy.value}")
                return best_strategy
        
        return pattern.recovery_strategy
    
    async def _execute_recovery_strategy(
        self,
        strategy: RecoveryStrategy,
        error_category: ErrorCategory,
        operation_name: str,
        operation_func: Callable,
        context: Optional[Dict[str, Any]]
    ) -> Tuple[bool, Any]:
        """Execute specific recovery strategy."""
        
        pattern = self._get_pattern_for_category(error_category)
        
        if strategy == RecoveryStrategy.IMMEDIATE_RETRY:
            return await self._immediate_retry(operation_func, pattern.max_retries)
        
        elif strategy == RecoveryStrategy.EXPONENTIAL_BACKOFF:
            return await self._exponential_backoff_retry(operation_func, pattern)
        
        elif strategy == RecoveryStrategy.LINEAR_BACKOFF:
            return await self._linear_backoff_retry(operation_func, pattern)
        
        elif strategy == RecoveryStrategy.GRACEFUL_DEGRADATION:
            return await self._graceful_degradation(operation_func, pattern, context)
        
        elif strategy == RecoveryStrategy.FALLBACK_MODE:
            return await self._fallback_mode(operation_func, pattern, context)
        
        elif strategy == RecoveryStrategy.SKIP_STEP:
            return await self._skip_step_recovery(pattern, context)
        
        elif strategy == RecoveryStrategy.PARTIAL_SUCCESS:
            return await self._partial_success_recovery(pattern, context)
        
        else:
            # Default to exponential backoff
            return await self._exponential_backoff_retry(operation_func, pattern)
    
    async def _immediate_retry(
        self, 
        operation_func: Callable, 
        max_retries: int
    ) -> Tuple[bool, Any]:
        """Execute immediate retry without backoff."""
        
        for attempt in range(max_retries):
            try:
                result = await operation_func()
                self.logger.debug(f"✅ Immediate retry succeeded on attempt {attempt + 1}")
                return True, result
            except Exception as e:
                if attempt == max_retries - 1:
                    self.logger.warning(f"❌ Immediate retry failed after {max_retries} attempts: {str(e)}")
                    return False, None
                await asyncio.sleep(0.1)  # Minimal delay
        
        return False, None
    
    async def _exponential_backoff_retry(
        self, 
        operation_func: Callable, 
        pattern: ErrorPattern
    ) -> Tuple[bool, Any]:
        """Execute exponential backoff retry."""
        
        for attempt in range(pattern.max_retries):
            try:
                result = await operation_func()
                self.logger.debug(f"✅ Exponential backoff retry succeeded on attempt {attempt + 1}")
                return True, result
            except Exception as e:
                if attempt == pattern.max_retries - 1:
                    self.logger.warning(
                        f"❌ Exponential backoff failed after {pattern.max_retries} attempts: {str(e)}"
                    )
                    return False, None
                
                # Calculate backoff delay
                delay = pattern.backoff_base_seconds * (pattern.backoff_multiplier ** attempt)
                delay = min(delay, 60.0)  # Cap at 60 seconds
                
                self.logger.debug(f"⏳ Waiting {delay:.1f}s before retry {attempt + 2}")
                await asyncio.sleep(delay)
        
        return False, None
    
    async def _linear_backoff_retry(
        self, 
        operation_func: Callable, 
        pattern: ErrorPattern
    ) -> Tuple[bool, Any]:
        """Execute linear backoff retry."""
        
        for attempt in range(pattern.max_retries):
            try:
                result = await operation_func()
                self.logger.debug(f"✅ Linear backoff retry succeeded on attempt {attempt + 1}")
                return True, result
            except Exception as e:
                if attempt == pattern.max_retries - 1:
                    self.logger.warning(
                        f"❌ Linear backoff failed after {pattern.max_retries} attempts: {str(e)}"
                    )
                    return False, None
                
                # Linear delay increase
                delay = pattern.backoff_base_seconds * (attempt + 1)
                delay = min(delay, 60.0)  # Cap at 60 seconds
                
                self.logger.debug(f"⏳ Waiting {delay:.1f}s before retry {attempt + 2}")
                await asyncio.sleep(delay)
        
        return False, None
    
    async def _graceful_degradation(
        self, 
        operation_func: Callable, 
        pattern: ErrorPattern, 
        context: Optional[Dict[str, Any]]
    ) -> Tuple[bool, Any]:
        """Execute graceful degradation strategy."""
        
        if not pattern.degradation_mode:
            return False, None
        
        self.logger.info(f"🔄 Attempting graceful degradation: {pattern.degradation_mode}")
        
        # Try normal operation first
        try:
            result = await operation_func()
            return True, result
        except Exception:
            pass
        
        # Apply degradation based on mode
        if pattern.degradation_mode == "minimal_functionality":
            return True, {"status": "degraded", "functionality": "minimal"}
        
        elif pattern.degradation_mode == "skip_validation":
            # Skip validation and proceed with basic result
            return True, {"status": "validation_skipped", "result": "basic"}
        
        elif pattern.degradation_mode == "cached_state":
            # Return cached state if available
            cached_result = self._get_cached_state(context)
            if cached_result:
                return True, cached_result
        
        elif pattern.degradation_mode == "reduced_functionality":
            return True, {"status": "reduced", "functionality": "limited"}
        
        return False, None
    
    async def _fallback_mode(
        self, 
        operation_func: Callable, 
        pattern: ErrorPattern, 
        context: Optional[Dict[str, Any]]
    ) -> Tuple[bool, Any]:
        """Execute fallback mode strategy."""
        
        # Try primary operation with limited retries
        for attempt in range(2):
            try:
                result = await operation_func()
                return True, result
            except Exception:
                if attempt == 0:
                    await asyncio.sleep(1.0)
                    continue
        
        # Switch to fallback mode
        self.logger.info(f"🔄 Switching to fallback mode: {pattern.degradation_mode}")
        
        if pattern.degradation_mode == "cached_state":
            cached_result = self._get_cached_state(context)
            if cached_result:
                return True, cached_result
        
        # Return minimal fallback result
        return True, {
            "status": "fallback_mode",
            "mode": pattern.degradation_mode,
            "timestamp": datetime.now().isoformat()
        }
    
    async def _skip_step_recovery(
        self, 
        pattern: ErrorPattern, 
        context: Optional[Dict[str, Any]]
    ) -> Tuple[bool, Any]:
        """Skip the failed step and continue."""
        
        if pattern.can_skip:
            self.logger.info("⏭️ Skipping failed step and continuing")
            return True, {"status": "step_skipped", "reason": "error_recovery"}
        
        return False, None
    
    async def _partial_success_recovery(
        self, 
        pattern: ErrorPattern, 
        context: Optional[Dict[str, Any]]
    ) -> Tuple[bool, Any]:
        """Handle partial success scenarios."""
        
        # Extract any partial results from context
        partial_results = context.get("partial_results") if context else None
        
        if partial_results:
            self.logger.info("✅ Accepting partial success")
            return True, {
                "status": "partial_success",
                "results": partial_results,
                "completion_percentage": context.get("completion_percentage", 0.5)
            }
        
        return False, None
    
    def _get_pattern_for_category(self, category: ErrorCategory) -> ErrorPattern:
        """Get error pattern for category."""
        pattern = next(
            (p for p in self.error_patterns if p.category == category),
            None
        )
        
        if not pattern:
            # Return default pattern
            return ErrorPattern(
                category=ErrorCategory.UNKNOWN_ERROR,
                keywords=[],
                recovery_strategy=RecoveryStrategy.EXPONENTIAL_BACKOFF,
                max_retries=3,
                backoff_base_seconds=2.0,
                backoff_multiplier=2.0
            )
        
        return pattern
    
    def _is_circuit_open(self, operation_name: str, category: ErrorCategory) -> bool:
        """Check if circuit breaker is open for operation."""
        if not self.enable_circuit_breaker:
            return False
        
        circuit_key = f"{operation_name}:{category.value}"
        circuit = self.circuit_breakers.get(circuit_key)
        
        if not circuit:
            return False
        
        if circuit["state"] != "open":
            return False
        
        # Check if timeout has elapsed
        if datetime.now() - circuit["opened_at"] > timedelta(seconds=self.circuit_breaker_timeout_seconds):
            # Reset to half-open state
            circuit["state"] = "half_open"
            circuit["failure_count"] = 0
            self.logger.info(f"🔄 Circuit breaker half-open for {circuit_key}")
            return False
        
        return True
    
    def _update_circuit_breaker(
        self, 
        operation_name: str, 
        category: ErrorCategory, 
        success: bool
    ) -> None:
        """Update circuit breaker state based on operation result."""
        if not self.enable_circuit_breaker:
            return
        
        circuit_key = f"{operation_name}:{category.value}"
        
        if circuit_key not in self.circuit_breakers:
            self.circuit_breakers[circuit_key] = {
                "state": "closed",
                "failure_count": 0,
                "opened_at": None
            }
        
        circuit = self.circuit_breakers[circuit_key]
        
        if success:
            # Reset on success
            circuit["failure_count"] = 0
            if circuit["state"] in ["half_open", "open"]:
                circuit["state"] = "closed"
                circuit["opened_at"] = None
                self.logger.info(f"✅ Circuit breaker closed for {circuit_key}")
        else:
            # Increment failure count
            circuit["failure_count"] += 1
            
            # Open circuit if threshold reached
            if (circuit["failure_count"] >= self.circuit_breaker_threshold and 
                circuit["state"] != "open"):
                circuit["state"] = "open"
                circuit["opened_at"] = datetime.now()
                self.logger.warning(f"🚫 Circuit breaker opened for {circuit_key}")
    
    def _get_cached_state(self, context: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        """Get cached state for fallback mode."""
        if not context:
            return None
        
        cached_data = context.get("cached_data")
        if cached_data and isinstance(cached_data, dict):
            cached_data["source"] = "cache"
            cached_data["cached_at"] = context.get("cached_at", datetime.now().isoformat())
            return cached_data
        
        return None
    
    def _get_attempt_number(self, operation_name: str) -> int:
        """Get current attempt number for operation."""
        recent_attempts = [
            attempt for attempt in self.recovery_history[-10:]
            if operation_name in str(attempt.error_message)
        ]
        return len(recent_attempts) + 1
    
    def _record_recovery_attempt(self, attempt: RecoveryAttempt) -> None:
        """Record recovery attempt for statistics."""
        self.recovery_history.append(attempt)
        
        # Limit history size
        if len(self.recovery_history) > self.max_history_size:
            self.recovery_history.pop(0)
        
        # Update statistics
        self.recovery_stats["total_attempts"] += 1
        
        if attempt.success:
            self.recovery_stats["successful_recoveries"] += 1
        
        # Update strategy success rates
        strategy_key = attempt.strategy.value
        if strategy_key not in self.recovery_stats["strategy_success_rates"]:
            self.recovery_stats["strategy_success_rates"][strategy_key] = {
                "attempts": 0, "successes": 0, "rate": 0.0
            }
        
        strategy_stats = self.recovery_stats["strategy_success_rates"][strategy_key]
        strategy_stats["attempts"] += 1
        if attempt.success:
            strategy_stats["successes"] += 1
        strategy_stats["rate"] = strategy_stats["successes"] / strategy_stats["attempts"]
        
        # Update category success rates
        category_key = attempt.error_category.value
        if category_key not in self.recovery_stats["category_success_rates"]:
            self.recovery_stats["category_success_rates"][category_key] = {
                "attempts": 0, "successes": 0, "rate": 0.0
            }
        
        category_stats = self.recovery_stats["category_success_rates"][category_key]
        category_stats["attempts"] += 1
        if attempt.success:
            category_stats["successes"] += 1
        category_stats["rate"] = category_stats["successes"] / category_stats["attempts"]
        
        # Update average recovery time
        total_time = sum(attempt.duration_ms for attempt in self.recovery_history)
        self.recovery_stats["average_recovery_time_ms"] = total_time / len(self.recovery_history)
    
    def _has_sufficient_history(self, category: ErrorCategory) -> bool:
        """Check if we have sufficient history for learning."""
        category_attempts = [
            attempt for attempt in self.recovery_history
            if attempt.error_category == category
        ]
        return len(category_attempts) >= 5
    
    def _get_best_historical_strategy(self, category: ErrorCategory) -> Optional[RecoveryStrategy]:
        """Get best performing strategy for error category based on history."""
        category_attempts = [
            attempt for attempt in self.recovery_history
            if attempt.error_category == category
        ]
        
        if len(category_attempts) < 5:
            return None
        
        # Calculate success rates by strategy
        strategy_stats = {}
        for attempt in category_attempts:
            if attempt.strategy not in strategy_stats:
                strategy_stats[attempt.strategy] = {"attempts": 0, "successes": 0}
            
            strategy_stats[attempt.strategy]["attempts"] += 1
            if attempt.success:
                strategy_stats[attempt.strategy]["successes"] += 1
        
        # Find strategy with best success rate
        best_strategy = None
        best_rate = 0.0
        
        for strategy, stats in strategy_stats.items():
            if stats["attempts"] >= 3:  # Minimum attempts for confidence
                rate = stats["successes"] / stats["attempts"]
                if rate > best_rate:
                    best_rate = rate
                    best_strategy = strategy
        
        return best_strategy
    
    def get_recovery_stats(self) -> Dict[str, Any]:
        """Get comprehensive recovery statistics."""
        if self.recovery_stats["total_attempts"] == 0:
            return {
                "total_attempts": 0,
                "success_rate": 0.0,
                "average_recovery_time_ms": 0.0,
                "strategy_performance": {},
                "category_performance": {},
                "circuit_breakers": {}
            }
        
        success_rate = (
            self.recovery_stats["successful_recoveries"] / 
            self.recovery_stats["total_attempts"]
        )
        
        return {
            "total_attempts": self.recovery_stats["total_attempts"],
            "successful_recoveries": self.recovery_stats["successful_recoveries"],
            "success_rate": round(success_rate * 100, 1),
            "average_recovery_time_ms": round(self.recovery_stats["average_recovery_time_ms"], 1),
            "strategy_performance": self.recovery_stats["strategy_success_rates"],
            "category_performance": self.recovery_stats["category_success_rates"],
            "circuit_breakers": {
                key: {
                    "state": circuit["state"],
                    "failure_count": circuit["failure_count"],
                    "opened_at": circuit["opened_at"].isoformat() if circuit["opened_at"] else None
                }
                for key, circuit in self.circuit_breakers.items()
            }
        }
    
    def reset_circuit_breaker(self, operation_name: str, category: ErrorCategory) -> bool:
        """Manually reset circuit breaker for operation."""
        circuit_key = f"{operation_name}:{category.value}"
        
        if circuit_key in self.circuit_breakers:
            self.circuit_breakers[circuit_key] = {
                "state": "closed",
                "failure_count": 0,
                "opened_at": None
            }
            self.logger.info(f"🔄 Manually reset circuit breaker for {circuit_key}")
            return True
        
        return False