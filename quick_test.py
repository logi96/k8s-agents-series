#!/usr/bin/env python3
"""
빠른 테스트 실행 및 첫 번째 실패 분석
"""

import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def test_imports():
    """Import 오류 직접 테스트"""
    print("=" * 60)
    print("Import 테스트 시작")
    print("=" * 60)
    
    # 1. 가장 기본적인 import 테스트
    try:
        from agents.shared.flash_llm_evaluator import FlashLLMEvaluator
        print("✅ flash_llm_evaluator import 성공")
    except Exception as e:
        print(f"❌ flash_llm_evaluator import 실패: {e}")
    
    try:
        from agents.shared.evaluation_models import (
            K8sPlan, PlanType, EvaluationResult, ApprovalStatus, RiskLevel
        )
        print("✅ evaluation_models import 성공")
    except Exception as e:
        print(f"❌ evaluation_models import 실패: {e}")
    
    try:
        from agents.shared.cluster_state_models import (
            ClusterState, NodeInfo, NodeStatus, PodInfo, PodPhase
        )
        print("✅ cluster_state_models import 성공")
    except Exception as e:
        print(f"❌ cluster_state_models import 실패: {e}")
    
    # 2. 문제가 될 수 있는 import 테스트
    try:
        from agents.shared.mcp_state_collector import MCPStateCollector
        print("✅ mcp_state_collector import 성공")
    except Exception as e:
        print(f"❌ mcp_state_collector import 실패: {e}")
    
    try:
        from agents.shared.data_models import (
            TaskType, Priority, ExecutionStatus, AgentResponse, ExecutionContext,
            ExecutionPlan, ExecutionStep, ToolResult, Recommendation,
            InfrastructureRecommendation, WebServiceRecommendation
        )
        print("✅ data_models import 성공")
    except Exception as e:
        print(f"❌ data_models import 실패: {e}")
    
    try:
        from agents.master.k8s_orchestrator import K8sMasterOrchestrator
        print("✅ k8s_orchestrator import 성공")
    except Exception as e:
        print(f"❌ k8s_orchestrator import 실패: {e}")
    
    try:
        from agents.shared.k8s_query_classifier import K8sQueryClassifier, K8sQueryAnalysis
        print("✅ k8s_query_classifier import 성공")
    except Exception as e:
        print(f"❌ k8s_query_classifier import 실패: {e}")
    
    try:
        from agents.shared.orchestrator_patterns import (
            CollaborationResult, CollaborationMode, OrchestrationTask, OrchestrationStrategy
        )
        print("✅ orchestrator_patterns import 성공")
    except Exception as e:
        print(f"❌ orchestrator_patterns import 실패: {e}")

def test_basic_instantiation():
    """기본 객체 생성 테스트"""
    print("\n" + "=" * 60)
    print("기본 객체 생성 테스트")
    print("=" * 60)
    
    try:
        from agents.shared.flash_llm_evaluator import FlashLLMEvaluator
        evaluator = FlashLLMEvaluator()
        print("✅ FlashLLMEvaluator 생성 성공")
    except Exception as e:
        print(f"❌ FlashLLMEvaluator 생성 실패: {e}")
    
    try:
        from agents.shared.mcp_state_collector import MCPStateCollector
        collector = MCPStateCollector()
        print("✅ MCPStateCollector 생성 성공")
    except Exception as e:
        print(f"❌ MCPStateCollector 생성 실패: {e}")

if __name__ == "__main__":
    test_imports()
    test_basic_instantiation()
    
    print("\n" + "=" * 60)
    print("분석 결과:")
    print("- Import 실패가 있다면 해당 모듈의 의존성 문제")
    print("- 모든 import가 성공하면 테스트 설정이나 Mock 문제일 가능성")
    print("=" * 60)