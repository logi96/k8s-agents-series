"""K8s Master Orchestrator - Enhanced Multi-Agent Workflow Coordination.

K8s Intelligent Operations System의 핵심 컴포넌트입니다.
자연어 쿼리를 분석하여 적절한 팀 에이전트로 라우팅하고
멀티 에이전트 워크플로우를 통합 조율합니다.

Enhanced Features:
- Advanced Complex Query Processing
- Multi-Agent Workflow Orchestration  
- Intelligent Agent Routing with Load Balancing
- Sophisticated Response Synthesis
- Conflict Resolution and Resource Management

TeamA 핵심 완성: Day 10까지 Critical Path 완료하여 TeamB/TeamC 통합 가능
"""

import asyncio
import logging
from collections import defaultdict
from dataclasses import asdict
from datetime import datetime, timedelta
from typing import Any, cast, Dict, List, Optional, Set, Tuple

from ..shared.execution_engine import ExecutionEngine
from ..shared.k8s_base_agent import K8sBaseAgent
from ..shared.k8s_models import (
    K8sAgentResponse,
    K8sMetric,
    K8sTaskType,
    base_task_to_k8s_task,
    create_k8s_agent_response,
)
from ..shared.k8s_query_classifier import K8sQueryAnalysis, K8sQueryClassifier
from ..shared.orchestrator import AgentOrchestrator
from ..shared.orchestrator_patterns import (
    OrchestrationStrategy,
    OrchestrationTask,
    OrchestrationPatternFactory,
    CollaborationMode,
    CollaborationResult,
    AgentCapability
)
from ..shared.cluster_state_models import ClusterState
from ..shared.evaluation_models import K8sPlan


