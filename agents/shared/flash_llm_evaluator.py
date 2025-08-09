"""Flash LLM Evaluator for Intelligent Plan Assessment - Refactored Version.

High-speed, intelligent evaluation of K8s operation plans using multiple LLM providers
with sub-3-second response times and automatic fallback mechanisms.

Phase 1.2: Core PEE cycle component for intelligent decision making.
Refactored into modular components for better maintainability and testability.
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

# Import our modularized components
from .provider_health import ProviderHealth, ProviderStatus
from .llm_providers import LLMProviderClient, LLMSettings
from .evaluation_parser import EvaluationResponseParser
from .evaluation_cache import EvaluationCacheManager, LLMCostEstimator


class FlashLLMEvaluator:
    """Ultra-fast LLM-powered plan evaluator for the PEE cycle.
    
    Features:
    - Multi-provider support (Gemini Flash, Claude Haiku, GPT-4o-mini)
    - Sub-3-second evaluation target
    - Automatic fallback and retry
    - Comprehensive safety assessment
    - Context-aware decision making
    - Cost optimization
    
    Refactored for better modularity and testability.
    """
    
    def __init__(self):
        """Initialize Flash LLM Evaluator with modular components."""
        self.logger = logging.getLogger(__name__)
        self.project_root = Path(__file__).parent.parent.parent
        self.config_path = self.project_root / "config" / "llm-providers.json"
        
        # Performance targets - Phase 2.2 Optimization: 79% improvement target
        self.target_response_time_ms = 2000.0  # 2 seconds (was 3.0s)
        self.fallback_timeout_ms = 2500.0  # 2.5 seconds per provider (was 8.0s) - aggressive optimization
        
        # Provider configuration
        self.providers: Dict[str, LLMProvider] = {}
        self.primary_provider = "gemini_flash"
        self.fallback_order = ["claude_haiku", "gpt4o_mini"]
        
        # Initialize modular components
        self.llm_client = LLMProviderClient(self.fallback_timeout_ms)
        self.response_parser = EvaluationResponseParser()
        self.cache_manager = EvaluationCacheManager(cache_ttl_seconds=30*60, enable_caching=True)
        self.cost_estimator = LLMCostEstimator()
        
        # Provider health monitoring
        self.provider_health: Dict[str, ProviderHealth] = {}
        self.intelligent_selection_enabled = True
        self.load_balancing_enabled = True
        
        # Evaluation prompts
        self.evaluation_prompts = self._create_evaluation_prompts()
        
        # Load configuration
        self._load_provider_config()
        self._initialize_health_monitoring()
    
    def _load_provider_config(self) -> None:
        """Load LLM provider configuration."""
        if self.config_path.exists():
            try:
                with open(self.config_path, 'r') as f:
                    config = json.load(f)
                    
                for provider_config in config.get('providers', []):
                    provider = LLMProvider(**provider_config)
                    self.providers[provider.name] = provider
                    
                self.logger.info(f"✅ Loaded {len(self.providers)} LLM providers from config")
                
            except Exception as e:
                self.logger.warning(f"Failed to load provider config: {e}, using defaults")
                self._create_default_config()
        else:
            self.logger.info("No provider config found, creating defaults")
            self._create_default_config()
    
    def _create_default_config(self) -> None:
        """Create default provider configuration."""
        default_providers = [
            {
                "name": "gemini_flash",
                "model_name": "gemini-1.5-flash",
                "endpoint": "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent",
                "api_key_env": "GEMINI_API_KEY",
                "max_tokens": 1000,
                "temperature": 0.1,
                "cost_per_1k_tokens": 0.000075,
                "avg_response_time_ms": 2500.0,
                "is_available": True
            },
            {
                "name": "claude_haiku",
                "model_name": "claude-3-haiku-20240307",
                "endpoint": "https://api.anthropic.com/v1/messages",
                "api_key_env": "ANTHROPIC_API_KEY",
                "max_tokens": 1000,
                "temperature": 0.1,
                "cost_per_1k_tokens": 0.00025,
                "avg_response_time_ms": 2500.0,
                "is_available": True
            },
            {
                "name": "gpt4o_mini",
                "model_name": "gpt-4o-mini",
                "endpoint": "https://api.openai.com/v1/chat/completions",
                "api_key_env": "OPENAI_API_KEY",
                "max_tokens": 1000,
                "temperature": 0.1,
                "cost_per_1k_tokens": 0.000150,
                "avg_response_time_ms": 2500.0,
                "is_available": True
            }
        ]
        
        for provider_config in default_providers:
            provider = LLMProvider(**provider_config)
            self.providers[provider.name] = provider
            
        self.logger.info(f"✅ Created default configuration with {len(self.providers)} providers")
    
    def _initialize_health_monitoring(self) -> None:
        """Initialize health monitoring for all providers."""
        for provider_name in self.providers.keys():
            self.provider_health[provider_name] = ProviderHealth(provider_name)
    
    def _select_optimal_provider(self, emergency: bool = False) -> Optional[str]:
        """Select optimal provider based on health, performance, and load."""
        if emergency:
            # Emergency mode: prefer fastest provider
            candidates = self._get_ordered_provider_candidates(emergency=True)
        else:
            # Normal mode: balanced selection
            candidates = self._get_ordered_provider_candidates(emergency=False)
        
        for provider_name in candidates:
            health = self.provider_health.get(provider_name)
            if health and health.can_make_request():
                return provider_name
        
        # Fallback to any available provider
        for provider_name in self.providers.keys():
            health = self.provider_health.get(provider_name)
            if health and health.is_available():
                return provider_name
        
        return None
    
    def _get_ordered_provider_candidates(self, emergency: bool) -> List[str]:
        """Get ordered list of provider candidates based on health and performance."""
        candidates = []
        
        # Get all available providers with health scores
        provider_scores = []
        for provider_name, health in self.provider_health.items():
            if health.is_available():
                if emergency:
                    # Emergency mode: prioritize speed
                    score = (1.0 - health.average_response_time / 5000.0) * 0.7 + health.get_health_score() * 0.3
                else:
                    # Normal mode: balanced scoring
                    score = health.get_health_score()
                
                provider_scores.append((provider_name, score))
        
        # Sort by score (descending)
        provider_scores.sort(key=lambda x: x[1], reverse=True)
        
        return [name for name, _ in provider_scores]
    
    def _create_evaluation_prompts(self) -> Dict[str, EvaluationPrompt]:
        """Create domain-specific evaluation prompts."""
        # This is a simplified version - full prompts would be loaded from config
        return {
            "performance": EvaluationPrompt(
                system_prompt="You are a Kubernetes performance optimization expert.",
                evaluation_prompt="Evaluate this performance optimization plan based on safety, effectiveness, timing, and impact.",
                output_format='{"safety": {"score": 0-10, "rationale": "..."}, "effectiveness": {"score": 0-10, "rationale": "..."}, "timing": {"score": 0-10, "rationale": "..."}, "impact": {"score": 0-10, "rationale": "..."}, "overall_score": 0-10, "approval_status": "APPROVED|CONDITIONAL|REJECTED|REQUIRES_HUMAN", "risk_level": "LOW|MEDIUM|HIGH|CRITICAL", "confidence": 0-1, "rationale": "..."}',
                max_tokens=800,
                temperature=0.1
            ),
            "security": EvaluationPrompt(
                system_prompt="You are a Kubernetes security expert.",
                evaluation_prompt="Evaluate this security remediation plan with emphasis on safety and compliance.",
                output_format='{"safety": {"score": 0-10, "rationale": "..."}, "effectiveness": {"score": 0-10, "rationale": "..."}, "timing": {"score": 0-10, "rationale": "..."}, "impact": {"score": 0-10, "rationale": "..."}, "overall_score": 0-10, "approval_status": "APPROVED|CONDITIONAL|REJECTED|REQUIRES_HUMAN", "risk_level": "LOW|MEDIUM|HIGH|CRITICAL", "confidence": 0-1, "rationale": "..."}',
                max_tokens=800,
                temperature=0.1
            ),
            "general": EvaluationPrompt(
                system_prompt="You are a Kubernetes operations expert.",
                evaluation_prompt="Evaluate this Kubernetes operation plan comprehensively.",
                output_format='{"safety": {"score": 0-10, "rationale": "..."}, "effectiveness": {"score": 0-10, "rationale": "..."}, "timing": {"score": 0-10, "rationale": "..."}, "impact": {"score": 0-10, "rationale": "..."}, "overall_score": 0-10, "approval_status": "APPROVED|CONDITIONAL|REJECTED|REQUIRES_HUMAN", "risk_level": "LOW|MEDIUM|HIGH|CRITICAL", "confidence": 0-1, "rationale": "..."}',
                max_tokens=800,
                temperature=0.1
            )
        }
    
    def _select_domain_prompt_type(self, plan_type: PlanType, emergency: bool) -> str:
        """Select appropriate prompt type based on plan type."""
        if plan_type in [PlanType.SECURITY_REMEDIATION]:
            return "security"
        elif plan_type in [PlanType.PERFORMANCE_OPTIMIZATION]:
            return "performance"
        else:
            return "general"
    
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
        
        try:
            # Check cache first for performance optimization
            cache_key = self.cache_manager.generate_cache_key(plan, cluster_state, emergency)
            cached_result = self.cache_manager.get_cached_evaluation(cache_key)
            if cached_result:
                # Cache hit - return immediately
                cached_result.evaluation_id = evaluation_id  # Update with current eval ID
                evaluation_time = (time.time() - start_time) * 1000
                self.logger.info(f"⚡ Cache hit: {evaluation_time:.0f}ms vs potential {self.cache_manager.average_response_time:.0f}ms")
                self.cache_manager.update_performance_stats(evaluation_time, True)
                return cached_result
            
            # Cache miss - proceed with actual evaluation
            self.logger.debug(f"🔍 Cache miss: {cache_key[:12]}... - proceeding with LLM evaluation")
            
            # Prepare evaluation context
            if context is None:
                context = self._create_evaluation_context(cluster_state)
            
            # Get evaluation criteria
            criteria = get_evaluation_criteria(plan.plan_type)
            if emergency:
                criteria.minimum_approval_score = 5.0  # Lower threshold for emergencies
                criteria.max_acceptable_risk = RiskLevel.HIGH
            
            # Domain-aware prompt selection
            prompt_type = self._select_domain_prompt_type(plan.plan_type, emergency)
            prompt = self.evaluation_prompts[prompt_type]
            
            # Execute evaluation with fallback
            result = await self._evaluate_with_fallback(
                plan, cluster_state, context, criteria, prompt, emergency
            )
            
            # Update performance stats
            evaluation_time = (time.time() - start_time) * 1000
            self.cache_manager.update_performance_stats(evaluation_time, True)
            
            # Cache successful result
            self.cache_manager.cache_evaluation(cache_key, result)
            
            self.logger.info(f"✅ Plan evaluation completed: {evaluation_time:.0f}ms (target: {self.target_response_time_ms:.0f}ms)")
            return result
            
        except Exception as e:
            # Handle evaluation failure
            evaluation_time = (time.time() - start_time) * 1000
            self.cache_manager.update_performance_stats(evaluation_time, False)
            
            self.logger.error(f"❌ Plan evaluation failed: {e}")
            return self._create_error_result(evaluation_id, str(e), plan.plan_id)
    
    async def _evaluate_with_fallback(
        self,
        plan: K8sPlan,
        cluster_state: ClusterState,
        context: EvaluationContext,
        criteria: EvaluationCriteria,
        prompt: EvaluationPrompt,
        emergency: bool
    ) -> EvaluationResult:
        """Execute evaluation with provider fallback."""
        # Select optimal provider
        provider_name = self._select_optimal_provider(emergency)
        if not provider_name:
            raise Exception("No available LLM providers")
        
        provider = self.providers[provider_name]
        health = self.provider_health[provider_name]
        
        try:
            # Start request tracking
            estimated_cost = self.cost_estimator.estimate_request_cost(plan, provider.cost_per_1k_tokens)
            if not health.start_request(estimated_cost):
                raise Exception(f"Provider {provider_name} cannot accept request")
            
            # Create formatted prompt using the EvaluationPrompt's format_prompt method
            full_prompt = prompt.format_prompt(plan, context, criteria)
            
            # Make LLM API call
            response_start = time.time()
            llm_response = await self.llm_client.call_provider(provider, full_prompt)
            response_time = (time.time() - response_start) * 1000
            
            # Parse response
            parsed_result = self.response_parser.parse_llm_response(llm_response)
            
            # Create evaluation result
            result = EvaluationResult(
                evaluation_id=f"eval_{int(time.time() * 1000)}",
                plan_id=plan.plan_id,
                timestamp=datetime.now(),
                approval_status=ApprovalStatus(parsed_result["approval_status"]),
                overall_score=parsed_result["overall_score"],
                confidence_level=parsed_result.get("confidence", 0.8),
                risk_level=RiskLevel(parsed_result["risk_level"]),
                approval_rationale=parsed_result["rationale"],
                evaluation_duration_ms=response_time,
                provider_used=provider_name
            )
            
            # Validate result
            self.response_parser.validate_evaluation_result(result, criteria)
            
            # Complete request tracking
            actual_cost = self.cost_estimator.calculate_actual_cost(result, provider.cost_per_1k_tokens)
            health.complete_request(True, response_time, actual_cost)
            self.cache_manager.update_provider_stats(provider_name, True, response_time)
            
            return result
            
        except Exception as e:
            # Record failure
            response_time = (time.time() - response_start if 'response_start' in locals() else time.time()) * 1000
            health.complete_request(False, response_time, error_type=str(e))
            self.cache_manager.update_provider_stats(provider_name, False, response_time)
            
            self.logger.error(f"Provider {provider_name} evaluation failed: {e}")
            
            # Try fallback providers
            for fallback_provider in self.fallback_order:
                if fallback_provider != provider_name and fallback_provider in self.providers:
                    try:
                        return await self._evaluate_with_fallback(
                            plan, cluster_state, context, criteria, prompt, emergency
                        )
                    except Exception as fallback_error:
                        self.logger.warning(f"Fallback provider {fallback_provider} also failed: {fallback_error}")
                        continue
            
            # All providers failed - return graceful degradation
            return self._create_graceful_degradation_result(plan.plan_id, str(e))
    
    def _create_evaluation_context(self, cluster_state: ClusterState) -> EvaluationContext:
        """Create evaluation context from cluster state."""
        current_time = datetime.now()
        
        # Generate cluster summary
        cluster_summary = cluster_state.get_cluster_summary()
        
        return EvaluationContext(
            current_time=current_time,
            cluster_state_summary=cluster_summary,
            is_peak_time=self._is_peak_time(current_time),
            is_maintenance_window=self._is_maintenance_window(current_time),
            cluster_health_score=85.0 if cluster_state.is_healthy() else 60.0,
            resource_utilization={
                "cpu": cluster_state.cluster_cpu_usage / 100.0,
                "memory": cluster_state.cluster_memory_usage / 100.0
            }
        )
    
    def _is_peak_time(self, timestamp: datetime) -> bool:
        """Check if current time is peak hours (9 AM - 5 PM weekdays)."""
        return (
            timestamp.weekday() < 5 and  # Monday = 0, Friday = 4
            9 <= timestamp.hour < 17
        )
    
    def _is_maintenance_window(self, timestamp: datetime) -> bool:
        """Check if current time is in maintenance window (2 AM - 4 AM)."""
        return 2 <= timestamp.hour < 4
    
    def _create_error_result(self, evaluation_id: str, error_message: str, plan_id: str) -> EvaluationResult:
        """Create error result when evaluation fails."""
        return EvaluationResult(
            evaluation_id=evaluation_id,
            plan_id=plan_id,
            timestamp=datetime.now(),
            approval_status=ApprovalStatus.REQUIRES_HUMAN,
            overall_score=0.0,
            confidence_level=0.0,
            risk_level=RiskLevel.CRITICAL,
            approval_rationale=f"Evaluation failed: {error_message}",
            rejection_reasons=[f"System error: {error_message}"]
        )
    
    def _create_graceful_degradation_result(self, plan_id: str, error_message: str) -> EvaluationResult:
        """Create graceful degradation result when all providers fail."""
        return EvaluationResult(
            evaluation_id=f"degraded_{int(time.time() * 1000)}",
            plan_id=plan_id,
            timestamp=datetime.now(),
            approval_status=ApprovalStatus.REQUIRES_HUMAN,
            overall_score=5.0,  # Neutral score
            confidence_level=0.1,  # Very low confidence
            risk_level=RiskLevel.HIGH,
            approval_rationale=f"System degraded - manual review required: {error_message}",
            conditions=["Manual review required due to system issues"],
            provider_used="degraded_fallback"
        )
    
    def get_provider_health_summary(self) -> Dict[str, Any]:
        """Get comprehensive provider health summary."""
        summary = {
            "timestamp": datetime.now().isoformat(),
            "providers": {},
            "system_health": "unknown"
        }
        
        healthy_providers = 0
        total_providers = len(self.provider_health)
        
        for provider_name, health in self.provider_health.items():
            summary["providers"][provider_name] = health.get_status_summary()
            if health.is_available():
                healthy_providers += 1
        
        # Determine system health
        if healthy_providers == total_providers:
            summary["system_health"] = "healthy"
        elif healthy_providers > 0:
            summary["system_health"] = "degraded"
        else:
            summary["system_health"] = "unhealthy"
        
        summary["healthy_providers"] = healthy_providers
        summary["total_providers"] = total_providers
        
        return summary
    
    def get_evaluator_stats(self) -> Dict[str, Any]:
        """Get comprehensive evaluator statistics."""
        cache_stats = self.cache_manager.get_cache_stats()
        performance_stats = self.cache_manager.get_evaluator_stats()
        
        return {
            **performance_stats,
            "target_response_time_ms": self.target_response_time_ms,
            "performance_target_met": float(performance_stats["average_response_time_ms"].rstrip("ms")) <= self.target_response_time_ms,
            "primary_provider": self.primary_provider,
            "cache_stats": cache_stats,
            "provider_health": self.get_provider_health_summary()
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform comprehensive health check."""
        try:
            provider_health = self.get_provider_health_summary()
            evaluator_stats = self.get_evaluator_stats()
            
            # Determine overall health
            status = "healthy"
            if provider_health["system_health"] == "unhealthy":
                status = "unhealthy"
            elif provider_health["system_health"] == "degraded":
                status = "degraded"
            
            return {
                "status": status,
                "timestamp": datetime.now().isoformat(),
                "evaluator_stats": evaluator_stats,
                "provider_health": provider_health,
                "config_loaded": self.config_path.exists(),
                "components": {
                    "llm_client": "healthy" if self.llm_client else "unhealthy",
                    "response_parser": "healthy" if self.response_parser else "unhealthy",
                    "cache_manager": "healthy" if self.cache_manager else "unhealthy",
                    "cost_estimator": "healthy" if self.cost_estimator else "unhealthy"
                }
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }


# Global evaluator instance for backward compatibility
_flash_evaluator: Optional[FlashLLMEvaluator] = None


def get_flash_evaluator() -> FlashLLMEvaluator:
    """Get the global Flash LLM Evaluator instance."""
    global _flash_evaluator
    
    if _flash_evaluator is None:
        _flash_evaluator = FlashLLMEvaluator()
    
    return _flash_evaluator