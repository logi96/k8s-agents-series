#!/usr/bin/env python3
"""
Simple Flash LLM Evaluator Debug Test.

Debug single evaluation to identify exact failure point.
"""

import asyncio
import logging
from datetime import datetime
from pathlib import Path
import sys

# Add project root to path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from agents.shared.flash_llm_evaluator import get_flash_evaluator
from agents.shared.evaluation_models import K8sPlan, PlanType, EvaluationContext
from agents.shared.cluster_state_models import ClusterState

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)


async def simple_debug_test():
    """Simple debug test of Flash LLM Evaluator."""
    print("🐛 Flash LLM Evaluator Debug Test")
    print("=" * 50)
    
    # Get evaluator
    evaluator = get_flash_evaluator()
    
    # Create simple test plan
    test_plan = K8sPlan(
        plan_id="debug_test_001",
        plan_type=PlanType.GENERAL,
        title="Simple test plan",
        description="Basic plan for debugging Flash LLM evaluation"
    )
    
    # Create simple cluster state
    test_cluster = ClusterState(
        timestamp=datetime.now(),
        collection_duration_ms=100.0,
        cluster_cpu_usage=50.0,
        cluster_memory_usage=60.0
    )
    
    # Create simple context
    test_context = EvaluationContext(
        current_time=datetime.now(),
        cluster_state_summary=test_cluster.get_summary(),
        cluster_health_score=90.0,
        resource_utilization={"cpu": 50.0, "memory": 60.0}
    )
    
    print(f"📋 Test Plan: {test_plan.title}")
    print(f"🏥 Cluster Health: {test_context.cluster_health_score}")
    print(f"⚙️  Primary Provider: {evaluator.primary_provider}")
    print(f"🔧 Fallback Order: {evaluator.fallback_order}")
    print(f"⏱️  Timeout: {evaluator.fallback_timeout_ms}ms")
    print()
    
    try:
        print("🚀 Starting evaluation...")
        start_time = datetime.now()
        
        result = await evaluator.evaluate_plan(
            plan=test_plan,
            cluster_state=test_cluster,
            context=test_context,
            emergency=False
        )
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds() * 1000
        
        print(f"✅ Evaluation completed in {duration:.0f}ms")
        print(f"📊 Result:")
        print(f"   Status: {result.approval_status.value}")
        print(f"   Score: {result.overall_score}/10")
        print(f"   Risk: {result.risk_level.value}")
        print(f"   Provider: {result.evaluator_model}")
        print(f"   Confidence: {result.confidence_level * 100:.1f}%")
        print(f"   Duration: {result.evaluation_duration_ms:.0f}ms")
        print()
        print(f"📝 Rationale: {result.approval_rationale[:200]}...")
        
    except Exception as e:
        print(f"❌ Evaluation failed: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(simple_debug_test())