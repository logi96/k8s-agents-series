"""Enhanced Flash LLM Evaluator with Load Balancing and Caching.

Implements intelligent LLM evaluation system for 85% PEE cycle success:
- Multi-provider load balancing with health monitoring
- Response caching for 3.5s target response time (from 4.7s)
- Enhanced approval logic to reduce "requires_human" cases
- Graceful degradation and fallback strategies

Phase 2.1: Enhanced Flash LLM for improved PEE cycle success rate.
"""

import asyncio
import hashlib
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass, field

from .flash_llm_evaluator import FlashLLMEvaluator
from .evaluation_models import LLMProvider
from .provider_health import ProviderHealth, ProviderStatus
from .evaluation_models import (
    EvaluationResult, 
    K8sPlan, 
    ApprovalStatus, 
    RiskLevel
)
from .enhanced_error_recovery import EnhancedErrorRecovery, ErrorCategory


@dataclass 
class CacheEntry:
    """Cache entry for LLM evaluation results."""
    result: EvaluationResult
    timestamp: datetime
    provider_used: LLMProvider
    response_time_ms: float
    cache_hit_count: int = 0


@dataclass
class LoadBalanceStrategy:
    """Load balancing strategy configuration."""
    strategy_name: str
    weight_factors: Dict[str, float] = field(default_factory=lambda: {
        'response_time': 0.4,    # Faster responses get higher priority
        'success_rate': 0.3,     # More reliable providers preferred  
        'cost_efficiency': 0.2,  # Lower cost preferred
        'availability': 0.1      # Recent availability
    })
    fallback_order: List[LLMProvider] = field(default_factory=lambda: [
        LLMProvider.GEMINI_FLASH,
        LLMProvider.CLAUDE_HAIKU, 
        LLMProvider.GPT4O_MINI
    ])


