"""K8s BaseAgent with PEE Cycle Intelligence - Enhanced Critical Path Component.

Advanced K8s agent base class with Plan-Evaluate-Execute cycle capabilities.
Transforms simple routing agents into intelligent, autonomous problem-solving agents.

Phase 1.3: Enhanced with PEE cycle for true agent intelligence.
"""

import logging
from abc import abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Optional

from .cluster_state_models import ClusterState
from .data_models import AgentResponse
from .evaluation_models import K8sPlan, PlanType
from .k8s_models import (
    K8sAgentResponse,
    K8sContext,
    K8sMetric,
    K8sResourceType,
    K8sSeverity,
    K8sTaskType,
    create_k8s_agent_response,
    k8s_task_to_base_task,
)
from .orchestrator import BaseAgent
from .pee_cycle_manager_v2 import PEECycleManagerV2 as PEECycleManager, PEECycleState


class K8sBaseAgent(BaseAgent):
    """K8s BaseAgent with PEE Cycle Intelligence.

    Enhanced base class for all K8s agents (TeamA, TeamB, TeamC) with:
    - Plan-Evaluate-Execute cycle autonomy
    - Real-time cluster state integration
    - Flash LLM intelligent decision making
    - Autonomous retry and learning
    - Comprehensive monitoring and rollback

    This transforms agents from simple routers to intelligent problem solvers.
    """

    def __init__(self, name: str, capabilities: list[K8sTaskType]) -> None:
        """Initialize K8s BaseAgent with PEE cycle capabilities."""
        # BaseAgent 초기화 (K8sTaskType을 TaskType으로 변환)
        base_capabilities = [k8s_task_to_base_task(cap) for cap in capabilities]
        super().__init__(name, base_capabilities)

        # K8s 전용 속성
        self.k8s_capabilities = capabilities
        self.default_namespace = "default"
        self.supported_clusters = ["default"]

        # PEE Cycle Manager - Core intelligence engine
        self.pee_manager = PEECycleManager(agent_name=name)
        # 하위 호환성을 위한 alias (orchestrator_patterns.py 지원)
        self.pee_cycle_manager = self.pee_manager
        self.pee_initialized = False

        # 메트릭 수집 (enhanced)
        self.metrics_collected = 0
        self.resources_analyzed = 0
        self.autonomous_actions_taken = 0
        self.plans_created = 0
        self.plans_approved = 0
        self.plans_executed = 0

        # K8s 전용 로거
        self.k8s_logger = logging.getLogger(f"k8s.agent.{name}")

        # Agent configuration
        self.enable_autonomous_mode = True
        self.enable_emergency_mode = True
        self.max_concurrent_operations = 3

    async def process(
        self, 
        query: str, 
        context: dict[str, Any] | None = None,
        autonomous: bool = True,
        emergency: bool = False
    ) -> AgentResponse:
        """Enhanced K8s query processing with PEE cycle intelligence.

        Args:
            query: 사용자의 자연어 쿼리
            context: K8s 컨텍스트 (namespace, cluster 등)
            autonomous: Enable autonomous PEE cycle execution
            emergency: Emergency mode for critical issues

        Returns:
            AgentResponse: Intelligent response with actual problem resolution
        """
        try:
            # Ensure PEE manager is initialized
            if not self.pee_initialized:
                await self._initialize_pee_manager()

            # Determine if this should use autonomous PEE cycle
            if autonomous and self.enable_autonomous_mode:
                return await self._process_with_pee_cycle(query, context, emergency)
            else:
                # Fallback to legacy processing for non-autonomous mode
                return await self._process_legacy(query, context)

        except Exception as e:
            self.k8s_logger.error(f"Error processing query: {str(e)}")
            return create_k8s_agent_response(
                agent_name=self.name,
                status="error",
                task_type=K8sTaskType.OPERATIONS,
                summary=f"Processing failed: {str(e)}",
                data={"error": str(e), "query": query}
            )

    async def _process_with_pee_cycle(
        self, 
        query: str, 
        context: dict[str, Any] | None,
        emergency: bool
    ) -> AgentResponse:
        """Process query using PEE cycle for intelligent autonomous operation."""
        self.k8s_logger.info(f"Starting PEE cycle processing for: {query[:100]}...")

        try:
            # Determine plan type based on query and agent capabilities
            plan_type = self._classify_plan_type(query)

            # Execute PEE cycle
            cycle_state = await self.pee_manager.execute_pee_cycle(
                query=query,
                context=context,
                emergency=emergency,
                plan_type=plan_type
            )

            # Update metrics
            self._update_pee_metrics(cycle_state)

            # Convert PEE cycle result to K8s agent response
            return self._create_response_from_pee_cycle(cycle_state)

        except Exception as e:
            self.k8s_logger.error(f"PEE cycle processing failed: {str(e)}")
            return create_k8s_agent_response(
                agent_name=self.name,
                status="error",
                task_type=K8sTaskType.OPERATIONS,
                summary=f"PEE cycle failed: {str(e)}",
                data={"error": str(e), "query": query, "pee_cycle": True}
            )

    async def _process_legacy(
        self, 
        query: str, 
        context: dict[str, Any] | None
    ) -> AgentResponse:
        """Legacy processing for non-autonomous mode (to be overridden by subclasses)."""
        return create_k8s_agent_response(
            agent_name=self.name,
            status="success",
            task_type=K8sTaskType.OPERATIONS,
            summary=f"Legacy processing completed for: {query[:50]}...",
            data={"query": query, "mode": "legacy"},
            recommendations=["Enable autonomous mode for intelligent PEE cycle processing"]
        )

    def _classify_plan_type(self, query: str) -> PlanType:
        """Classify query to determine appropriate plan type."""
        query_lower = query.lower()

        # Security-related queries
        if any(term in query_lower for term in ["security", "vulnerability", "scan", "rbac", "policy"]):
            return PlanType.SECURITY_REMEDIATION

        # Deployment-related queries
        if any(term in query_lower for term in ["deploy", "rollback", "release", "rollout"]):
            return PlanType.DEPLOYMENT

        # Performance-related queries
        if any(term in query_lower for term in ["performance", "optimize", "slow", "cpu", "memory"]):
            return PlanType.PERFORMANCE_OPTIMIZATION

        # Cost-related queries
        if any(term in query_lower for term in ["cost", "expense", "bill", "optimize", "waste"]):
            return PlanType.COST_OPTIMIZATION

        # Scaling-related queries
        if any(term in query_lower for term in ["scale", "scaling", "hpa", "replicas"]):
            return PlanType.SCALING

        # Emergency indicators
        if any(term in query_lower for term in ["emergency", "urgent", "critical", "down", "outage"]):
            return PlanType.EMERGENCY_RESPONSE

        # Maintenance queries
        if any(term in query_lower for term in ["fix", "repair", "maintenance", "update"]):
            return PlanType.MAINTENANCE

        return PlanType.GENERAL

    def _create_response_from_pee_cycle(self, cycle_state: PEECycleState) -> AgentResponse:
        """Create K8s agent response from PEE cycle results."""
        if cycle_state.success:
            status = "success"
            summary = f"Successfully completed PEE cycle: {cycle_state.query[:100]}..."
            
            # Extract key results
            data = {
                "cycle_id": cycle_state.cycle_id,
                "query": cycle_state.query,
                "total_duration_ms": cycle_state.total_duration_ms,
                "phases_completed": cycle_state.current_phase.value,
                "plan_created": cycle_state.plan is not None,
                "plan_approved": cycle_state.evaluation is not None and cycle_state.evaluation.is_approved(),
                "execution_steps": len(cycle_state.execution_results),
                "retry_count": cycle_state.retry_count
            }

            # Add plan details if available
            if cycle_state.plan:
                data["plan_details"] = {
                    "plan_id": cycle_state.plan.plan_id,
                    "title": cycle_state.plan.title,
                    "type": cycle_state.plan.plan_type.value,
                    "steps_count": len(cycle_state.plan.steps),
                    "target_resources": cycle_state.plan.target_resources,
                    "estimated_time": cycle_state.plan.estimated_execution_time
                }

            # Add evaluation details if available
            if cycle_state.evaluation:
                data["evaluation_details"] = {
                    "overall_score": cycle_state.evaluation.overall_score,
                    "risk_level": cycle_state.evaluation.risk_level.value,
                    "confidence": cycle_state.evaluation.confidence_level,
                    "conditions": cycle_state.evaluation.conditions,
                    "monitoring_requirements": cycle_state.evaluation.monitoring_requirements
                }

            recommendations = []
            if cycle_state.evaluation:
                recommendations.extend(cycle_state.evaluation.improvements)

        else:
            status = "error"
            summary = f"PEE cycle failed: {cycle_state.error_message}"
            data = {
                "cycle_id": cycle_state.cycle_id,
                "query": cycle_state.query,
                "error": cycle_state.error_message,
                "phase_failed": cycle_state.current_phase.value,
                "retry_count": cycle_state.retry_count,
                "warnings": cycle_state.warnings
            }
            recommendations = ["Review logs for detailed error information", "Consider manual intervention"]

        return create_k8s_agent_response(
            agent_name=self.name,
            status=status,
            task_type=K8sTaskType.OPERATIONS,
            summary=summary,
            data=data,
            recommendations=recommendations
        )

    def _update_pee_metrics(self, cycle_state: PEECycleState) -> None:
        """Update agent metrics based on PEE cycle results."""
        if cycle_state.plan:
            self.plans_created += 1

        if cycle_state.evaluation and cycle_state.evaluation.is_approved():
            self.plans_approved += 1

        if cycle_state.execution_results:
            self.plans_executed += 1

        if cycle_state.success:
            self.autonomous_actions_taken += 1

    async def _initialize_pee_manager(self) -> None:
        """Initialize PEE cycle manager."""
        if not self.pee_initialized:
            success = await self.pee_manager.initialize()
            if success:
                self.pee_initialized = True
                self.k8s_logger.info(f"PEE cycle manager initialized for {self.name}")
            else:
                self.k8s_logger.error(f"Failed to initialize PEE cycle manager for {self.name}")

    # Abstract methods for subclasses to implement PEE cycle components

    @abstractmethod
    async def create_plan(
        self,
        query: str,
        cluster_state: ClusterState,
        context: Optional[Dict[str, Any]] = None,
        plan_type: Optional[PlanType] = None
    ) -> K8sPlan:
        """Create execution plan based on query and cluster state.
        
        This method must be implemented by each specific agent to provide
        domain-specific planning logic (operations, security, deployment).
        
        Args:
            query: User query or problem description
            cluster_state: Current cluster state from MCP collectors
            context: Additional context for planning  
            plan_type: Suggested plan type
            
        Returns:
            Detailed execution plan for the PEE cycle
        """
        pass

    @abstractmethod
    async def execute_plan_step(
        self,
        step: Dict[str, Any],
        plan: K8sPlan,
        cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """Execute a single plan step.
        
        Args:
            step: Individual step from the plan
            plan: Complete plan context
            cluster_state: Current cluster state
            
        Returns:
            Step execution result
        """
        pass

    async def verify_plan_success(
        self,
        plan: K8sPlan,
        execution_results: List[Dict[str, Any]],
        updated_cluster_state: ClusterState
    ) -> Dict[str, Any]:
        """Verify plan execution was successful.
        
        Default implementation - can be overridden by subclasses.
        
        Args:
            plan: Executed plan
            execution_results: Results from plan execution
            updated_cluster_state: Cluster state after execution
            
        Returns:
            Verification result
        """
        # Basic verification - check for failed steps
        failed_steps = [r for r in execution_results if r.get("status") != "success"]
        
        if failed_steps:
            return {
                "success": False,
                "reason": f"{len(failed_steps)} steps failed",
                "failed_steps": failed_steps
            }
        
        return {
            "success": True,
            "reason": "All steps completed successfully",
            "steps_completed": len(execution_results)
        }

    # Enhanced utility methods

    async def health_check(self) -> K8sAgentResponse:
        """Enhanced K8s agent health check with PEE cycle status.

        Returns:
            K8sAgentResponse: Comprehensive agent status including PEE cycle health
        """
        try:
            # Basic health data
            health_data = {
                "agent_name": self.name,
                "capabilities": [cap.value for cap in self.k8s_capabilities],
                "status": "healthy",
                "uptime": self._get_uptime(),
                "last_check": datetime.now().isoformat(),
                
                # Enhanced metrics with PEE cycle
                "metrics_collected": self.metrics_collected,
                "resources_analyzed": self.resources_analyzed,
                "autonomous_actions_taken": self.autonomous_actions_taken,
                "plans_created": self.plans_created,
                "plans_approved": self.plans_approved,
                "plans_executed": self.plans_executed,
                
                # PEE cycle configuration
                "pee_cycle_enabled": self.enable_autonomous_mode,
                "pee_cycle_initialized": self.pee_initialized,
                "emergency_mode_enabled": self.enable_emergency_mode,
                "max_concurrent_operations": self.max_concurrent_operations
            }

            # PEE cycle health check
            if self.pee_initialized:
                pee_health = await self.pee_manager.health_check()
                health_data["pee_cycle_health"] = pee_health
                health_data["pee_cycle_stats"] = self.pee_manager.get_cycle_stats()
            else:
                health_data["pee_cycle_health"] = {"status": "not_initialized"}

            # Additional health checks from subclasses
            additional_checks = await self._perform_additional_health_checks()
            health_data.update(additional_checks)

            # Determine overall health status
            overall_healthy = health_data["status"] == "healthy"
            if self.pee_initialized:
                pee_healthy = health_data["pee_cycle_health"].get("status") == "healthy"
                overall_healthy = overall_healthy and pee_healthy

            status = "success" if overall_healthy else "warning"
            summary = f"{self.name} agent is {'healthy' if overall_healthy else 'degraded'}"

            return create_k8s_agent_response(
                agent_name=self.name,
                status=status,
                task_type=K8sTaskType.OPERATIONS,
                summary=summary,
                data=health_data,
            )

        except Exception as e:
            self.k8s_logger.error(f"Health check failed: {str(e)}")
            return create_k8s_agent_response(
                agent_name=self.name,
                status="error",
                task_type=K8sTaskType.OPERATIONS,
                summary=f"{self.name} agent health check failed",
                data={"error": str(e)},
            )

    async def _perform_additional_health_checks(self) -> dict[str, Any]:
        """Additional health checks (override in subclasses)."""
        return {}

    def _get_uptime(self) -> float:
        """Calculate agent uptime."""
        # Basic implementation - would track actual start time in production
        return 0.0

    def get_pee_cycle_stats(self) -> Dict[str, Any]:
        """Get PEE cycle performance statistics."""
        if self.pee_initialized:
            return self.pee_manager.get_cycle_stats()
        else:
            return {"status": "not_initialized"}

    def get_recent_cycles(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Get recent PEE cycle summaries."""
        if self.pee_initialized:
            return self.pee_manager.get_recent_cycles(limit)
        else:
            return []

    async def emergency_mode(self, query: str, context: Optional[Dict[str, Any]] = None) -> AgentResponse:
        """Process query in emergency mode with relaxed safety thresholds."""
        if not self.enable_emergency_mode:
            return create_k8s_agent_response(
                agent_name=self.name,
                status="error",
                task_type=K8sTaskType.OPERATIONS,
                summary="Emergency mode is disabled",
                data={"emergency_mode_enabled": False}
            )

        self.k8s_logger.warning(f"EMERGENCY MODE activated for query: {query[:100]}...")
        return await self.process(query, context, autonomous=True, emergency=True)

    def enable_autonomous_operations(self, enable: bool = True) -> None:
        """Enable or disable autonomous PEE cycle operations."""
        self.enable_autonomous_mode = enable
        self.k8s_logger.info(f"Autonomous mode {'enabled' if enable else 'disabled'} for {self.name}")

    def configure_pee_cycle(
        self,
        max_concurrent: Optional[int] = None,
        enable_retry: Optional[bool] = None,
        timeout_minutes: Optional[int] = None
    ) -> None:
        """Configure PEE cycle parameters."""
        if max_concurrent is not None:
            self.max_concurrent_operations = max_concurrent

        if self.pee_initialized:
            if enable_retry is not None:
                self.pee_manager.enable_automatic_retry = enable_retry
            if timeout_minutes is not None:
                self.pee_manager.cycle_timeout_minutes = timeout_minutes

        self.k8s_logger.info(f"PEE cycle configuration updated for {self.name}")

    # Backward compatibility methods (preserved from original)

    def can_handle_k8s_task(self, task_type: K8sTaskType) -> bool:
        """K8s 작업 처리 가능 여부 확인."""
        return task_type in self.k8s_capabilities

    def extract_k8s_context(
        self, query: str, context: dict[str, Any] | None = None
    ) -> K8sContext:
        """쿼리에서 K8s 컨텍스트 추출."""
        k8s_context = K8sContext()

        if context:
            k8s_context.namespace = context.get("namespace", self.default_namespace)
            k8s_context.cluster = context.get("cluster", "default")
            k8s_context.time_range = context.get("time_range")
            k8s_context.labels = context.get("labels", {})

        # 쿼리에서 네임스페이스 추출
        if "namespace" in query.lower():
            words = query.split()
            for i, word in enumerate(words):
                if word.lower() in ["namespace", "ns"] and i + 1 < len(words):
                    k8s_context.namespace = words[i + 1]
                    break

        if not k8s_context.namespace:
            k8s_context.namespace = self.default_namespace

        return k8s_context

    def create_k8s_metric(
        self,
        name: str,
        value: float,
        unit: str,
        resource_name: str,
        namespace: str | None = None,
    ) -> K8sMetric:
        """K8s 메트릭 생성 유틸리티."""
        return K8sMetric(
            name=name,
            value=value,
            unit=unit,
            resource_type=getattr(self, "default_resource_type", K8sResourceType.POD),
            resource_name=resource_name,
            namespace=namespace or self.default_namespace,
            timestamp=datetime.now(),
        )

    def validate_k8s_response(self, response: K8sAgentResponse) -> bool:
        """K8s 응답 형식 검증."""
        try:
            if not response.agent_name:
                return False
            if not response.status:
                return False
            if not isinstance(response.task_type, K8sTaskType):
                return False

            if response.metrics:
                for metric in response.metrics:
                    if not isinstance(metric, K8sMetric):
                        return False

            return True

        except Exception as e:
            self.k8s_logger.error(f"Response validation failed: {str(e)}")
            return False

    def log_k8s_operation(
        self,
        operation: str,
        resource: str | None = None,
        namespace: str | None = None,
        status: str = "started",
        **kwargs: Any,
    ) -> None:
        """K8s 작업 로깅."""
        log_data = {
            "agent": self.name,
            "operation": operation,
            "resource": resource,
            "namespace": namespace or self.default_namespace,
            "status": status,
            "timestamp": datetime.now().isoformat(),
            "pee_cycle_enabled": self.enable_autonomous_mode,
            **kwargs,
        }

        self.k8s_logger.info(f"K8s operation: {operation}", extra=log_data)

    async def handle_k8s_error(
        self,
        error: Exception,
        operation: str = "unknown",
        context: K8sContext | None = None,
    ) -> K8sAgentResponse:
        """Enhanced K8s error handling with PEE cycle context."""
        error_message = str(error)

        # Common K8s error pattern handling
        if "not found" in error_message.lower():
            severity = K8sSeverity.MEDIUM
            recommendation = "리소스가 존재하는지 확인하세요"
        elif "permission denied" in error_message.lower():
            severity = K8sSeverity.HIGH
            recommendation = "RBAC 권한을 확인하세요"
        elif "timeout" in error_message.lower():
            severity = K8sSeverity.HIGH
            recommendation = "클러스터 연결 상태를 확인하세요"
        else:
            severity = K8sSeverity.MEDIUM
            recommendation = "로그를 확인하여 자세한 정보를 파악하세요"

        # Enhanced error logging with PEE context
        self.log_k8s_operation(
            operation=operation,
            status="failed",
            error=error_message,
            severity=severity.value,
            pee_cycle_active=len(self.pee_manager.active_cycles) if self.pee_initialized else 0,
        )

        return create_k8s_agent_response(
            agent_name=self.name,
            status="error",
            task_type=K8sTaskType.OPERATIONS,
            summary=f"K8s operation '{operation}' failed: {error_message}",
            data={
                "operation": operation,
                "error": error_message,
                "severity": severity.value,
                "context": context.__dict__ if context else None,
                "pee_cycle_enabled": self.enable_autonomous_mode,
            },
            recommendations=[recommendation, "Consider using emergency mode for critical issues"],
        )

    def get_k8s_stats(self) -> dict[str, Any]:
        """Enhanced K8s agent statistics with PEE cycle metrics."""
        base_stats = self.get_stats()
        k8s_stats = {
            "k8s_capabilities": [cap.value for cap in self.k8s_capabilities],
            "metrics_collected": self.metrics_collected,
            "resources_analyzed": self.resources_analyzed,
            "default_namespace": self.default_namespace,
            "supported_clusters": self.supported_clusters,
            
            # PEE cycle enhanced metrics
            "autonomous_actions_taken": self.autonomous_actions_taken,
            "plans_created": self.plans_created,
            "plans_approved": self.plans_approved,
            "plans_executed": self.plans_executed,
            "pee_cycle_enabled": self.enable_autonomous_mode,
            "pee_cycle_initialized": self.pee_initialized,
            "emergency_mode_enabled": self.enable_emergency_mode,
        }

        # Add PEE cycle stats if available
        if self.pee_initialized:
            k8s_stats["pee_cycle_stats"] = self.pee_manager.get_cycle_stats()

        return {**base_stats, **k8s_stats}

    def extract_k8s_context(
        self, query: str, context: dict[str, Any] | None = None
    ) -> K8sContext:
        """쿼리에서 K8s 컨텍스트 추출.

        Args:
            query: 사용자 쿼리
            context: 추가 컨텍스트

        Returns:
            K8sContext: 추출된 K8s 컨텍스트

        """
        k8s_context = K8sContext()

        # 컨텍스트에서 정보 추출
        if context:
            k8s_context.namespace = context.get("namespace", self.default_namespace)
            k8s_context.cluster = context.get("cluster", "default")
            k8s_context.time_range = context.get("time_range")
            k8s_context.labels = context.get("labels", {})

        # 쿼리에서 네임스페이스 추출
        if "namespace" in query.lower():
            # 간단한 패턴 매칭 - 실제로는 더 정교한 NLP 필요
            words = query.split()
            for i, word in enumerate(words):
                if word.lower() in ["namespace", "ns"] and i + 1 < len(words):
                    k8s_context.namespace = words[i + 1]
                    break

        # 기본값 설정
        if not k8s_context.namespace:
            k8s_context.namespace = self.default_namespace

        return k8s_context

    def create_k8s_metric(
        self,
        name: str,
        value: float,
        unit: str,
        resource_name: str,
        namespace: str | None = None,
    ) -> K8sMetric:
        """K8s 메트릭 생성 유틸리티."""
        return K8sMetric(
            name=name,
            value=value,
            unit=unit,
            resource_type=getattr(self, "default_resource_type", K8sResourceType.POD),
            resource_name=resource_name,
            namespace=namespace or self.default_namespace,
            timestamp=datetime.now(),
        )

    def validate_k8s_response(self, response: K8sAgentResponse) -> bool:
        """K8s 응답 형식 검증."""
        try:
            # 필수 필드 확인
            if not response.agent_name:
                return False
            if not response.status:
                return False
            if not isinstance(response.task_type, K8sTaskType):
                return False

            # 메트릭 형식 검증
            if response.metrics:
                for metric in response.metrics:
                    if not isinstance(metric, K8sMetric):
                        return False

            return True

        except Exception as e:
            self.k8s_logger.error(f"Response validation failed: {str(e)}")
            return False

    def log_k8s_operation(
        self,
        operation: str,
        resource: str | None = None,
        namespace: str | None = None,
        status: str = "started",
        **kwargs: Any,
    ) -> None:
        """K8s 작업 로깅."""
        log_data = {
            "agent": self.name,
            "operation": operation,
            "resource": resource,
            "namespace": namespace or self.default_namespace,
            "status": status,
            "timestamp": datetime.now().isoformat(),
            **kwargs,
        }

        self.k8s_logger.info(f"K8s operation: {operation}", extra=log_data)

    async def handle_k8s_error(
        self,
        error: Exception,
        operation: str = "unknown",
        context: K8sContext | None = None,
    ) -> K8sAgentResponse:
        """K8s 에러 처리."""
        error_message = str(error)

        # 공통 K8s 에러 패턴 처리
        if "not found" in error_message.lower():
            severity = K8sSeverity.MEDIUM
            recommendation = "리소스가 존재하는지 확인하세요"
        elif "permission denied" in error_message.lower():
            severity = K8sSeverity.HIGH
            recommendation = "RBAC 권한을 확인하세요"
        elif "timeout" in error_message.lower():
            severity = K8sSeverity.HIGH
            recommendation = "클러스터 연결 상태를 확인하세요"
        else:
            severity = K8sSeverity.MEDIUM
            recommendation = "로그를 확인하여 자세한 정보를 파악하세요"

        # 에러 로깅
        self.log_k8s_operation(
            operation=operation,
            status="failed",
            error=error_message,
            severity=severity.value,
        )

        return create_k8s_agent_response(
            agent_name=self.name,
            status="error",
            task_type=K8sTaskType.OPERATIONS,
            summary=f"K8s operation '{operation}' failed: {error_message}",
            data={
                "operation": operation,
                "error": error_message,
                "severity": severity.value,
                "context": context.__dict__ if context else None,
            },
            recommendations=[recommendation],
        )

    def get_k8s_stats(self) -> dict[str, Any]:
        """K8s 에이전트 통계."""
        base_stats = self.get_stats()
        k8s_stats = {
            "k8s_capabilities": [cap.value for cap in self.k8s_capabilities],
            "metrics_collected": self.metrics_collected,
            "resources_analyzed": self.resources_analyzed,
            "default_namespace": self.default_namespace,
            "supported_clusters": self.supported_clusters,
        }

        return {**base_stats, **k8s_stats}
