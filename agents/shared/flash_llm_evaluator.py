"""Flash LLM Evaluator for Intelligent Plan Assessment.

High-speed, intelligent evaluation of K8s operation plans using multiple LLM providers
with sub-3-second response times and automatic fallback mechanisms.

Phase 1.2: Core PEE cycle component for intelligent decision making.
"""

import asyncio
import json
import logging
import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from enum import Enum

import httpx
from pydantic_settings import BaseSettings

from .cluster_state_models import ClusterState
from .evaluation_models import (
    ApprovalStatus,
    DimensionScore,
    EvaluationContext,
    EvaluationCriteria,
    EvaluationDimension,
    EvaluationPrompt,
    EvaluationResult,
    K8sPlan,
    LLMProvider,
    PlanType,
    RiskLevel,
    get_evaluation_criteria,
)


class LLMSettings(BaseSettings):
    """Settings for LLM API keys loaded from .env file."""
    
    gemini_api_key: str = ""
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    
    model_config = {
        "env_file": ".env",
        "extra": "ignore"
    }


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
        self.failure_threshold = 5  # Failures needed to open circuit
        self.consecutive_failures = 0
        self.circuit_open_time: Optional[datetime] = None
        self.circuit_timeout_seconds = 60  # 1 minute timeout
        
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