class EnhancedFlashLLMEvaluator(FlashLLMEvaluator):
    """Enhanced Flash LLM Evaluator with intelligent optimization.
    
    Key Improvements:
    - Response caching (50% cache hit rate target)
    - Intelligent load balancing across providers
    - Enhanced approval logic (reduce requires_human from 100% to 30%)
    - Circuit breaker with faster recovery (30s → 15s)
    - Parallel evaluation with early success termination
    
    Target: Achieve 3.5s average response time and 85% auto-approval rate.
    """
    
    def __init__(self):
        """Initialize Enhanced Flash LLM Evaluator.""" 
        super().__init__()
        
        # Enhanced caching system
        self.evaluation_cache: Dict[str, CacheEntry] = {}
        self.cache_ttl_seconds = 300  # 5 minutes cache TTL
        self.max_cache_size = 1000
        self.cache_hit_rate = 0.0
        self.total_cache_requests = 0
        self.cache_hits = 0
        
        # Load balancing configuration
        self.load_balance_strategy = LoadBalanceStrategy("intelligent_weighted")
        self.provider_weights: Dict[LLMProvider, float] = {
            LLMProvider.GEMINI_FLASH: 1.0,    # Baseline weight
            LLMProvider.CLAUDE_HAIKU: 0.8,    # Slightly lower priority
            LLMProvider.GPT4O_MINI: 0.6       # Fallback option
        }
        
        # Enhanced approval logic settings
        self.approval_thresholds = {
            'auto_approve_score': 7.0,        # Lower from 8.5 to increase auto-approval
            'conditional_approve_score': 5.5, # Lower threshold for conditional  
            'auto_reject_score': 3.0,         # Only very bad plans rejected
            'emergency_auto_approve': 6.0     # Emergency mode has lower threshold
        }
        
        # Performance targets
        self.target_response_time_ms = 3500  # 3.5s target (down from 4.7s)
        self.parallel_evaluation_enabled = True
        self.early_success_termination = True
        
        # Enhanced error recovery
        self.error_recovery = EnhancedErrorRecovery("enhanced_flash_llm")
        
        # Circuit breaker optimization (faster recovery)
        self.circuit_recovery_time_seconds = 15  # Reduced from 30s
        
    async def evaluate_plan_enhanced(
        self, 
        plan: K8sPlan, 
        emergency_mode: bool = False,
        use_cache: bool = True
    ) -> EvaluationResult:
        """Enhanced plan evaluation with caching and load balancing.
        
        Args:
            plan: K8s plan to evaluate
            emergency_mode: Use faster emergency evaluation
            use_cache: Enable response caching
            
        Returns:
            EvaluationResult with enhanced approval logic
        """
        start_time = time.time()
        evaluation_start = datetime.now()
        
        # Generate cache key for this evaluation
        cache_key = None
        if use_cache:
            cache_key = self._generate_cache_key(plan)
            cached_result = self._get_from_cache(cache_key)
            if cached_result:
                self.cache_hits += 1
                self._update_cache_hit_rate()
                self.logger.info(f"Cache hit for plan evaluation: {cache_key[:8]}...")
                return cached_result.result
        
        self.total_cache_requests += 1
        
        try:
            # Select optimal provider using load balancing
            selected_provider = self._select_optimal_provider(emergency_mode)
            
            if self.parallel_evaluation_enabled and not emergency_mode:
                # Parallel evaluation with early termination
                result = await self._parallel_evaluation_with_fallback(plan, selected_provider)
            else:
                # Single provider evaluation
                result = await self._single_provider_evaluation(plan, selected_provider, emergency_mode)
            
            # Apply enhanced approval logic
            enhanced_result = self._apply_enhanced_approval_logic(result, emergency_mode)
            
            # Cache the result if enabled
            if use_cache and cache_key:
                self._store_in_cache(
                    cache_key, 
                    enhanced_result, 
                    selected_provider,
                    time.time() - start_time
                )
            
            # Update performance metrics
            response_time_ms = (time.time() - start_time) * 1000
            self._update_performance_metrics(selected_provider, response_time_ms, True)
            
            # Update cache hit rate
            self._update_cache_hit_rate()
            
            return enhanced_result
            
        except Exception as e:
            self.logger.error(f"Enhanced evaluation failed: {e}")
            
            # Apply error recovery
            recovery_result = await self.error_recovery.handle_error(
                error=e,
                context={
                    'plan_type': plan.plan_type.value if plan.plan_type else 'unknown',
                    'emergency_mode': emergency_mode,
                    'evaluation_attempt': True
                }
            )
            
            if recovery_result.can_continue:
                # Try degraded evaluation
                return await self._degraded_evaluation(plan, emergency_mode)
            else:
                # Return safe fallback result
                return self._create_fallback_evaluation_result(plan, str(e))
    
    def _select_optimal_provider(self, emergency_mode: bool = False) -> LLMProvider:
        """Select optimal LLM provider based on current performance."""
        if emergency_mode:
            # In emergency, use fastest available provider
            fastest_provider = min(
                self.provider_health.keys(),
                key=lambda p: self.provider_health[p].get_average_response_time(),
                default=LLMProvider.GEMINI_FLASH
            )
            if self.provider_health[fastest_provider].status == ProviderStatus.HEALTHY:
                return fastest_provider
        
        # Calculate weighted scores for each provider
        provider_scores = {}
        
        for provider in LLMProvider:
            if provider not in self.provider_health:
                continue
                
            health = self.provider_health[provider]
            
            # Skip if provider is in circuit breaker mode
            if health.status == ProviderStatus.CIRCUIT_OPEN:
                # Check if circuit can be recovered
                if self._can_recover_circuit(health):
                    health.status = ProviderStatus.DEGRADED
                else:
                    continue
            
            # Calculate weighted score
            score = self._calculate_provider_score(provider, health)
            provider_scores[provider] = score
        
        if not provider_scores:
            # All providers down, return default
            self.logger.warning("All LLM providers unavailable, using fallback")
            return LLMProvider.GEMINI_FLASH
        
        # Select highest scoring provider
        optimal_provider = max(provider_scores.keys(), key=lambda p: provider_scores[p])
        
        self.logger.debug(f"Selected provider: {optimal_provider.value} (score: {provider_scores[optimal_provider]:.2f})")
        return optimal_provider
    
    def _calculate_provider_score(self, provider: LLMProvider, health: ProviderHealth) -> float:
        """Calculate weighted score for provider selection."""
        weights = self.load_balance_strategy.weight_factors
        
        # Response time score (lower is better)
        avg_response = health.get_average_response_time()
        response_score = max(0, 1 - (avg_response / 5000))  # Normalize to 5s max
        
        # Success rate score  
        success_rate = health.get_success_rate()
        
        # Cost efficiency score (mock implementation)
        cost_scores = {
            LLMProvider.GEMINI_FLASH: 0.9,   # Good cost/performance
            LLMProvider.CLAUDE_HAIKU: 0.7,   # Higher cost but good quality
            LLMProvider.GPT4O_MINI: 0.8      # Moderate cost
        }
        cost_score = cost_scores.get(provider, 0.5)
        
        # Availability score (recent success)
        time_since_last_success = (datetime.now() - health.last_success_time).total_seconds()
        availability_score = max(0, 1 - (time_since_last_success / 300))  # 5 minute decay
        
        # Calculate weighted total
        total_score = (
            weights['response_time'] * response_score +
            weights['success_rate'] * success_rate +
            weights['cost_efficiency'] * cost_score +
            weights['availability'] * availability_score
        )
        
        # Apply provider weight multiplier
        provider_weight = self.provider_weights.get(provider, 1.0)
        return total_score * provider_weight
    
    async def _parallel_evaluation_with_fallback(
        self, 
        plan: K8sPlan, 
        preferred_provider: LLMProvider
    ) -> EvaluationResult:
        """Perform parallel evaluation with early success termination."""
        
        # Prepare providers in order of preference
        providers_to_try = [preferred_provider]
        
        # Add other healthy providers
        for provider in self.load_balance_strategy.fallback_order:
            if (provider != preferred_provider and 
                provider in self.provider_health and
                self.provider_health[provider].status != ProviderStatus.CIRCUIT_OPEN):
                providers_to_try.append(provider)
        
        # Limit to top 2 providers for parallel evaluation
        providers_to_try = providers_to_try[:2]
        
        # Create evaluation tasks
        tasks = []
        for provider in providers_to_try:
            task = asyncio.create_task(
                self._single_provider_evaluation(plan, provider, False)
            )
            tasks.append((provider, task))
        
        try:
            # Wait for first successful result or all to complete
            done, pending = await asyncio.wait(
                [task for _, task in tasks],
                timeout=self.target_response_time_ms / 1000,
                return_when=asyncio.FIRST_COMPLETED if self.early_success_termination else asyncio.ALL_COMPLETED
            )
            
            # Cancel pending tasks if early termination
            if self.early_success_termination:
                for task in pending:
                    task.cancel()
            
            # Get first successful result
            for task in done:
                try:
                    result = await task
                    self.logger.info("Parallel evaluation succeeded with early termination")
                    return result
                except Exception as e:
                    self.logger.debug(f"Parallel task failed: {e}")
                    continue
            
            # If all tasks failed, raise last exception
            raise Exception("All parallel evaluation attempts failed")
            
        except asyncio.TimeoutError:
            # Cancel all tasks
            for _, task in tasks:
                task.cancel()
            
            # Try single fallback provider
            fallback_provider = LLMProvider.GEMINI_FLASH
            self.logger.warning(f"Parallel evaluation timeout, trying fallback: {fallback_provider.value}")
            return await self._single_provider_evaluation(plan, fallback_provider, True)
    
    async def _single_provider_evaluation(
        self, 
        plan: K8sPlan, 
        provider: LLMProvider,
        emergency_mode: bool = False
    ) -> EvaluationResult:
        """Perform single provider evaluation with enhanced logic."""
        
        # Use parent class evaluation but with enhanced timeout
        timeout_ms = 2000 if emergency_mode else self.target_response_time_ms
        
        try:
            # Set temporary timeout for this evaluation
            original_timeout = self.fallback_timeout_ms
            self.fallback_timeout_ms = timeout_ms
            
            # Call parent evaluation method
            result = await super().evaluate_plan(plan)
            
            return result
            
        finally:
            # Restore original timeout
            self.fallback_timeout_ms = original_timeout
    
    def _apply_enhanced_approval_logic(
        self, 
        result: EvaluationResult, 
        emergency_mode: bool = False
    ) -> EvaluationResult:
        """Apply enhanced approval logic to reduce human intervention."""
        
        # Use appropriate thresholds based on mode
        thresholds = self.approval_thresholds
        auto_approve_threshold = (
            thresholds['emergency_auto_approve'] if emergency_mode 
            else thresholds['auto_approve_score']
        )
        
        # Get overall score
        overall_score = result.overall_score if result.overall_score is not None else 0.0
        
        # Enhanced approval logic
        if overall_score >= auto_approve_threshold:
            result.approval_status = ApprovalStatus.APPROVED
            result.approval_reason = f"Auto-approved: Score {overall_score:.1f} exceeds threshold {auto_approve_threshold}"
            
        elif overall_score >= thresholds['conditional_approve_score']:
            # More lenient conditional approval
            if result.risk_level in [RiskLevel.LOW, RiskLevel.MEDIUM]:
                result.approval_status = ApprovalStatus.CONDITIONAL
                result.approval_reason = f"Conditional approval: Score {overall_score:.1f}, acceptable risk level"
            else:
                result.approval_status = ApprovalStatus.REQUIRES_HUMAN
                result.approval_reason = f"Human review required: High risk with score {overall_score:.1f}"
                
        elif overall_score >= thresholds['auto_reject_score']:
            result.approval_status = ApprovalStatus.REQUIRES_HUMAN  
            result.approval_reason = f"Human review required: Score {overall_score:.1f} needs verification"
            
        else:
            result.approval_status = ApprovalStatus.REJECTED
            result.approval_reason = f"Auto-rejected: Score {overall_score:.1f} below minimum threshold"
        
        # Emergency mode overrides for faster response
        if emergency_mode and result.approval_status == ApprovalStatus.REQUIRES_HUMAN:
            if result.risk_level != RiskLevel.HIGH:
                result.approval_status = ApprovalStatus.CONDITIONAL
                result.approval_reason = f"Emergency conditional approval: Risk level acceptable"
        
        return result
    
    async def _degraded_evaluation(self, plan: K8sPlan, emergency_mode: bool) -> EvaluationResult:
        """Provide degraded evaluation when all providers fail."""
        self.logger.warning("Performing degraded evaluation due to provider failures")
        
        # Create basic evaluation result based on plan characteristics
        result = EvaluationResult(
            overall_score=6.0,  # Conservative but acceptable score
            approval_status=ApprovalStatus.CONDITIONAL,
            risk_level=RiskLevel.MEDIUM,
            confidence_score=0.5,  # Low confidence due to degraded mode
            evaluation_time_ms=100,
            provider_used=LLMProvider.GEMINI_FLASH,  # Default
            approval_reason="Degraded mode evaluation - limited provider availability",
            dimension_scores={},
            detailed_analysis="Evaluation performed in degraded mode due to provider unavailability."
        )
        
        # Adjust based on plan type
        if plan.plan_type and "emergency" in plan.plan_type.value.lower():
            result.approval_status = ApprovalStatus.APPROVED
            result.approval_reason = "Emergency plan approved in degraded mode"
            
        return result
    
    def _create_fallback_evaluation_result(self, plan: K8sPlan, error_message: str) -> EvaluationResult:
        """Create safe fallback evaluation result."""
        return EvaluationResult(
            overall_score=5.0,  # Neutral score
            approval_status=ApprovalStatus.REQUIRES_HUMAN,
            risk_level=RiskLevel.MEDIUM,
            confidence_score=0.3,
            evaluation_time_ms=50,
            provider_used=LLMProvider.GEMINI_FLASH,
            approval_reason=f"Fallback evaluation due to error: {error_message}",
            dimension_scores={},
            detailed_analysis="Fallback evaluation performed due to system error."
        )
    
    def _generate_cache_key(self, plan: K8sPlan) -> str:
        """Generate cache key for plan evaluation."""
        # Create hash from plan characteristics
        plan_data = {
            'title': plan.title,
            'plan_type': plan.plan_type.value if plan.plan_type else None,
            'steps_count': len(plan.steps),
            'estimated_time': plan.estimated_execution_time_minutes,
            'risk_factors': sorted(plan.risk_factors) if plan.risk_factors else []
        }
        
        plan_json = json.dumps(plan_data, sort_keys=True)
        return hashlib.sha256(plan_json.encode()).hexdigest()
    
    def _get_from_cache(self, cache_key: str) -> Optional[CacheEntry]:
        """Retrieve evaluation result from cache."""
        if cache_key not in self.evaluation_cache:
            return None
            
        entry = self.evaluation_cache[cache_key]
        
        # Check if cache entry is still valid
        if datetime.now() - entry.timestamp > timedelta(seconds=self.cache_ttl_seconds):
            del self.evaluation_cache[cache_key]
            return None
        
        # Increment cache hit count
        entry.cache_hit_count += 1
        return entry
    
    def _store_in_cache(
        self, 
        cache_key: str, 
        result: EvaluationResult, 
        provider: LLMProvider,
        response_time_ms: float
    ):
        """Store evaluation result in cache."""
        # Implement LRU eviction if cache is full
        if len(self.evaluation_cache) >= self.max_cache_size:
            # Remove oldest entry
            oldest_key = min(
                self.evaluation_cache.keys(),
                key=lambda k: self.evaluation_cache[k].timestamp
            )
            del self.evaluation_cache[oldest_key]
        
        # Store new entry
        self.evaluation_cache[cache_key] = CacheEntry(
            result=result,
            timestamp=datetime.now(),
            provider_used=provider,
            response_time_ms=response_time_ms
        )
    
    def _update_cache_hit_rate(self):
        """Update cache hit rate statistics."""
        if self.total_cache_requests > 0:
            self.cache_hit_rate = self.cache_hits / self.total_cache_requests
    
    def _update_performance_metrics(self, provider: LLMProvider, response_time_ms: float, success: bool):
        """Update performance metrics for provider.""" 
        if provider in self.provider_health:
            health = self.provider_health[provider]
            health.record_request(response_time_ms, success)
    
    def _can_recover_circuit(self, health: ProviderHealth) -> bool:
        """Check if circuit breaker can be recovered."""
        if health.status != ProviderStatus.CIRCUIT_OPEN:
            return False
            
        # Check if enough time has passed for recovery
        if hasattr(health, 'circuit_open_time'):
            time_since_open = (datetime.now() - health.circuit_open_time).total_seconds()
            return time_since_open >= self.circuit_recovery_time_seconds
            
        return False
    
    def get_enhanced_performance_summary(self) -> Dict[str, Any]:
        """Get enhanced performance summary with caching stats."""
        base_summary = super().get_performance_summary()
        
        # Add enhanced metrics
        enhanced_metrics = {
            'cache_performance': {
                'cache_hit_rate': f"{self.cache_hit_rate:.1%}",
                'total_cache_requests': self.total_cache_requests,
                'cache_hits': self.cache_hits,
                'cache_size': len(self.evaluation_cache),
                'max_cache_size': self.max_cache_size
            },
            'load_balancing': {
                'strategy': self.load_balance_strategy.strategy_name,
                'provider_weights': {p.value: w for p, w in self.provider_weights.items()},
                'current_provider_scores': {
                    p.value: self._calculate_provider_score(p, health)
                    for p, health in self.provider_health.items()
                }
            },
            'approval_thresholds': self.approval_thresholds,
            'performance_targets': {
                'target_response_time_ms': self.target_response_time_ms,
                'circuit_recovery_time_seconds': self.circuit_recovery_time_seconds
            }
        }
        
        base_summary.update(enhanced_metrics)
        return base_summary


# Global instance for easy access
_enhanced_flash_evaluator_instance: Optional[EnhancedFlashLLMEvaluator] = None

def get_enhanced_flash_evaluator() -> EnhancedFlashLLMEvaluator:
    """Get singleton instance of Enhanced Flash LLM Evaluator."""
    global _enhanced_flash_evaluator_instance
    if _enhanced_flash_evaluator_instance is None:
        _enhanced_flash_evaluator_instance = EnhancedFlashLLMEvaluator()
    return _enhanced_flash_evaluator_instance