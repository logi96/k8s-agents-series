"""Evaluation Cache and Performance Tracking for Flash LLM Evaluator.

Intelligent caching system with TTL, performance statistics tracking,
and cost estimation for LLM API calls.

Extracted from flash_llm_evaluator.py for better modularity and testability.
"""

import hashlib
import json
import logging
from datetime import datetime
from typing import Any, Dict, Optional

from .cluster_state_models import ClusterState
from .evaluation_models import EvaluationResult, K8sPlan

logger = logging.getLogger(__name__)


class EvaluationCacheManager:
    """Intelligent caching system with TTL and performance tracking."""
    
    def __init__(self, cache_ttl_seconds: int = 600, enable_caching: bool = True):
        self.enable_caching = enable_caching
        self.cache_ttl_seconds = cache_ttl_seconds
        
        # Cache storage
        self.evaluation_cache: Dict[str, Dict[str, Any]] = {}
        
        # Cache statistics
        self.cache_hits = 0
        self.cache_misses = 0
        
        # Performance statistics
        self.total_evaluations = 0
        self.successful_evaluations = 0
        self.average_response_time = 0.0
        self.provider_stats: Dict[str, Dict[str, Any]] = {}
        
        self.logger = logger
    
    def generate_cache_key(self, plan: K8sPlan, cluster_state: ClusterState, emergency: bool) -> str:
        """Generate intelligent cache key based on plan characteristics and cluster state.
        
        Cache key components:
        1. Plan attributes: type, target_resources, environment
        2. Cluster state digest: CPU/Memory/Pod count ranges  
        3. Context: emergency flag, time bucket (hour)
        """
        # Plan attributes
        plan_attrs = {
            "type": plan.plan_type.value,
            "target_resources": sorted(plan.target_resources),
            "affected_namespaces": sorted(plan.affected_namespaces),
            "environment": plan.environment,
            "priority": plan.priority
        }
        
        # Cluster state digest (rounded to reduce cache fragmentation)
        cluster_digest = {
            "cpu_range": int(cluster_state.cluster_cpu_usage / 10) * 10,  # 10% buckets
            "memory_range": int(cluster_state.cluster_memory_usage / 10) * 10,
            "pod_count": len(cluster_state.pods),
            "node_count": len(cluster_state.nodes),
            "has_failed_pods": any(pod.phase.value == "Failed" for pod in cluster_state.pods)
        }
        
        # Context digest
        context_digest = {
            "emergency": emergency,
            "hour_bucket": datetime.now().hour // 2 * 2,  # 2-hour buckets for time-based caching
        }
        
        # Combine all components
        cache_data = {
            "plan": plan_attrs,
            "cluster": cluster_digest, 
            "context": context_digest
        }
        
        # Generate deterministic hash
        cache_string = json.dumps(cache_data, sort_keys=True)
        cache_hash = hashlib.md5(cache_string.encode()).hexdigest()
        
        return f"eval_cache_{cache_hash[:16]}"  # 16-char prefix for readability
    
    def get_cached_evaluation(self, cache_key: str) -> Optional[EvaluationResult]:
        """Retrieve cached evaluation result if valid."""
        if not self.enable_caching:
            return None
            
        cached_entry = self.evaluation_cache.get(cache_key)
        if not cached_entry:
            self.cache_misses += 1
            return None
        
        # Check TTL
        cache_time = datetime.fromisoformat(cached_entry["timestamp"])
        age_seconds = (datetime.now() - cache_time).total_seconds()
        
        if age_seconds > self.cache_ttl_seconds:
            # Cache expired, remove entry
            del self.evaluation_cache[cache_key]
            self.cache_misses += 1
            return None
        
        # Cache hit
        self.cache_hits += 1
        cached_result = cached_entry["result"]
        
        # Update timestamp for cache hit but preserve evaluation_id
        cached_result.timestamp = datetime.now()
        
        self.logger.info(f"🎯 Cache HIT: {cache_key[:12]}... (age: {age_seconds:.0f}s)")
        return cached_result
    
    def cache_evaluation(self, cache_key: str, result: EvaluationResult) -> None:
        """Cache evaluation result with TTL."""
        if not self.enable_caching:
            return
            
        # Store result with metadata
        cache_entry = {
            "result": result,
            "timestamp": datetime.now().isoformat(),
            "cache_key": cache_key
        }
        
        self.evaluation_cache[cache_key] = cache_entry
        
        # Periodic cleanup (every 10 cache operations)
        if (self.cache_hits + self.cache_misses) % 10 == 0:
            self.cleanup_expired_cache()
            
        self.logger.debug(f"💾 Cached evaluation: {cache_key[:12]}...")
    
    def cleanup_expired_cache(self) -> None:
        """Remove expired cache entries."""
        current_time = datetime.now()
        expired_keys = []
        
        for cache_key, entry in self.evaluation_cache.items():
            cache_time = datetime.fromisoformat(entry["timestamp"])
            age_seconds = (current_time - cache_time).total_seconds()
            
            if age_seconds > self.cache_ttl_seconds:
                expired_keys.append(cache_key)
        
        for key in expired_keys:
            del self.evaluation_cache[key]
            
        if expired_keys:
            self.logger.debug(f"🧹 Cleaned up {len(expired_keys)} expired cache entries")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get caching performance statistics."""
        total_requests = self.cache_hits + self.cache_misses
        hit_rate = (self.cache_hits / total_requests * 100) if total_requests > 0 else 0.0
        
        return {
            "cache_enabled": self.enable_caching,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses,
            "hit_rate_percent": round(hit_rate, 1),
            "cache_size": len(self.evaluation_cache),
            "ttl_seconds": self.cache_ttl_seconds,
            "estimated_time_saved_ms": self.cache_hits * self.average_response_time
        }
    
    def update_performance_stats(self, evaluation_time: float, success: bool) -> None:
        """Update performance statistics."""
        self.total_evaluations += 1
        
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
    
    def update_provider_stats(self, provider_name: str, success: bool, response_time: float) -> None:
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
            "provider_stats": self.provider_stats
        }


class LLMCostEstimator:
    """Cost estimation for LLM API calls."""
    
    @staticmethod
    def estimate_request_cost(plan: K8sPlan, provider_cost_per_1k_tokens: float) -> float:
        """Phase 2: Estimate API request cost based on plan complexity and provider rates."""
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
        cost = (total_tokens / 1000.0) * provider_cost_per_1k_tokens
        
        return round(cost, 6)  # Round to 6 decimal places for micro-costs
    
    @staticmethod
    def calculate_actual_cost(result: EvaluationResult, provider_cost_per_1k_tokens: float) -> float:
        """Phase 2: Calculate actual API request cost based on response."""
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
        cost = (estimated_tokens / 1000.0) * provider_cost_per_1k_tokens
        
        return round(cost, 6)