class FlashLLMEvaluator:
    """Ultra-fast LLM-powered plan evaluator for the PEE cycle.
    
    Features:
    - Multi-provider support (Gemini Flash, Claude Haiku, GPT-4o-mini)
    - Sub-3-second evaluation target
    - Automatic fallback and retry
    - Comprehensive safety assessment
    - Context-aware decision making
    - Cost optimization
    """
    
    def __init__(self):
        """Initialize Flash LLM Evaluator."""
        self.logger = logging.getLogger(__name__)
        self.project_root = Path(__file__).parent.parent.parent
        self.config_path = self.project_root / "config" / "llm-providers.json"
        
        # Load LLM settings from .env file
        try:
            self.settings = LLMSettings()
        except Exception as e:
            self.logger.warning(f"Failed to load LLM settings: {e}")
            self.settings = None
        
        # Performance targets
        self.target_response_time_ms = 3000.0  # 3 seconds
        self.fallback_timeout_ms = 8000.0  # 8 seconds per provider (optimized for complex evaluations)
        
        # Provider configuration
        self.providers: Dict[str, LLMProvider] = {}
        self.primary_provider = "gemini_flash"
        self.fallback_order = ["claude_haiku", "gpt4o_mini"]
        
        # Performance tracking
        self.total_evaluations = 0
        self.successful_evaluations = 0
        self.average_response_time = 0.0
        self.provider_stats: Dict[str, Dict[str, Any]] = {}
        
        # Phase 2: Intelligent Provider Selection
        self.provider_health: Dict[str, ProviderHealth] = {}
        self.intelligent_selection_enabled = True
        self.load_balancing_enabled = True
        
        # Evaluation prompts
        self.evaluation_prompts = self._create_evaluation_prompts()
        
        # Load configuration
        self._load_provider_config()
    
    def _load_provider_config(self) -> None:
        """Load LLM provider configuration."""
        try:
            if self.config_path.exists():
                with open(self.config_path) as f:
                    config = json.load(f)
                
                for provider_name, provider_config in config.get("providers", {}).items():
                    self.providers[provider_name] = LLMProvider(**provider_config)
                
                # Update configuration from loaded data
                if "settings" in config:
                    settings = config["settings"]
                    self.primary_provider = settings.get("primary_provider", self.primary_provider)
                    self.fallback_order = settings.get("fallback_order", self.fallback_order)
                    self.target_response_time_ms = settings.get("target_response_time_ms", self.target_response_time_ms)
            
            else:
                self.logger.warning(f"LLM provider config not found: {self.config_path}")
                self._create_default_config()
                
        except Exception as e:
            self.logger.error(f"Failed to load LLM provider config: {str(e)}")
            self._create_default_config()
    
    def _create_default_config(self) -> None:
        """Create default LLM provider configuration."""
        self.providers = {
            "gemini_flash": LLMProvider(
                name="Gemini Flash",
                model_name="gemini-1.5-flash",
                api_key_env="GEMINI_API_KEY",
                endpoint="https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent",
                avg_response_time_ms=2000.0,
                cost_per_1k_tokens=0.0005,
                accuracy_score=0.92,
                consistency_score=0.88
            ),
            "claude_haiku": LLMProvider(
                name="Claude Haiku",
                model_name="claude-3-haiku-20240307",
                api_key_env="ANTHROPIC_API_KEY",
                endpoint="https://api.anthropic.com/v1/messages",
                avg_response_time_ms=1800.0,
                cost_per_1k_tokens=0.00025,
                accuracy_score=0.90,
                consistency_score=0.92
            ),
            "gpt4o_mini": LLMProvider(
                name="GPT-4o Mini",
                model_name="gpt-4o-mini",
                api_key_env="OPENAI_API_KEY",
                endpoint="https://api.openai.com/v1/chat/completions",
                avg_response_time_ms=2500.0,
                cost_per_1k_tokens=0.0001,
                accuracy_score=0.88,
                consistency_score=0.85
            )
        }
        
        # Initialize provider health monitoring
        self._initialize_health_monitoring()
    
    def _initialize_health_monitoring(self) -> None:
        """Initialize health monitoring for all providers."""
        for provider_name in self.providers:
            self.provider_health[provider_name] = ProviderHealth(provider_name)
        
        self.logger.info(f"🔍 Initialized health monitoring for {len(self.provider_health)} providers")
    
    def _select_optimal_provider(self, emergency: bool = False) -> Optional[str]:
        """Phase 2: Intelligent provider selection with rate limiting and cost management.
        
        Selection strategy:
        1. Filter available providers (not in circuit-open state)
        2. Check rate limits, cost limits, and backoff timers
        3. For emergency: prioritize fastest available provider
        4. For normal: balance health score, cost, and performance
        5. Load balancing: distribute load across healthy providers
        """
        if not self.intelligent_selection_enabled:
            # Fallback to old behavior with basic availability check
            if self.primary_provider in self.providers:
                health = self.provider_health.get(self.primary_provider)
                if health and health.can_make_request():
                    return self.primary_provider
            return None
        
        # Get all available providers with comprehensive checks
        available_providers = []
        for provider_name, health in self.provider_health.items():
            if provider_name in self.providers and health.can_make_request():  # Phase 2: Enhanced check
                provider = self.providers[provider_name]
                health_score = health.get_health_score()
                
                available_providers.append({
                    "name": provider_name,
                    "health_score": health_score,
                    "avg_response_time": health.average_response_time,
                    "cost_per_1k_tokens": provider.cost_per_1k_tokens,
                    "accuracy_score": provider.accuracy_score,
                    "recent_successes": health.successful_requests,
                    "error_rate": health.error_rate
                })
        
        if not available_providers:
            # Phase 2: Enhanced logging with specific reasons
            blocked_reasons = []
            for provider_name, health in self.provider_health.items():
                if provider_name in self.providers:
                    if not health.is_available():
                        blocked_reasons.append(f"{provider_name}: circuit open")
                    elif health.next_retry_time and datetime.now() < health.next_retry_time:
                        blocked_reasons.append(f"{provider_name}: backoff ({health.get_backoff_remaining_seconds():.1f}s)")
                    elif not health._check_rate_limit():
                        blocked_reasons.append(f"{provider_name}: rate limited")
                    elif not health._check_cost_limit():
                        blocked_reasons.append(f"{provider_name}: cost limit reached")
                    elif health.current_concurrent_requests >= health.max_concurrent_requests:
                        blocked_reasons.append(f"{provider_name}: max concurrent")
            
            self.logger.warning(f"⚠️ No available providers found. Reasons: {', '.join(blocked_reasons)}")
            return None
        
        # Sort providers by selection criteria
        if emergency:
            # Emergency: prioritize speed and availability
            available_providers.sort(
                key=lambda p: (-p["health_score"], p["avg_response_time"], p["error_rate"])
            )
            selected = available_providers[0]["name"]
            self.logger.info(f"🚨 Emergency provider selected: {selected} (health: {available_providers[0]['health_score']:.2f})")
            
        else:
            # Normal: balanced selection considering multiple factors
            for provider in available_providers:
                # Composite score: health (50%) + speed (25%) + cost efficiency (15%) + accuracy (10%)
                speed_score = max(0, 1.0 - (provider["avg_response_time"] / 3000.0))
                cost_score = max(0, 1.0 - (provider["cost_per_1k_tokens"] / 0.001))  # Normalize against 0.001
                
                provider["composite_score"] = (
                    provider["health_score"] * 0.50 +
                    speed_score * 0.25 +
                    cost_score * 0.15 +
                    provider["accuracy_score"] * 0.10
                )
            
            # Load balancing: slightly randomize selection among top providers
            available_providers.sort(key=lambda p: -p["composite_score"])
            
            if self.load_balancing_enabled and len(available_providers) > 1:
                # Consider top 2 providers for load balancing
                top_providers = available_providers[:2]
                
                # If scores are close (within 0.1), alternate based on recent usage
                if len(top_providers) == 2 and abs(top_providers[0]["composite_score"] - top_providers[1]["composite_score"]) < 0.1:
                    # Simple alternating based on total evaluations
                    selected = top_providers[self.total_evaluations % 2]["name"]
                else:
                    selected = available_providers[0]["name"]
            else:
                selected = available_providers[0]["name"]
            
            best_provider = next(p for p in available_providers if p["name"] == selected)
            self.logger.info(f"🎯 Optimal provider selected: {selected} (composite score: {best_provider['composite_score']:.2f})")
        
        return selected
    
    def _record_provider_performance(self, provider_name: str, response_time_ms: float, success: bool, error_type: str = None) -> None:
        """Record provider performance for health monitoring."""
        if provider_name in self.provider_health:
            health = self.provider_health[provider_name]
            
            if success:
                health.record_success(response_time_ms)
                self.logger.debug(f"✅ {provider_name} success: {response_time_ms:.1f}ms")
            else:
                health.record_failure(error_type or "unknown")
                self.logger.debug(f"❌ {provider_name} failure: {error_type}")
                
                # Check if circuit breaker was triggered
                if health.status == ProviderStatus.CIRCUIT_OPEN:
                    self.logger.warning(f"🔴 Circuit breaker opened for {provider_name} after {health.consecutive_failures} failures")
    
    def get_provider_health_summary(self) -> Dict[str, Any]:
        """Get comprehensive provider health summary."""
        health_summary = {
            "intelligent_selection_enabled": self.intelligent_selection_enabled,
            "load_balancing_enabled": self.load_balancing_enabled,
            "total_providers": len(self.providers),
            "available_providers": [],
            "degraded_providers": [],
            "circuit_open_providers": [],
            "provider_details": {}
        }
        
        for provider_name, health in self.provider_health.items():
            status = health.get_status_summary()
            health_summary["provider_details"][provider_name] = status
            
            if not health.is_available():
                health_summary["circuit_open_providers"].append(provider_name)
            elif health.status == ProviderStatus.DEGRADED:
                health_summary["degraded_providers"].append(provider_name)
            else:
                health_summary["available_providers"].append(provider_name)
        
        # Overall system health
        total_providers = len(self.provider_health)
        healthy_providers = len(health_summary["available_providers"])
        
        if healthy_providers == 0:
            health_summary["system_status"] = "critical"
        elif healthy_providers < total_providers * 0.5:
            health_summary["system_status"] = "degraded"
        else:
            health_summary["system_status"] = "healthy"
            
        health_summary["system_availability"] = f"{healthy_providers}/{total_providers}"
        
        return health_summary
    
    def _create_evaluation_prompts(self) -> Dict[str, EvaluationPrompt]:
        """Create evaluation prompts for different scenarios."""
        return {
            "standard": EvaluationPrompt(
                system_prompt="""You are an expert Kubernetes operations consultant and risk assessment specialist. Your role is to evaluate K8s operation plans for safety, effectiveness, timing, and impact. You must provide thorough but fast analysis for production environments.

Key principles:
1. Safety first - Production systems must remain stable
2. Evidence-based decisions - Use cluster state data
3. Risk assessment - Consider cascade effects
4. Practical feasibility - Plans must be executable
5. Business impact - Consider operational continuity""",

                evaluation_prompt="""Evaluate this Kubernetes operation plan across four key dimensions:

1. SAFETY (0-10): Risk to system stability and service availability
   - Consider: Service disruption potential, rollback feasibility, blast radius
   - Red flags: Missing rollback plans, production changes during peak time, cascading failures

2. EFFECTIVENESS (0-10): Likelihood of achieving the intended outcome
   - Consider: Technical correctness, resource availability, timing appropriateness
   - Red flags: Insufficient resources, conflicting operations, poor timing

3. TIMING (0-10): Appropriateness of execution timing
   - Consider: Current cluster state, business hours, maintenance windows, recent changes
   - Red flags: Peak traffic time, recent incidents, ongoing maintenance

4. IMPACT (0-10): Scope and magnitude of changes
   - Consider: Number of affected resources, user impact, operational complexity
   - Red flags: Wide blast radius, critical system changes, complex dependencies

For each dimension, provide:
- Score (0-10, where 10 is best)
- Brief rationale (1-2 sentences)
- Key risk factors (if any)
- Mitigation suggestions (if needed)

Then provide overall recommendation:
- APPROVED: Safe to execute automatically (score ≥ 7.0)
- CONDITIONAL: Can execute with specific conditions
- REJECTED: Should not execute without major changes
- REQUIRES_HUMAN: Needs human review due to high risk/complexity""",

                output_format="""Respond in this exact JSON format:
{
  "safety": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "effectiveness": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "timing": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "impact": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "overall_score": X.X,
  "approval_status": "APPROVED|CONDITIONAL|REJECTED|REQUIRES_HUMAN",
  "risk_level": "VERY_LOW|LOW|MEDIUM|HIGH|CRITICAL",
  "confidence": 0.XX,
  "rationale": "Brief overall assessment",
  "conditions": ["Condition 1", "Condition 2"],
  "improvements": ["Improvement 1", "Improvement 2"],
  "monitoring": ["Monitor X", "Watch for Y"]
}"""
            ),
            
            "emergency": EvaluationPrompt(
                system_prompt="""You are evaluating an EMERGENCY response plan for a Kubernetes cluster. In emergency situations, the evaluation criteria are relaxed to prioritize rapid problem resolution over perfect safety. However, you must still prevent catastrophic failures.""",
                
                evaluation_prompt="""This is an EMERGENCY evaluation. Prioritize rapid resolution while preventing catastrophic failures:

1. SAFETY: Focus on preventing total system failure rather than perfect safety
2. EFFECTIVENESS: Will this likely resolve the emergency?
3. TIMING: Is this appropriate for immediate execution?
4. IMPACT: Is the risk acceptable given the emergency?

Emergency evaluation rules:
- Lower safety thresholds acceptable
- Speed over perfection
- Accept higher risk to resolve critical issues
- Still prevent catastrophic failures""",
                
                output_format="""Emergency response JSON format - be concise:
{
  "safety": {"score": X.X, "rationale": "Emergency safety assessment"},
  "effectiveness": {"score": X.X, "rationale": "Will this resolve the issue?"},
  "timing": {"score": X.X, "rationale": "Timing assessment"},
  "impact": {"score": X.X, "rationale": "Acceptable emergency risk?"},
  "overall_score": X.X,
  "approval_status": "APPROVED|REJECTED",
  "risk_level": "MEDIUM|HIGH|CRITICAL",
  "confidence": 0.XX,
  "rationale": "Emergency plan assessment",
  "monitoring": ["Critical metrics to watch"]
}"""
            ),
            
            # Phase 3: Domain-Specific Templates (오버스펙 방지 - 핵심만)
            "operations": EvaluationPrompt(
                system_prompt="""You are a Kubernetes operations specialist evaluating performance optimization, scaling, and resource management plans. Focus on operational excellence, cost efficiency, and system stability.""",
                
                evaluation_prompt="""Evaluate this OPERATIONS plan focusing on performance and scaling:

1. SAFETY (0-10): Operational stability and service continuity
   - Consider: Resource allocation impact, scaling safety, rollback readiness
   - Operations risks: Resource exhaustion, cascading failures, monitoring gaps

2. EFFECTIVENESS (0-10): Performance improvement likelihood
   - Consider: Resource optimization accuracy, scaling appropriateness, cost efficiency
   - Operations factors: Metrics-driven decisions, capacity planning, SLA impact

3. TIMING (0-10): Execution timing for operations
   - Consider: Traffic patterns, maintenance windows, resource usage peaks
   - Operations timing: Low-impact periods, gradual rollouts, monitoring readiness

4. IMPACT (0-10): Operational complexity and scope
   - Consider: Number of resources affected, performance change magnitude
   - Operations impact: User experience, cost implications, monitoring requirements""",
   
                output_format="""Operations-focused JSON format:
{
  "safety": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "effectiveness": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "timing": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "impact": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "overall_score": X.X,
  "approval_status": "APPROVED|CONDITIONAL|REJECTED|REQUIRES_HUMAN",
  "risk_level": "VERY_LOW|LOW|MEDIUM|HIGH|CRITICAL",
  "confidence": 0.XX,
  "rationale": "Operations plan assessment",
  "conditions": ["Condition 1", "Condition 2"],
  "improvements": ["Improvement 1", "Improvement 2"],
  "monitoring": ["Performance metrics", "Resource utilization", "Cost tracking"]
}"""
            ),
            
            # Phase 3: Security Domain Template - 보안 및 컴플라이언스 전문 평가
            "security": EvaluationPrompt(
                system_prompt="""You are a Kubernetes security specialist evaluating vulnerability assessments, compliance checks, and access control plans. Focus on security compliance, threat mitigation, and risk reduction while maintaining operational efficiency.""",
                
                evaluation_prompt="""Evaluate this SECURITY plan focusing on vulnerability and compliance:

1. SAFETY (0-10): Security posture and risk exposure reduction
   - Consider: Vulnerability severity, attack surface reduction, compliance impact
   - Security risks: Exposure windows, privilege escalation, data breach potential

2. EFFECTIVENESS (0-10): Security improvement likelihood  
   - Consider: Vulnerability remediation accuracy, compliance coverage, threat mitigation
   - Security factors: CVE severity scores, framework compliance rates, policy effectiveness

3. TIMING (0-10): Execution timing for security operations
   - Consider: Vulnerability disclosure timelines, compliance deadlines, security incident windows
   - Security timing: Critical patch windows, audit schedules, threat landscape changes

4. IMPACT (0-10): Security scope and operational disruption
   - Consider: Number of affected resources, security policy changes, compliance requirements
   - Security impact: User access changes, service availability, audit trail completeness""",
   
                output_format="""Security-focused JSON format:
{
  "safety": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "effectiveness": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "timing": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "impact": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "overall_score": X.X,
  "approval_status": "APPROVED|CONDITIONAL|REJECTED|REQUIRES_HUMAN",
  "risk_level": "VERY_LOW|LOW|MEDIUM|HIGH|CRITICAL",
  "confidence": 0.XX,
  "rationale": "Security plan assessment",
  "conditions": ["Condition 1", "Condition 2"],
  "improvements": ["Improvement 1", "Improvement 2"],
  "monitoring": ["Vulnerability scans", "Compliance metrics", "Access logs"]
}"""
            ),
            
            # Phase 3: Deployment Domain Template - GitOps 및 배포 전문 평가
            "deployment": EvaluationPrompt(
                system_prompt="""You are a Kubernetes deployment specialist evaluating GitOps workflows, application deployments, and infrastructure changes. Focus on deployment safety, rollout strategies, and service continuity while ensuring reliable delivery.""",
                
                evaluation_prompt="""Evaluate this DEPLOYMENT plan focusing on GitOps and rollout safety:

1. SAFETY (0-10): Deployment safety and service continuity
   - Consider: Rollback readiness, canary deployment, service disruption risk
   - Deployment risks: Failed rollouts, traffic routing issues, dependency conflicts

2. EFFECTIVENESS (0-10): Deployment success likelihood
   - Consider: GitOps workflow accuracy, manifest validation, resource readiness
   - Deployment factors: Image availability, configuration correctness, health checks

3. TIMING (0-10): Execution timing for deployments
   - Consider: Traffic patterns, maintenance windows, concurrent deployments
   - Deployment timing: Peak avoidance, staged rollouts, dependency sequencing

4. IMPACT (0-10): Deployment scope and user impact
   - Consider: Number of services affected, user experience changes, infrastructure modifications
   - Deployment impact: Downtime potential, performance implications, monitoring requirements""",
   
                output_format="""Deployment-focused JSON format:
{
  "safety": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "effectiveness": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "timing": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "impact": {"score": X.X, "rationale": "...", "risks": ["..."], "mitigations": ["..."]},
  "overall_score": X.X,
  "approval_status": "APPROVED|CONDITIONAL|REJECTED|REQUIRES_HUMAN",
  "risk_level": "VERY_LOW|LOW|MEDIUM|HIGH|CRITICAL",
  "confidence": 0.XX,
  "rationale": "Deployment plan assessment",
  "conditions": ["Condition 1", "Condition 2"],
  "improvements": ["Improvement 1", "Improvement 2"],
  "monitoring": ["Deployment status", "Rollout health", "GitOps sync"]
}"""
            )
        }
    
    def _select_domain_prompt_type(self, plan_type: PlanType, emergency: bool) -> str:
        """Phase 3: Select appropriate domain-specific prompt based on plan type.
        
        오버스펙 방지 원칙에 따라 핵심 도메인만 매핑:
        - Operations: 성능, 비용, 스케일링 관련
        - Security: 보안 취약점, 컴플라이언스 관련  
        - Deployment: 배포, 롤백 관련
        - Emergency: 응급 상황 (도메인 무관하게 우선)
        - Standard: 기본 범용 평가
        """
        if emergency:
            return "emergency"
        
        # Phase 3: Domain-specific template mapping (오버스펙 방지)
        operations_types = {
            PlanType.PERFORMANCE_OPTIMIZATION,
            PlanType.COST_OPTIMIZATION, 
            PlanType.SCALING
        }
        
        security_types = {
            PlanType.SECURITY_REMEDIATION
        }
        
        deployment_types = {
            PlanType.DEPLOYMENT,
            PlanType.ROLLBACK
        }
        
        if plan_type in operations_types:
            return "operations"
        elif plan_type in security_types:
            return "security"
        elif plan_type in deployment_types:
            return "deployment"
        else:
            # MAINTENANCE, TROUBLESHOOTING, LOG_ANALYSIS, GENERAL 등은 standard 사용
            return "standard"
    
    async def evaluate_plan(
        self,
        plan: K8sPlan,
        cluster_state: ClusterState,
        context: Optional[EvaluationContext] = None,
        emergency: bool = False
    ) -> EvaluationResult:
        """Evaluate a K8s plan using Flash LLM.
        
        Args:
            plan: The K8s operation plan to evaluate
            cluster_state: Current cluster state
            context: Additional evaluation context
            emergency: Whether this is an emergency evaluation
            
        Returns:
            Comprehensive evaluation result
        """
        start_time = time.time()
        evaluation_id = f"eval_{int(time.time() * 1000)}"
        self.total_evaluations += 1
        
        try:
            # Prepare evaluation context
            if context is None:
                context = self._create_evaluation_context(cluster_state)
            
            # Get evaluation criteria
            criteria = get_evaluation_criteria(plan.plan_type)
            if emergency:
                criteria.minimum_approval_score = 5.0  # Lower threshold for emergencies
                criteria.max_acceptable_risk = RiskLevel.HIGH
            
            # Phase 3: Domain-aware prompt selection
            prompt_type = self._select_domain_prompt_type(plan.plan_type, emergency)
            prompt = self.evaluation_prompts[prompt_type]
            
            # Attempt evaluation with primary provider and fallbacks
            result = await self._evaluate_with_fallback(
                plan, context, criteria, prompt, evaluation_id
            )
            
            # Calculate performance metrics
            evaluation_time = (time.time() - start_time) * 1000
            result.evaluation_duration_ms = evaluation_time
            
            # Update statistics
            self._update_performance_stats(evaluation_time, True)
            
            self.logger.info(
                f"Plan evaluation completed - Plan: {plan.plan_id}, "
                f"Status: {result.approval_status.value}, Score: {result.overall_score:.1f}, "
                f"Time: {evaluation_time:.1f}ms"
            )
            
            return result
            
        except Exception as e:
            evaluation_time = (time.time() - start_time) * 1000
            self.logger.error(f"Plan evaluation failed: {str(e)}")
            self._update_performance_stats(evaluation_time, False)
            
            # Return error result
            return self._create_error_result(plan.plan_id, evaluation_id, str(e), evaluation_time)
    
    async def _evaluate_with_fallback(
        self,
        plan: K8sPlan,
        context: EvaluationContext,
        criteria: EvaluationCriteria,
        prompt: EvaluationPrompt,
        evaluation_id: str
    ) -> EvaluationResult:
        """Phase 2: 지능형 제공자 선택을 통한 평가 실행."""
        emergency = criteria.max_acceptable_risk == RiskLevel.HIGH
        
        # Phase 2: 지능형 제공자 선택
        selected_provider = self._select_optimal_provider(emergency=emergency)
        if not selected_provider:
            self.logger.error("❌ 사용 가능한 제공자가 없습니다")
            raise Exception("No healthy providers available")
        
        self.logger.info(f"🎯 선택된 제공자: {selected_provider}")
        
        # Phase 2: Start request with rate limiting and cost management
        provider_health = self.provider_health[selected_provider]
        
        # Estimate cost for this request (rough estimate based on plan complexity)
        estimated_cost = self._estimate_request_cost(plan, selected_provider)
        
        # Start request tracking
        if not provider_health.start_request(estimated_cost):
            self.logger.error(f"❌ {selected_provider} 요청 시작 실패 - 제한 초과")
            raise Exception(f"Provider {selected_provider} cannot start request - limits exceeded")
        
        # 평가 실행
        provider_start_time = time.time()
        
        try:
            provider = self.providers[selected_provider]
            result = await self._evaluate_with_provider(
                plan, context, criteria, prompt, evaluation_id, provider
            )
            
            # Phase 2: Complete successful request
            response_time_ms = (time.time() - provider_start_time) * 1000
            actual_cost = self._calculate_actual_cost(result, selected_provider)
            
            # Complete request with Phase 2 tracking
            provider_health.complete_request(
                success=True, 
                response_time_ms=response_time_ms, 
                actual_cost=actual_cost
            )
            
            # Legacy compatibility tracking
            self._record_provider_performance(
                selected_provider, 
                response_time_ms, 
                success=True
            )
            self._update_provider_stats(selected_provider, True, response_time_ms)
            
            self.logger.info(f"✅ 평가 완료: {selected_provider} ({response_time_ms:.0f}ms)")
            return result
            
        except Exception as provider_error:
            response_time_ms = (time.time() - provider_start_time) * 1000
            
            # Phase 2: Complete failed request
            provider_health.complete_request(
                success=False, 
                response_time_ms=response_time_ms, 
                error_type=str(provider_error)
            )
            
            # Legacy compatibility tracking
            self._record_provider_performance(
                selected_provider, 
                response_time_ms, 
                success=False, 
                error_type=str(provider_error)
            )
            
            self.logger.warning(f"⚠️ {selected_provider} 실패: {str(provider_error)}")
            
            # Phase 2: 지능형 폴백 시스템
            # Get list of providers to exclude for fallback selection
            exclude_providers = [selected_provider]
            fallback_provider = None
            
            # Try to get a different provider
            for provider_name in self.providers.keys():
                if provider_name not in exclude_providers:
                    if provider_name in self.provider_health and self.provider_health[provider_name].is_available():
                        fallback_provider = provider_name
                        break
            
            if fallback_provider:
                self.logger.info(f"🔄 폴백 제공자로 재시도: {fallback_provider}")
                
                # Phase 2: Start fallback request
                fallback_health = self.provider_health[fallback_provider]
                estimated_cost = self._estimate_request_cost(plan, fallback_provider)
                
                if not fallback_health.start_request(estimated_cost):
                    self.logger.error(f"❌ {fallback_provider} 폴백 요청 시작 실패")
                    raise Exception(f"Fallback provider {fallback_provider} cannot start request")
                
                try:
                    fallback_start_time = time.time()
                    
                    provider = self.providers[fallback_provider]
                    result = await self._evaluate_with_provider(
                        plan, context, criteria, prompt, evaluation_id, provider
                    )
                    
                    # Phase 2: Complete successful fallback request
                    fallback_response_time = (time.time() - fallback_start_time) * 1000
                    actual_cost = self._calculate_actual_cost(result, fallback_provider)
                    
                    # Complete fallback request with Phase 2 tracking
                    fallback_health.complete_request(
                        success=True, 
                        response_time_ms=fallback_response_time, 
                        actual_cost=actual_cost
                    )
                    
                    # Legacy compatibility tracking
                    self._record_provider_performance(
                        fallback_provider, 
                        fallback_response_time, 
                        success=True
                    )
                    self._update_provider_stats(fallback_provider, True, fallback_response_time)
                    
                    self.logger.info(f"✅ 폴백 성공: {fallback_provider} ({fallback_response_time:.0f}ms)")
                    return result
                    
                except Exception as fallback_error:
                    # Phase 2: Complete failed fallback request
                    fallback_response_time = (time.time() - fallback_start_time) * 1000
                    
                    # Complete fallback request with Phase 2 tracking
                    fallback_health.complete_request(
                        success=False, 
                        response_time_ms=fallback_response_time, 
                        error_type=str(fallback_error)
                    )
                    
                    # Legacy compatibility tracking
                    self._record_provider_performance(
                        fallback_provider, 
                        fallback_response_time, 
                        success=False, 
                        error_type=str(fallback_error)
                    )
                    self._update_provider_stats(fallback_provider, False, fallback_response_time)
                    
                    self.logger.error(f"❌ 폴백도 실패: {fallback_provider}")
                    raise Exception(f"Both primary and fallback providers failed. Primary: {provider_error}, Fallback: {fallback_error}")
            else:
                # 폴백 제공자가 없음
                self.logger.error("❌ 사용 가능한 폴백 제공자가 없습니다")
                
                # Update provider failure stats (legacy compatibility)  
                self._update_provider_stats(selected_provider, False, response_time_ms)
                
                raise Exception(f"No fallback providers available. Primary error: {provider_error}")
    
    async def _evaluate_with_provider(
        self,
        plan: K8sPlan,
        context: EvaluationContext,
        criteria: EvaluationCriteria,
        prompt: EvaluationPrompt,
        evaluation_id: str,
        provider: LLMProvider
    ) -> EvaluationResult:
        """Evaluate plan with specific LLM provider."""
        # Format the complete prompt
        formatted_prompt = prompt.format_prompt(plan, context, criteria)
        
        # Make LLM API call
        start_time = time.time()
        llm_response = await self._call_llm_provider(provider, formatted_prompt)
        response_time = (time.time() - start_time) * 1000
        
        # Parse response
        evaluation_data = self._parse_llm_response(llm_response)
        
        # Create evaluation result
        result = EvaluationResult(
            plan_id=plan.plan_id,
            evaluation_id=evaluation_id,
            timestamp=context.current_time,
            approval_status=ApprovalStatus(evaluation_data["approval_status"].lower()),
            overall_score=float(evaluation_data["overall_score"]),
            confidence_level=float(evaluation_data["confidence"]),
            risk_level=RiskLevel(evaluation_data["risk_level"].lower()),
            approval_rationale=evaluation_data["rationale"],
            conditions=evaluation_data.get("conditions", []),
            improvements=evaluation_data.get("improvements", []),
            monitoring_requirements=evaluation_data.get("monitoring", []),
            evaluator_model=provider.model_name,
            evaluation_duration_ms=response_time,
            model_version=provider.name
        )
        
        # Add dimension scores
        for dimension_name in ["safety", "effectiveness", "timing", "impact"]:
            if dimension_name in evaluation_data:
                dim_data = evaluation_data[dimension_name]
                result.dimension_scores.append(
                    DimensionScore(
                        dimension=EvaluationDimension(dimension_name),
                        score=float(dim_data["score"]),
                        rationale=dim_data["rationale"],
                        confidence=result.confidence_level,
                        risk_factors=dim_data.get("risks", []),
                        mitigation_suggestions=dim_data.get("mitigations", [])
                    )
                )
        
        # Validate and adjust result
        self._validate_evaluation_result(result, criteria)
        
        return result
    
    async def _call_llm_provider(self, provider: LLMProvider, prompt: str) -> str:
        """Make API call to LLM provider."""
        # Get API key from settings
        if not self.settings:
            raise Exception(f"LLM settings not loaded - API key not available for {provider.name}")
        
        if provider.api_key_env == "GEMINI_API_KEY":
            api_key = self.settings.gemini_api_key
        elif provider.api_key_env == "ANTHROPIC_API_KEY":
            api_key = self.settings.anthropic_api_key
        elif provider.api_key_env == "OPENAI_API_KEY":
            api_key = self.settings.openai_api_key
        else:
            # Fallback to os.getenv for other keys
            api_key = os.getenv(provider.api_key_env)
        
        if not api_key:
            raise Exception(f"API key not found for {provider.name}: {provider.api_key_env}")
        
        timeout = self.fallback_timeout_ms / 1000.0
        
        async with httpx.AsyncClient(timeout=timeout) as client:
            if "gemini" in provider.model_name.lower():
                return await self._call_gemini(client, provider, prompt, api_key)
            elif "claude" in provider.model_name.lower():
                return await self._call_anthropic(client, provider, prompt, api_key)
            elif "gpt" in provider.model_name.lower():
                return await self._call_openai(client, provider, prompt, api_key)
            else:
                raise Exception(f"Unsupported provider: {provider.name}")
    
    async def _call_gemini(
        self, client: httpx.AsyncClient, provider: LLMProvider, prompt: str, api_key: str
    ) -> str:
        """Call Gemini API."""
        url = f"{provider.endpoint}?key={api_key}"
        
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": provider.temperature,
                "maxOutputTokens": provider.max_tokens,
                "candidateCount": 1
            }
        }
        
        response = await client.post(url, json=payload)
        response.raise_for_status()
        
        result = response.json()
        return result["candidates"][0]["content"]["parts"][0]["text"]
    
    async def _call_anthropic(
        self, client: httpx.AsyncClient, provider: LLMProvider, prompt: str, api_key: str
    ) -> str:
        """Call Anthropic Claude API."""
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }
        
        payload = {
            "model": provider.model_name,
            "max_tokens": provider.max_tokens,
            "temperature": provider.temperature,
            "messages": [{"role": "user", "content": prompt}]
        }
        
        response = await client.post(provider.endpoint, json=payload, headers=headers)
        response.raise_for_status()
        
        result = response.json()
        return result["content"][0]["text"]
    
    async def _call_openai(
        self, client: httpx.AsyncClient, provider: LLMProvider, prompt: str, api_key: str
    ) -> str:
        """Call OpenAI GPT API."""
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": provider.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": provider.max_tokens,
            "temperature": provider.temperature
        }
        
        response = await client.post(provider.endpoint, json=payload, headers=headers)
        response.raise_for_status()
        
        result = response.json()
        return result["choices"][0]["message"]["content"]
    
    def _parse_llm_response(self, response: str) -> Dict[str, Any]:
        """Parse LLM response JSON."""
        try:
            # Try to extract JSON from response
            response = response.strip()
            if response.startswith("```json"):
                response = response[7:]
            if response.endswith("```"):
                response = response[:-3]
            
            return json.loads(response)
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Failed to parse LLM response as JSON: {str(e)}")
            # Fallback parsing or error handling
            return self._create_fallback_evaluation()
    
    def _create_fallback_evaluation(self) -> Dict[str, Any]:
        """Create fallback evaluation when LLM response parsing fails."""
        return {
            "safety": {"score": 5.0, "rationale": "Unable to parse LLM response", "risks": [], "mitigations": []},
            "effectiveness": {"score": 5.0, "rationale": "Unable to parse LLM response", "risks": [], "mitigations": []},
            "timing": {"score": 5.0, "rationale": "Unable to parse LLM response", "risks": [], "mitigations": []},
            "impact": {"score": 5.0, "rationale": "Unable to parse LLM response", "risks": [], "mitigations": []},
            "overall_score": 5.0,
            "approval_status": "REQUIRES_HUMAN",
            "risk_level": "HIGH",
            "confidence": 0.1,
            "rationale": "LLM evaluation failed - requires human review",
            "conditions": ["Manual review required"],
            "improvements": ["Fix LLM integration"],
            "monitoring": ["System health"]
        }
    
    def _validate_evaluation_result(self, result: EvaluationResult, criteria: EvaluationCriteria) -> None:
        """Validate and adjust evaluation result based on criteria."""
        # Ensure score is within bounds
        result.overall_score = max(0.0, min(10.0, result.overall_score))
        result.confidence_level = max(0.0, min(1.0, result.confidence_level))
        
        # Apply business rules
        if result.overall_score < criteria.minimum_approval_score:
            if result.approval_status == ApprovalStatus.APPROVED:
                result.approval_status = ApprovalStatus.CONDITIONAL
                result.conditions.append(f"Score {result.overall_score:.1f} below threshold {criteria.minimum_approval_score}")
        
        # Risk level overrides
        if result.risk_level == RiskLevel.CRITICAL:
            result.approval_status = ApprovalStatus.REQUIRES_HUMAN
        elif result.risk_level == RiskLevel.HIGH and result.overall_score < 8.0:
            result.approval_status = ApprovalStatus.REQUIRES_HUMAN
    
    def _create_evaluation_context(self, cluster_state: ClusterState) -> EvaluationContext:
        """Create evaluation context from cluster state."""
        current_time = cluster_state.timestamp
        
        return EvaluationContext(
            current_time=current_time,
            cluster_state_summary=cluster_state.get_summary(),
            is_peak_time=self._is_peak_time(current_time),
            is_maintenance_window=self._is_maintenance_window(current_time),
            business_hours=self._is_business_hours(current_time),
            cluster_health_score=100.0 if cluster_state.is_healthy() else 50.0,
            resource_utilization={
                "cpu": cluster_state.cluster_cpu_usage,
                "memory": cluster_state.cluster_memory_usage,
                "storage": cluster_state.cluster_storage_usage
            },
            active_incidents=cluster_state.get_critical_issues()
        )
    
    def _is_peak_time(self, timestamp) -> bool:
        """Check if current time is peak traffic time."""
        hour = timestamp.hour
        # Assume peak hours are 9-11 AM and 2-4 PM
        return (9 <= hour <= 11) or (14 <= hour <= 16)
    
    def _is_maintenance_window(self, timestamp) -> bool:
        """Check if current time is in maintenance window."""
        hour = timestamp.hour
        # Assume maintenance window is 2-4 AM
        return 2 <= hour <= 4
    
    def _is_business_hours(self, timestamp) -> bool:
        """Check if current time is business hours."""
        hour = timestamp.hour
        weekday = timestamp.weekday()  # 0 = Monday, 6 = Sunday
        # Business hours: 8 AM - 6 PM, Monday-Friday
        return weekday < 5 and 8 <= hour <= 18
    
    def _create_error_result(
        self, plan_id: str, evaluation_id: str, error: str, evaluation_time: float
    ) -> EvaluationResult:
        """Create error evaluation result."""
        return EvaluationResult(
            plan_id=plan_id,
            evaluation_id=evaluation_id,
            timestamp=datetime.now(),
            approval_status=ApprovalStatus.REQUIRES_HUMAN,
            overall_score=0.0,
            confidence_level=0.0,
            risk_level=RiskLevel.CRITICAL,
            approval_rationale=f"Evaluation failed: {error}",
            rejection_reasons=[error],
            evaluator_model="error",
            evaluation_duration_ms=evaluation_time
        )
    
    def _update_performance_stats(self, evaluation_time: float, success: bool) -> None:
        """Update performance statistics."""
        if success:
            self.successful_evaluations += 1
            
            # Update average response time (exponential moving average)
            if self.average_response_time == 0:
                self.average_response_time = evaluation_time
            else:
                alpha = 0.1
                self.average_response_time = (
                    alpha * evaluation_time + (1 - alpha) * self.average_response_time
                )
    
    def _update_provider_stats(self, provider_name: str, success: bool, response_time: float) -> None:
        """Update provider-specific statistics."""
        if provider_name not in self.provider_stats:
            self.provider_stats[provider_name] = {
                "total_calls": 0,
                "successful_calls": 0,
                "average_response_time": 0.0,
                "error_rate": 0.0
            }
        
        stats = self.provider_stats[provider_name]
        stats["total_calls"] += 1
        
        if success:
            stats["successful_calls"] += 1
            # Update average response time
            if stats["average_response_time"] == 0:
                stats["average_response_time"] = response_time
            else:
                alpha = 0.1
                stats["average_response_time"] = (
                    alpha * response_time + (1 - alpha) * stats["average_response_time"]
                )
        
        stats["error_rate"] = 1.0 - (stats["successful_calls"] / stats["total_calls"])
    
    def get_evaluator_stats(self) -> Dict[str, Any]:
        """Get evaluator performance statistics."""
        success_rate = (
            self.successful_evaluations / self.total_evaluations
            if self.total_evaluations > 0 else 0.0
        )
        
        return {
            "total_evaluations": self.total_evaluations,
            "successful_evaluations": self.successful_evaluations,
            "success_rate": f"{success_rate * 100:.1f}%",
            "average_response_time_ms": f"{self.average_response_time:.1f}",
            "target_response_time_ms": self.target_response_time_ms,
            "performance_target_met": self.average_response_time <= self.target_response_time_ms,
            "primary_provider": self.primary_provider,
            "available_providers": [name for name, provider in self.providers.items() if provider.is_available],
            "provider_stats": self.provider_stats
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of the Flash LLM Evaluator."""
        try:
            # Test primary provider
            provider = self.providers.get(self.primary_provider)
            if not provider:
                return {
                    "status": "unhealthy",
                    "error": f"Primary provider {self.primary_provider} not configured"
                }
            
            # Quick test evaluation (mock)
            test_plan = K8sPlan(
                plan_id="health_check",
                plan_type=PlanType.GENERAL,
                title="Health Check",
                description="Test evaluation for health check"
            )
            
            test_cluster_state = ClusterState(
                timestamp=datetime.now(),
                collection_duration_ms=0.0
            )
            
            # Don't actually call LLM for health check - just validate configuration
            return {
                "status": "healthy",
                "primary_provider": self.primary_provider,
                "providers_configured": len(self.providers),
                "providers_available": len([p for p in self.providers.values() if p.is_available]),
                "config_loaded": self.config_path.exists(),
                "evaluator_stats": self.get_evaluator_stats()
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "evaluator_stats": self.get_evaluator_stats()
            }
    
    def _estimate_request_cost(self, plan: K8sPlan, provider_name: str) -> float:
        """Phase 2: Estimate API request cost based on plan complexity and provider rates."""
        if provider_name not in self.providers:
            return 0.0
        
        provider = self.providers[provider_name]
        
        # Estimate tokens based on plan complexity
        # Base tokens for evaluation prompt (system + user prompt)
        base_tokens = 800  # Estimated base prompt size
        
        # Add tokens for plan details
        plan_tokens = len(plan.title) * 0.75 + len(plan.description) * 0.75  # Rough token estimate
        plan_tokens += len(plan.steps) * 50  # ~50 tokens per step
        
        # Add tokens for cluster state (if available in context)
        cluster_tokens = 200  # Estimated cluster state summary size
        
        # Response tokens (evaluation result)
        response_tokens = 300  # Estimated response size
        
        total_tokens = base_tokens + plan_tokens + cluster_tokens + response_tokens
        
        # Calculate cost (convert to 1k token units)
        cost = (total_tokens / 1000.0) * provider.cost_per_1k_tokens
        
        return round(cost, 6)  # Round to 6 decimal places for micro-costs
    
    def _calculate_actual_cost(self, result: EvaluationResult, provider_name: str) -> float:
        """Phase 2: Calculate actual API request cost based on response."""
        if provider_name not in self.providers:
            return 0.0
        
        provider = self.providers[provider_name]
        
        # For now, use the same estimation logic since we don't have actual token counts
        # In a real implementation, you would extract actual token usage from the API response
        
        # Rough estimation based on response complexity
        response_complexity = 1.0
        
        # Adjust based on evaluation result complexity
        if result.dimension_scores:
            response_complexity += len(result.dimension_scores) * 0.1
        
        if result.conditions:
            response_complexity += len(result.conditions) * 0.05
            
        if result.improvements:
            response_complexity += len(result.improvements) * 0.05
        
        # Base cost estimation
        estimated_tokens = 1000 * response_complexity  # Base tokens with complexity factor
        cost = (estimated_tokens / 1000.0) * provider.cost_per_1k_tokens
        
        return round(cost, 6)
    
    def get_advanced_provider_metrics(self) -> Dict[str, Any]:
        """Phase 2: Get comprehensive provider metrics including rate limiting and cost data."""
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "intelligent_selection_enabled": self.intelligent_selection_enabled,
            "load_balancing_enabled": self.load_balancing_enabled,
            "providers": {},
            "system_totals": {
                "total_requests": 0,
                "total_cost_today": 0.0,
                "average_response_time": 0.0,
                "system_health_score": 0.0
            }
        }
        
        total_health_score = 0.0
        available_providers = 0
        
        for provider_name, health in self.provider_health.items():
            provider_metrics = {
                "basic_stats": health.get_status_summary(),
                "rate_limit_status": health.get_rate_limit_status(),
                "cost_status": health.get_cost_status(),
                "backoff_status": {
                    "next_retry_time": health.next_retry_time.isoformat() if health.next_retry_time else None,
                    "remaining_seconds": health.get_backoff_remaining_seconds(),
                    "backoff_multiplier": health.backoff_multiplier,
                    "consecutive_failures": health.consecutive_failures
                }
            }
            
            metrics["providers"][provider_name] = provider_metrics
            metrics["system_totals"]["total_requests"] += health.total_requests
            metrics["system_totals"]["total_cost_today"] += health.total_cost_usd
            
            if health.is_available():
                total_health_score += health.get_health_score()
                available_providers += 1
        
        # Calculate system-wide metrics
        if available_providers > 0:
            metrics["system_totals"]["system_health_score"] = round(total_health_score / available_providers, 2)
        
        if self.total_evaluations > 0:
            metrics["system_totals"]["average_response_time"] = round(self.average_response_time, 1)
        
        metrics["system_totals"]["available_providers"] = available_providers
        metrics["system_totals"]["total_providers"] = len(self.provider_health)
        
        return metrics


# Global evaluator instance
_flash_evaluator: Optional[FlashLLMEvaluator] = None


def get_flash_evaluator() -> FlashLLMEvaluator:
    """Get the global Flash LLM Evaluator instance."""
    global _flash_evaluator
    
    if _flash_evaluator is None:
        _flash_evaluator = FlashLLMEvaluator()
    
    return _flash_evaluator