class K8sMasterOrchestrator(AgentOrchestrator):
    """K8s 전용 마스터 오케스트레이터 - Enhanced Multi-Agent Coordination.

    K8s 도메인에 특화된 자연어 쿼리 처리 및 에이전트 라우팅을 담당합니다.
    TeamA(Operations), TeamB(Security), TeamC(Deployment) 에이전트들을 관리합니다.

    Enhanced Features:
    - 복합 쿼리 분해 및 병렬/순차 처리
    - 지능형 에이전트 라우팅 (우선순위, 로드밸런싱, 장애 대응)
    - 정교한 응답 합성 및 충돌 해결
    - 리소스 인식 오케스트레이션

    Critical Path: Week 2 Day 10까지 완성 필수
    """

    def __init__(self) -> None:
        """K8s 마스터 오케스트레이터 초기화."""
        # K8s 전용 분류기와 실행 엔진 사용
        k8s_classifier = K8sQueryClassifier()
        execution_engine = ExecutionEngine()

        super().__init__(execution_engine=execution_engine, classifier=k8s_classifier)

        # K8s 전용 속성
        self.k8s_agents: Dict[str, K8sBaseAgent] = {}
        self.task_routing: Dict[K8sTaskType, List[str]] = {}
        self.agent_capabilities: Dict[str, AgentCapability] = {}
        self.k8s_logger = logging.getLogger("k8s.orchestrator")

        # Enhanced Orchestration Components
        self.pattern_factory = OrchestrationPatternFactory()
        self.cluster_state: Optional[ClusterState] = None  # Initialize cluster state tracking (loaded on demand)
        self.active_tasks: Dict[str, OrchestrationTask] = {}
        self.task_counter = 0
        
        # Performance Tracking
        self.k8s_queries_processed = 0
        self.mixed_queries_count = 0
        self.complex_queries_count = 0
        self.average_response_time = 0.0
        self.agent_performance_stats: Dict[str, Dict[str, float]] = defaultdict(dict)
        
        # Intelligent Routing
        self.agent_load_tracking: Dict[str, float] = {}
        self.agent_priority_weights: Dict[str, float] = {}
        self.failure_recovery_strategies: Dict[str, str] = {}

        self.k8s_logger.info("K8s Master Orchestrator initialized with enhanced multi-agent coordination")

    def register_k8s_agent(self, agent: K8sBaseAgent, 
                          capabilities: List[str] = None,
                          priority_weight: float = 1.0,
                          max_concurrent_tasks: int = 5) -> None:
        """K8s 에이전트 등록 (Enhanced with capabilities).

        Args:
            agent: 등록할 K8s 에이전트 (SecurityAgent, DeploymentAgent 등)
            capabilities: 추가 에이전트 역량
            priority_weight: 우선순위 가중치
            max_concurrent_tasks: 최대 동시 작업 수

        """
        # 기본 등록
        self.register_agent(agent)

        # K8s 전용 등록
        self.k8s_agents[agent.name] = agent
        
        # Enhanced Agent Capability Registration
        agent_capability = AgentCapability(
            agent_name=agent.name,
            task_types=agent.k8s_capabilities,
            specializations=capabilities or [],
            max_concurrent_tasks=max_concurrent_tasks,
            availability_score=1.0,
            quality_score=1.0
        )
        self.agent_capabilities[agent.name] = agent_capability

        # K8s 작업 유형별 라우팅 업데이트
        for capability in agent.k8s_capabilities:
            if capability not in self.task_routing:
                self.task_routing[capability] = []
            self.task_routing[capability].append(agent.name)

        # 우선순위 및 로드 추적 초기화
        self.agent_priority_weights[agent.name] = priority_weight
        self.agent_load_tracking[agent.name] = 0.0
        self.agent_performance_stats[agent.name] = {
            "success_rate": 1.0,
            "avg_response_time": 0.0,
            "quality_score": 1.0
        }

        self.k8s_logger.info(
            f"Enhanced K8s agent registration: '{agent.name}' with capabilities: "
            f"{[cap.value for cap in agent.k8s_capabilities]}, "
            f"specializations: {capabilities}, priority: {priority_weight}"
        )

    async def process_k8s_query(
        self,
        query: str,
        context: Dict[str, Any] | None = None,
        execute: bool = False,
        auto_approve: bool = False,
        emergency: bool = False,
    ) -> Dict[str, Any]:
        """K8s 전용 쿼리 처리 (Enhanced Multi-Agent Workflow).

        Args:
            query: 사용자의 자연어 쿼리
            context: K8s 컨텍스트 (namespace, cluster 등)
            execute: 권장사항 자동 실행 여부
            auto_approve: 자동 승인 여부
            emergency: 긴급 상황 여부

        Returns:
            K8s 처리 결과 (Enhanced with orchestration details)

        """
        self.k8s_queries_processed += 1
        self.task_counter += 1
        task_id = f"k8s_task_{self.task_counter}"
        start_time = datetime.now()

        try:
            # 1. Enhanced K8s Query Analysis
            analysis = await self._enhanced_query_analysis(query, context, emergency)

            # 2. Complex Query Detection and Workflow Planning
            orchestration_plan = await self._create_orchestration_plan(
                task_id, query, analysis, context, emergency
            )

            # 3. Multi-Agent Workflow Execution
            execution_result = await self._execute_orchestration_workflow(
                orchestration_plan, execute, auto_approve
            )

            # 4. Enhanced Response Synthesis
            synthesized_response = await self._enhanced_response_synthesis(
                analysis, execution_result, orchestration_plan
            )

            # 5. Performance Metrics Update
            processing_time = (datetime.now() - start_time).total_seconds()
            await self._update_performance_metrics(
                orchestration_plan.assigned_agents, processing_time, 
                execution_result.consensus_achieved
            )

            # 6. Build Final Response
            return self._build_enhanced_k8s_response(
                task_id=task_id,
                query=query,
                analysis=analysis,
                orchestration_plan=orchestration_plan,
                execution_result=execution_result,
                synthesized_response=synthesized_response,
                processing_time=processing_time,
            )

        except Exception as e:
            self.k8s_logger.error(f"Enhanced K8s query processing failed: {str(e)}")
            return self._create_enhanced_error_response(query, str(e), task_id)

        finally:
            # Cleanup active task
            if task_id in self.active_tasks:
                del self.active_tasks[task_id]

    async def _enhanced_query_analysis(
        self, query: str, context: Dict[str, Any] | None, emergency: bool
    ) -> K8sQueryAnalysis:
        """Enhanced query analysis with complex pattern detection."""
        classifier = self.classifier
        
        if hasattr(classifier, "analyze_k8s_query"):
            analysis = await classifier.analyze_k8s_query(query, context)
        else:
            # Fallback to basic classification
            task_types = await classifier.classify(query, context or {})
            from ..shared.k8s_models import K8sContext
            
            primary_k8s_task = (
                base_task_to_k8s_task(task_types[0])
                if task_types
                else K8sTaskType.OPERATIONS
            )
            secondary_k8s_tasks = []
            if len(task_types) > 1:
                for task in task_types[1:]:
                    k8s_task = base_task_to_k8s_task(task)
                    if k8s_task:
                        secondary_k8s_tasks.append(k8s_task)

            analysis = K8sQueryAnalysis(
                primary_task=primary_k8s_task or K8sTaskType.OPERATIONS,
                secondary_tasks=secondary_k8s_tasks,
                confidence_score=0.8,
                extracted_context=K8sContext(),
                mixed_query=len(task_types) > 1,
                complexity="simple",
            )

        # Enhanced analysis with emergency context
        if emergency:
            analysis.complexity = "complex"
            # 긴급 상황에서는 Operations 팀 우선순위 증가
            if K8sTaskType.OPERATIONS not in [analysis.primary_task] + analysis.secondary_tasks:
                analysis.secondary_tasks.append(K8sTaskType.OPERATIONS)

        # Complex query counter update
        if analysis.mixed_query or analysis.complexity == "complex":
            self.mixed_queries_count += 1
            if analysis.complexity == "complex":
                self.complex_queries_count += 1

        return analysis

    async def _create_orchestration_plan(
        self,
        task_id: str,
        query: str,
        analysis: K8sQueryAnalysis,
        context: Dict[str, Any] | None,
        emergency: bool
    ) -> OrchestrationTask:
        """Create orchestration plan based on query analysis."""
        
        # Determine orchestration strategy
        strategy = self._determine_orchestration_strategy(analysis, emergency)
        
        # Select agents based on intelligent routing
        selected_agents = await self._intelligent_agent_selection(
            analysis, emergency, strategy
        )
        
        # Determine collaboration mode
        collaboration_mode = self._determine_collaboration_mode(analysis, len(selected_agents))
        
        # Create orchestration task
        orchestration_task = OrchestrationTask(
            task_id=task_id,
            query=query,
            task_type=analysis.primary_task,
            priority="high" if emergency else "medium",
            assigned_agents=selected_agents,
            required_capabilities=self._extract_required_capabilities(analysis),
            resource_requirements=self._extract_resource_requirements(analysis, context),
            collaboration_mode=collaboration_mode,
            strategy=strategy,
            context=context or {},
            consensus_threshold=0.7 if analysis.mixed_query else 0.8,
            quality_threshold=0.8,
            timeout_minutes=10 if emergency else 30
        )
        
        # Track active task
        self.active_tasks[task_id] = orchestration_task
        
        self.k8s_logger.info(
            f"Orchestration plan created: {task_id} | Strategy: {strategy.value} | "
            f"Agents: {selected_agents} | Mode: {collaboration_mode.value}"
        )
        
        return orchestration_task

    def _determine_orchestration_strategy(
        self, analysis: K8sQueryAnalysis, emergency: bool
    ) -> OrchestrationStrategy:
        """Determine optimal orchestration strategy."""
        
        if emergency:
            # 긴급 상황에서는 병렬 처리로 빠른 응답
            return OrchestrationStrategy.PARALLEL
        
        if analysis.mixed_query and len(analysis.secondary_tasks) > 1:
            # 복잡한 혼합 쿼리는 협업 모드
            return OrchestrationStrategy.COLLABORATIVE
            
        if analysis.complexity == "complex":
            # 복잡한 쿼리는 순차 처리로 의존성 관리
            return OrchestrationStrategy.SEQUENTIAL
            
        if len(analysis.secondary_tasks) > 0:
            # 보조 작업이 있으면 병렬 처리
            return OrchestrationStrategy.PARALLEL
            
        # 단일 도메인 쿼리는 단일 에이전트
        return OrchestrationStrategy.SINGLE_AGENT

    async def _intelligent_agent_selection(
        self, 
        analysis: K8sQueryAnalysis, 
        emergency: bool,
        strategy: OrchestrationStrategy
    ) -> List[str]:
        """Intelligent agent selection with load balancing and priority."""
        
        all_task_types = [analysis.primary_task] + analysis.secondary_tasks
        selected_agents = []
        
        for task_type in all_task_types:
            if task_type == K8sTaskType.MIXED:
                continue
                
            # Get candidate agents
            candidate_agents = self.task_routing.get(task_type, [])
            
            if not candidate_agents:
                self.k8s_logger.warning(f"No agents available for task type: {task_type}")
                continue
                
            # Intelligent selection based on multiple factors
            best_agent = await self._select_best_agent_with_intelligence(
                candidate_agents, task_type, emergency
            )
            
            if best_agent and best_agent not in selected_agents:
                selected_agents.append(best_agent)
        
        # Fallback: ensure at least one agent is selected
        if not selected_agents and analysis.primary_task in self.task_routing:
            fallback_agents = self.task_routing[analysis.primary_task]
            if fallback_agents:
                selected_agents.append(fallback_agents[0])
        
        # Strategy-specific agent selection adjustment
        if strategy == OrchestrationStrategy.SINGLE_AGENT and len(selected_agents) > 1:
            # Keep only the best agent
            selected_agents = selected_agents[:1]
        elif strategy == OrchestrationStrategy.COMPETITIVE and len(selected_agents) < 2:
            # Need multiple agents for competition
            selected_agents = await self._expand_agent_selection_for_competition(
                analysis.primary_task, selected_agents
            )
            
        return selected_agents

    async def _select_best_agent_with_intelligence(
        self, 
        candidate_agents: List[str], 
        task_type: K8sTaskType, 
        emergency: bool
    ) -> Optional[str]:
        """Select best agent using intelligent scoring."""
        
        best_agent = None
        best_score = 0.0
        
        for agent_name in candidate_agents:
            if agent_name not in self.k8s_agents:
                continue
                
            agent = self.k8s_agents[agent_name]
            
            # Calculate comprehensive score
            score = 0.0
            
            # 1. Load balancing factor (lower load = higher score)
            current_load = self.agent_load_tracking.get(agent_name, 0.0)
            load_factor = max(0.0, 1.0 - (current_load / 100.0))
            score += load_factor * 0.3
            
            # 2. Performance history factor
            perf_stats = self.agent_performance_stats.get(agent_name, {})
            success_rate = perf_stats.get("success_rate", 1.0)
            quality_score = perf_stats.get("quality_score", 1.0)
            score += success_rate * 0.3
            score += quality_score * 0.2
            
            # 3. Priority weight factor
            priority_weight = self.agent_priority_weights.get(agent_name, 1.0)
            score += priority_weight * 0.1
            
            # 4. Task type specialization bonus
            if hasattr(agent, 'specializations'):
                if task_type.value in getattr(agent, 'specializations', []):
                    score += 0.1
                    
            # 5. Emergency response capability
            if emergency and hasattr(agent, 'emergency_capable'):
                if getattr(agent, 'emergency_capable', False):
                    score += 0.2
            
            # 6. Availability check
            capability = self.agent_capabilities.get(agent_name)
            if capability:
                if capability.current_load >= capability.max_concurrent_tasks:
                    score *= 0.1  # Heavily penalize overloaded agents
                    
                score *= capability.availability_score
            
            if score > best_score:
                best_score = score
                best_agent = agent_name
        
        return best_agent

    async def _expand_agent_selection_for_competition(
        self, primary_task: K8sTaskType, current_agents: List[str]
    ) -> List[str]:
        """Expand agent selection for competitive execution."""
        expanded_agents = current_agents.copy()
        
        # Get all agents capable of handling the primary task
        candidate_agents = self.task_routing.get(primary_task, [])
        
        for agent_name in candidate_agents:
            if agent_name not in expanded_agents and len(expanded_agents) < 3:
                expanded_agents.append(agent_name)
                
        return expanded_agents

    def _determine_collaboration_mode(
        self, analysis: K8sQueryAnalysis, num_agents: int
    ) -> CollaborationMode:
        """Determine collaboration mode based on analysis."""
        
        if num_agents == 1:
            return CollaborationMode.INDEPENDENT
            
        if analysis.mixed_query and analysis.complexity == "complex":
            return CollaborationMode.CONSENSUS_BUILDING
            
        if analysis.complexity == "complex":
            return CollaborationMode.COOPERATIVE
            
        if num_agents > 2:
            return CollaborationMode.COMPETITIVE
            
        return CollaborationMode.COOPERATIVE

    def _extract_required_capabilities(self, analysis: K8sQueryAnalysis) -> List[str]:
        """Extract required capabilities from analysis."""
        capabilities = []
        
        # Add capabilities based on task types
        for task_type in [analysis.primary_task] + analysis.secondary_tasks:
            if task_type == K8sTaskType.OPERATIONS:
                capabilities.extend(["monitoring", "performance_analysis", "scaling"])
            elif task_type == K8sTaskType.SECURITY:
                capabilities.extend(["vulnerability_scanning", "compliance_check", "security_analysis"])
            elif task_type == K8sTaskType.DEPLOYMENT:
                capabilities.extend(["deployment", "rollback", "configuration_management"])
                
        return list(set(capabilities))

    def _extract_resource_requirements(
        self, analysis: K8sQueryAnalysis, context: Dict[str, Any] | None
    ) -> List[str]:
        """Extract resource requirements from analysis."""
        resources = []
        
        if context:
            # Extract from context
            if "namespace" in context:
                resources.append(f"namespace:{context['namespace']}")
            if "deployment" in context:
                resources.append(f"deployment:{context['deployment']}")
                
        # Extract from query context
        extracted_context = analysis.extracted_context
        if extracted_context.namespace and extracted_context.namespace != "default":
            resources.append(f"namespace:{extracted_context.namespace}")
            
        return resources

    async def _execute_orchestration_workflow(
        self, 
        orchestration_plan: OrchestrationTask, 
        execute: bool, 
        auto_approve: bool
    ) -> CollaborationResult:
        """Execute orchestration workflow using appropriate pattern."""
        
        # Get appropriate orchestration pattern
        pattern = self.pattern_factory.get_suitable_pattern(orchestration_plan)
        
        if not pattern:
            pattern = self.pattern_factory.get_pattern(OrchestrationStrategy.SINGLE_AGENT)
            self.k8s_logger.warning(f"No suitable pattern found, using single agent fallback")
        
        self.k8s_logger.info(
            f"Executing orchestration workflow: {orchestration_plan.task_id} "
            f"using pattern: {pattern.name}"
        )
        
        # Update agent loads
        for agent_name in orchestration_plan.assigned_agents:
            current_load = self.agent_load_tracking.get(agent_name, 0.0)
            self.agent_load_tracking[agent_name] = min(100.0, current_load + 20.0)
        
        try:
            # Execute with the selected pattern
            result = await pattern.execute(
                task=orchestration_plan,
                agents=self.k8s_agents,
                cluster_state=self.cluster_state
            )
            
            return result
            
        except Exception as e:
            self.k8s_logger.error(f"Orchestration workflow execution failed: {str(e)}")
            
            # Attempt recovery with single agent fallback
            if pattern.name != "SingleAgent":
                self.k8s_logger.info("Attempting recovery with single agent pattern")
                fallback_pattern = self.pattern_factory.get_pattern(OrchestrationStrategy.SINGLE_AGENT)
                
                # Modify plan for single agent
                fallback_plan = orchestration_plan
                if fallback_plan.assigned_agents:
                    fallback_plan.assigned_agents = fallback_plan.assigned_agents[:1]
                
                try:
                    return await fallback_pattern.execute(
                        task=fallback_plan,
                        agents=self.k8s_agents,
                        cluster_state=self.cluster_state
                    )
                except Exception as fallback_error:
                    self.k8s_logger.error(f"Fallback execution also failed: {str(fallback_error)}")
            
            # Create error result
            return CollaborationResult(
                task_id=orchestration_plan.task_id,
                participating_agents=orchestration_plan.assigned_agents,
                collaboration_mode=orchestration_plan.collaboration_mode,
                individual_results={agent: {"success": False, "error": str(e)} 
                                 for agent in orchestration_plan.assigned_agents},
                consensus_achieved=False,
                consensus_score=0.0,
                execution_time_ms=0.0
            )
            
        finally:
            # Update agent loads (decrease after task completion)
            for agent_name in orchestration_plan.assigned_agents:
                current_load = self.agent_load_tracking.get(agent_name, 0.0)
                self.agent_load_tracking[agent_name] = max(0.0, current_load - 15.0)

    async def _enhanced_response_synthesis(
        self,
        analysis: K8sQueryAnalysis,
        execution_result: CollaborationResult,
        orchestration_plan: OrchestrationTask,
    ) -> Dict[str, Any]:
        """Enhanced response synthesis with conflict resolution."""
        
        synthesized = {
            "status": "success" if execution_result.consensus_achieved else "partial",
            "summary": [],
            "recommendations": [],
            "actions": [],
            "k8s_metrics": [],
            "resources_affected": [],
            "errors": [],
            "warnings": [],
            "orchestration_details": {
                "strategy": orchestration_plan.strategy.value,
                "collaboration_mode": orchestration_plan.collaboration_mode.value,
                "participating_agents": execution_result.participating_agents,
                "consensus_achieved": execution_result.consensus_achieved,
                "consensus_score": execution_result.consensus_score,
                "conflict_resolution_applied": execution_result.conflict_resolution_applied,
                "execution_time_ms": execution_result.execution_time_ms
            }
        }
        
        # Process individual agent results
        for agent_name, agent_result in execution_result.individual_results.items():
            if isinstance(agent_result, dict):
                success = agent_result.get("success", False)
                
                if success:
                    # Extract successful results
                    if "summary" in agent_result:
                        synthesized["summary"].append(f"[{agent_name}] {agent_result['summary']}")
                    
                    if "recommendations" in agent_result:
                        recs = agent_result["recommendations"]
                        if isinstance(recs, list):
                            synthesized["recommendations"].extend(recs)
                        elif isinstance(recs, str):
                            synthesized["recommendations"].append(recs)
                    
                    if "actions" in agent_result:
                        actions = agent_result["actions"]
                        if isinstance(actions, list):
                            synthesized["actions"].extend(actions)
                        elif isinstance(actions, dict):
                            synthesized["actions"].append(actions)
                    
                    # Extract K8s-specific data
                    if "k8s_metrics" in agent_result:
                        synthesized["k8s_metrics"].extend(agent_result["k8s_metrics"])
                    
                    if "resources_affected" in agent_result:
                        synthesized["resources_affected"].extend(agent_result["resources_affected"])
                    
                else:
                    # Handle errors
                    error_msg = agent_result.get("error", f"Agent {agent_name} failed")
                    synthesized["errors"].append(f"[{agent_name}] {error_msg}")
        
        # Process consensus result if available
        if execution_result.consensus_result:
            consensus = execution_result.consensus_result
            
            if isinstance(consensus, dict):
                if "summary" in consensus:
                    synthesized["summary"].append(f"[Consensus] {consensus['summary']}")
                
                if "recommendations" in consensus:
                    recs = consensus["recommendations"]
                    if isinstance(recs, list):
                        synthesized["recommendations"].extend(recs)
                
                if "winner" in consensus:
                    winner_result = consensus.get("winning_result", {})
                    synthesized["orchestration_details"]["winner"] = consensus["winner"]
                    synthesized["orchestration_details"]["winning_score"] = consensus.get("winning_score", 0.0)
        
        # Conflict resolution and deduplication
        synthesized["recommendations"] = list(set(synthesized["recommendations"]))
        synthesized["resources_affected"] = list(set(synthesized["resources_affected"]))
        
        # Quality assessment
        if execution_result.quality_scores:
            avg_quality = sum(execution_result.quality_scores.values()) / len(execution_result.quality_scores)
            synthesized["orchestration_details"]["average_quality_score"] = avg_quality
        
        return synthesized

    async def _update_performance_metrics(
        self, 
        agent_names: List[str], 
        processing_time: float, 
        success: bool
    ) -> None:
        """Update performance metrics for agents."""
        
        for agent_name in agent_names:
            if agent_name in self.agent_performance_stats:
                stats = self.agent_performance_stats[agent_name]
                
                # Update success rate with exponential moving average
                current_success = stats.get("success_rate", 1.0)
                new_success_rate = 0.9 * current_success + 0.1 * (1.0 if success else 0.0)
                stats["success_rate"] = new_success_rate
                
                # Update response time
                current_time = stats.get("avg_response_time", 0.0)
                new_avg_time = 0.8 * current_time + 0.2 * processing_time
                stats["avg_response_time"] = new_avg_time
                
                # Update quality score based on success and response time
                time_factor = max(0.5, 1.0 - (processing_time / 30.0))  # Penalty for slow responses
                quality_score = new_success_rate * time_factor
                stats["quality_score"] = quality_score
                
                # Update agent capability
                if agent_name in self.agent_capabilities:
                    capability = self.agent_capabilities[agent_name]
                    capability.availability_score = min(1.0, new_success_rate + 0.1)
                    capability.quality_score = quality_score

        # Update global metrics
        self._update_average_response_time(processing_time)

    def _build_enhanced_k8s_response(
        self,
        task_id: str,
        query: str,
        analysis: K8sQueryAnalysis,
        orchestration_plan: OrchestrationTask,
        execution_result: CollaborationResult,
        synthesized_response: Dict[str, Any],
        processing_time: float,
    ) -> Dict[str, Any]:
        """Build enhanced K8s response with orchestration details."""
        
        return {
            "status": synthesized_response["status"],
            "task_id": task_id,
            "query": query,
            "k8s_analysis": {
                "primary_task": analysis.primary_task.value,
                "secondary_tasks": [t.value for t in analysis.secondary_tasks],
                "confidence_score": analysis.confidence_score,
                "complexity": analysis.complexity,
                "mixed_query": analysis.mixed_query,
                "extracted_context": asdict(analysis.extracted_context),
            },
            "orchestration": synthesized_response["orchestration_details"],
            "response": self._create_enhanced_k8s_action_plan(synthesized_response),
            "execution_summary": {
                "consensus_achieved": execution_result.consensus_achieved,
                "consensus_score": execution_result.consensus_score,
                "participating_agents": execution_result.participating_agents,
                "collaboration_mode": execution_result.collaboration_mode.value,
                "execution_time_ms": execution_result.execution_time_ms,
                "quality_scores": execution_result.quality_scores,
            },
            "k8s_metrics": synthesized_response.get("k8s_metrics", []),
            "resources_affected": synthesized_response.get("resources_affected", []),
            "processing_time": processing_time,
            "timestamp": datetime.now().isoformat(),
        }

    def _create_enhanced_k8s_action_plan(self, synthesized_response: Dict[str, Any]) -> str:
        """Create enhanced K8s action plan with orchestration context."""
        plan = []

        # Orchestration Overview
        orchestration = synthesized_response.get("orchestration_details", {})
        plan.append("## 🎯 Multi-Agent Orchestration Overview")
        plan.append(f"**Strategy**: {orchestration.get('strategy', 'N/A')}")
        plan.append(f"**Collaboration Mode**: {orchestration.get('collaboration_mode', 'N/A')}")
        plan.append(f"**Participating Agents**: {', '.join(orchestration.get('participating_agents', []))}")
        
        if orchestration.get('consensus_achieved'):
            plan.append(f"✅ **Consensus Achieved** (Score: {orchestration.get('consensus_score', 0):.2f})")
        else:
            plan.append(f"⚠️ **Partial Consensus** (Score: {orchestration.get('consensus_score', 0):.2f})")
        
        if orchestration.get('conflict_resolution_applied'):
            plan.append("🔧 **Conflict Resolution Applied**")
            
        plan.append("")

        # Existing sections with enhancements
        plan.extend(self._add_resources_section(synthesized_response))
        plan.extend(self._add_summary_section(synthesized_response))
        plan.extend(self._add_metrics_section(synthesized_response))
        plan.extend(self._add_actions_section(synthesized_response))
        plan.extend(self._add_recommendations_section(synthesized_response))
        
        # Enhanced orchestration insights
        plan.extend(self._add_orchestration_insights_section(synthesized_response))

        return "\n".join(plan) if plan else "K8s 쿼리 처리가 완료되었습니다."

    def _add_orchestration_insights_section(self, response: Dict[str, Any]) -> List[str]:
        """Add orchestration insights section."""
        section = []
        orchestration = response.get("orchestration_details", {})
        
        if orchestration:
            section.append("## 🔍 Orchestration Insights")
            
            execution_time = orchestration.get("execution_time_ms", 0)
            if execution_time > 0:
                section.append(f"- **Execution Time**: {execution_time:.0f}ms")
            
            avg_quality = orchestration.get("average_quality_score")
            if avg_quality is not None:
                section.append(f"- **Average Quality Score**: {avg_quality:.2f}")
            
            if orchestration.get("winner"):
                section.append(f"- **Best Performing Agent**: {orchestration['winner']}")
                section.append(f"- **Winning Score**: {orchestration.get('winning_score', 0):.2f}")
                
        return section

    def _create_enhanced_error_response(self, query: str, error: str, task_id: str) -> Dict[str, Any]:
        """Create enhanced error response."""
        return {
            "status": "error",
            "task_id": task_id,
            "query": query,
            "error": error,
            "recovery_suggestions": [
                "Check agent availability and health status",
                "Verify cluster connectivity", 
                "Review query syntax and context",
                "Try with simplified query or single domain focus"
            ],
            "timestamp": datetime.now().isoformat(),
        }

    # Enhanced statistics and monitoring
    def get_enhanced_k8s_orchestrator_stats(self) -> Dict[str, Any]:
        """Get enhanced K8s orchestrator statistics."""
        base_stats = self.get_orchestrator_stats()
        
        # Calculate advanced metrics
        mixed_query_rate = (
            self.mixed_queries_count / max(self.k8s_queries_processed, 1) * 100
        )
        complex_query_rate = (
            self.complex_queries_count / max(self.k8s_queries_processed, 1) * 100
        )
        
        # Agent performance analysis
        agent_health_scores = {}
        for agent_name, stats in self.agent_performance_stats.items():
            health = (
                stats.get("success_rate", 1.0) * 0.5 +
                min(1.0, 5.0 / max(stats.get("avg_response_time", 1.0), 0.1)) * 0.3 +
                stats.get("quality_score", 1.0) * 0.2
            )
            agent_health_scores[agent_name] = health

        enhanced_stats = {
            "k8s_queries_processed": self.k8s_queries_processed,
            "mixed_queries_count": self.mixed_queries_count,
            "complex_queries_count": self.complex_queries_count,
            "mixed_query_rate": mixed_query_rate,
            "complex_query_rate": complex_query_rate,
            "average_response_time": self.average_response_time,
            "registered_k8s_agents": len(self.k8s_agents),
            "active_tasks_count": len(self.active_tasks),
            "k8s_task_coverage": {
                task_type.value: len(agents)
                for task_type, agents in self.task_routing.items()
            },
            "agent_performance_stats": self.agent_performance_stats,
            "agent_health_scores": agent_health_scores,
            "agent_load_distribution": self.agent_load_tracking,
            "orchestration_patterns_available": list(self.pattern_factory.patterns.keys()),
        }

        return {**base_stats, **enhanced_stats}

    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check for orchestrator."""
        health_status = {
            "orchestrator_status": "healthy",
            "agents_status": {},
            "patterns_status": {},
            "issues": [],
            "recommendations": []
        }
        
        # Check agent health
        for agent_name, agent in self.k8s_agents.items():
            try:
                # Simple health check - check if agent is responsive
                if hasattr(agent, 'health_check'):
                    agent_health = await agent.health_check()
                    health_status["agents_status"][agent_name] = agent_health
                else:
                    health_status["agents_status"][agent_name] = "unknown"
                    
                # Check agent performance
                stats = self.agent_performance_stats.get(agent_name, {})
                success_rate = stats.get("success_rate", 1.0)
                
                if success_rate < 0.8:
                    health_status["issues"].append(f"Agent {agent_name} has low success rate: {success_rate:.2f}")
                    health_status["recommendations"].append(f"Review {agent_name} configuration and dependencies")
                    
            except Exception as e:
                health_status["agents_status"][agent_name] = f"error: {str(e)}"
                health_status["issues"].append(f"Agent {agent_name} health check failed: {str(e)}")
        
        # Check orchestration patterns
        for strategy, pattern in self.pattern_factory.patterns.items():
            try:
                # Simple pattern validation
                health_status["patterns_status"][strategy.value] = "available"
            except Exception as e:
                health_status["patterns_status"][strategy.value] = f"error: {str(e)}"
                health_status["issues"].append(f"Pattern {strategy.value} is not functioning: {str(e)}")
        
        # Overall health assessment
        if health_status["issues"]:
            health_status["orchestrator_status"] = "degraded" if len(health_status["issues"]) < 3 else "unhealthy"
        
        return health_status

    # Utility methods (keeping existing ones and enhancing)
    def _add_resources_section(self, response: Dict[str, Any]) -> List[str]:
        """Add resources section."""
        section = []
        if response.get("resources_affected"):
            section.append("## 📊 영향받는 K8s 리소스")
            for resource in response["resources_affected"][:5]:
                section.append(f"- {resource}")
        return section

    def _add_summary_section(self, response: Dict[str, Any]) -> List[str]:
        """Add summary section."""
        section = []
        if response["summary"]:
            section.append("## 🔍 현재 상태 분석")
            for summary in response["summary"]:
                section.append(f"- {summary}")
        return section

    def _add_metrics_section(self, response: Dict[str, Any]) -> List[str]:
        """Add metrics section."""
        section = []
        if response.get("k8s_metrics"):
            section.append("## 📈 주요 K8s 메트릭")
            for metric in response["k8s_metrics"][:5]:
                if hasattr(metric, "name"):
                    section.append(f"- {metric.name}: {metric.value} {metric.unit}")
        return section

    def _add_actions_section(self, response: Dict[str, Any]) -> List[str]:
        """Add actions section."""
        section = []
        if response["actions"]:
            section.append("## ⚡ 권장 조치 (우선순위순)")
            for i, action in enumerate(response["actions"][:5], 1):
                description = action.get("description", str(action))
                section.append(f"{i}. {description}")
                if action.get("command"):
                    section.append(f"   실행: `{action['command']}`")
        return section

    def _add_recommendations_section(self, response: Dict[str, Any]) -> List[str]:
        """Add recommendations section."""
        section = []
        if response["recommendations"]:
            section.append("## 💡 장기 개선 권장사항")
            for rec in response["recommendations"][:3]:
                section.append(f"- {rec}")
        return section

    def _update_average_response_time(self, processing_time: float) -> None:
        """Update average response time."""
        if self.k8s_queries_processed == 1:
            self.average_response_time = processing_time
        else:
            # Exponential moving average
            alpha = 0.1
            self.average_response_time = (
                alpha * processing_time + (1 - alpha) * self.average_response_time
            )