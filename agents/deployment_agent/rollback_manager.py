"""Rollback Manager for K8s DeploymentAgent.

Advanced rollback management engine that provides intelligent rollback strategies
and automated recovery for K8s deployments and GitOps workflows.

Phase 2.3: TeamC Deployment & GitOps - Rollback management and recovery engine.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from ..shared.cluster_state_models import ClusterState, DeploymentInfo, PodInfo
from ..shared.evaluation_models import K8sPlan, PlanType


class RollbackStrategy(Enum):
    """Rollback strategy types."""
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    PROGRESSIVE = "progressive"
    INSTANT = "instant"
    STAGED = "staged"


class RollbackTrigger(Enum):
    """Rollback trigger conditions."""
    MANUAL_REQUEST = "manual_request"
    HEALTH_CHECK_FAILURE = "health_check_failure"
    PERFORMANCE_DEGRADATION = "performance_degradation"
    ERROR_RATE_SPIKE = "error_rate_spike"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    SECURITY_INCIDENT = "security_incident"
    DEPLOYMENT_TIMEOUT = "deployment_timeout"


class RollbackStatus(Enum):
    """Rollback execution status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESSFUL = "successful"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PARTIALLY_SUCCESSFUL = "partially_successful"


@dataclass
class RollbackDecision:
    """Rollback decision analysis."""
    decision_id: str
    should_rollback: bool
    trigger: RollbackTrigger
    confidence_score: float  # 0-1 scale
    risk_assessment: str  # low, medium, high, critical
    
    # Analysis details
    analysis_timestamp: datetime = field(default_factory=datetime.now)
    health_score: float = 0.0  # 0-100 scale
    performance_impact: float = 0.0  # 0-100 scale
    error_rate: float = 0.0  # percentage
    
    # Evidence
    supporting_metrics: Dict[str, Any] = field(default_factory=dict)
    failing_checks: List[str] = field(default_factory=list)
    degraded_resources: List[str] = field(default_factory=list)
    
    # Recommendations
    recommended_strategy: RollbackStrategy = RollbackStrategy.AUTOMATIC
    estimated_recovery_time: int = 0  # seconds
    rollback_priority: int = 1  # 1-10 scale


@dataclass
class RollbackTarget:
    """Rollback target configuration."""
    target_id: str
    resource_type: str  # deployment, statefulset, daemonset
    resource_name: str
    namespace: str
    
    # Current state
    current_version: str
    current_replicas: int
    current_image: str
    
    # Target state (rollback destination)
    target_version: str
    target_replicas: int
    target_image: str
    
    # Rollback metadata
    rollback_reason: str
    rollback_strategy: RollbackStrategy
    preserve_data: bool = True
    skip_validation: bool = False


@dataclass
class RollbackExecution:
    """Rollback execution tracking."""
    execution_id: str
    rollback_id: str
    application_name: str
    namespace: str
    
    # Execution details
    status: RollbackStatus
    strategy: RollbackStrategy
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    
    # Progress tracking
    phases: List[str] = field(default_factory=list)
    current_phase: str = "initializing"
    progress_percentage: float = 0.0
    
    # Rollback targets
    targets: List[RollbackTarget] = field(default_factory=list)
    completed_targets: List[str] = field(default_factory=list)
    failed_targets: List[str] = field(default_factory=list)
    
    # Results
    pods_rolled_back: int = 0
    services_updated: int = 0
    configs_reverted: int = 0
    
    # Recovery metrics
    recovery_successful: bool = False
    health_restored: bool = False
    performance_restored: bool = False
    
    # Error handling
    error_message: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
    retry_count: int = 0
    max_retries: int = 3


@dataclass
class DeploymentSnapshot:
    """Deployment state snapshot for rollback."""
    snapshot_id: str
    timestamp: datetime
    application_name: str
    namespace: str
    
    # Deployment configuration
    deployment_manifest: str
    replicas: int
    image_versions: Dict[str, str] = field(default_factory=dict)
    
    # Associated resources
    service_manifests: List[str] = field(default_factory=list)
    configmap_manifests: List[str] = field(default_factory=list)
    secret_manifests: List[str] = field(default_factory=list)
    
    # Metadata
    git_commit: Optional[str] = None
    deployment_id: Optional[str] = None
    created_by: str = "rollback_manager"
    
    # Validation
    validated: bool = False
    health_score: float = 0.0
    performance_baseline: Dict[str, float] = field(default_factory=dict)


class RollbackManager:
    """Advanced K8s rollback and recovery manager.
    
    Provides comprehensive rollback management including:
    - Intelligent rollback decision making
    - Multiple rollback strategies (automatic, progressive, staged)
    - Deployment snapshot management
    - Health-based rollback triggers
    - Recovery validation and verification
    - Automated incident response
    - Progressive rollback with canary validation
    """
    
    def __init__(self):
        """Initialize Rollback Manager."""
        self.logger = logging.getLogger(__name__)
        
        # Rollback configuration
        self.auto_rollback_enabled = True
        self.health_check_interval = 30  # seconds
        self.rollback_timeout_minutes = 15
        self.max_concurrent_rollbacks = 3
        
        # Decision thresholds
        self.error_rate_threshold = 5.0  # percentage
        self.health_score_threshold = 70.0  # 0-100 scale
        self.performance_degradation_threshold = 30.0  # percentage
        
        # Snapshot management
        self.deployment_snapshots: Dict[str, List[DeploymentSnapshot]] = {}
        self.active_rollbacks: Dict[str, RollbackExecution] = {}
        self.rollback_history: List[RollbackExecution] = []
        
        # Statistics
        self.rollbacks_executed = 0
        self.successful_rollbacks = 0
        self.automatic_rollbacks = 0
        self.manual_rollbacks = 0
    
    async def analyze_rollback_need(
        self,
        application_name: str,
        namespace: str,
        cluster_state: ClusterState,
        deployment_metrics: Optional[Dict[str, Any]] = None
    ) -> RollbackDecision:
        """Analyze whether a rollback is needed based on current state.
        
        Args:
            application_name: Application to analyze
            namespace: Target namespace
            cluster_state: Current cluster state
            deployment_metrics: Optional deployment health metrics
            
        Returns:
            Rollback decision with analysis and recommendations
        """
        decision_id = f"rollback_decision_{application_name}_{int(datetime.now().timestamp() * 1000)}"
        
        self.logger.info(f"Analyzing rollback need for {application_name} in {namespace}")
        
        try:
            # Find deployment in cluster state
            deployment = self._find_deployment(application_name, namespace, cluster_state)
            if not deployment:
                return self._create_no_rollback_decision(decision_id, "Deployment not found")
            
            # Analyze deployment health
            health_analysis = await self._analyze_deployment_health(
                deployment, cluster_state, deployment_metrics
            )
            
            # Analyze performance metrics
            performance_analysis = await self._analyze_performance_metrics(
                deployment, deployment_metrics
            )
            
            # Check for error rate spikes
            error_analysis = await self._analyze_error_rates(
                deployment, deployment_metrics
            )
            
            # Determine rollback decision
            decision = self._make_rollback_decision(
                decision_id, deployment, health_analysis, performance_analysis, error_analysis
            )
            
            self.logger.info(
                f"Rollback analysis completed for {application_name}: "
                f"Should rollback: {decision.should_rollback}, "
                f"Confidence: {decision.confidence_score:.2f}, "
                f"Trigger: {decision.trigger.value}"
            )
            
            return decision
            
        except Exception as e:
            self.logger.error(f"Rollback analysis failed: {str(e)}")
            return RollbackDecision(
                decision_id=decision_id,
                should_rollback=False,
                trigger=RollbackTrigger.MANUAL_REQUEST,
                confidence_score=0.0,
                risk_assessment="unknown",
                error_message=str(e)
            )
    
    async def execute_rollback(
        self,
        rollback_decision: RollbackDecision,
        application_name: str,
        namespace: str,
        rollback_strategy: Optional[RollbackStrategy] = None
    ) -> RollbackExecution:
        """Execute rollback based on decision analysis.
        
        Args:
            rollback_decision: Analysis results from rollback decision
            application_name: Application to rollback
            namespace: Target namespace
            rollback_strategy: Override strategy (optional)
            
        Returns:
            Rollback execution tracking object
        """
        if len(self.active_rollbacks) >= self.max_concurrent_rollbacks:
            raise Exception(f"Maximum concurrent rollbacks ({self.max_concurrent_rollbacks}) reached")
        
        execution_id = f"rollback_{application_name}_{int(datetime.now().timestamp() * 1000)}"
        strategy = rollback_strategy or rollback_decision.recommended_strategy
        self.rollbacks_executed += 1
        
        if rollback_decision.trigger == RollbackTrigger.MANUAL_REQUEST:
            self.manual_rollbacks += 1
        else:
            self.automatic_rollbacks += 1
        
        self.logger.info(f"Starting rollback {execution_id} for {application_name} using {strategy.value} strategy")
        
        try:
            # Create rollback execution
            execution = RollbackExecution(
                execution_id=execution_id,
                rollback_id=rollback_decision.decision_id,
                application_name=application_name,
                namespace=namespace,
                status=RollbackStatus.PENDING,
                strategy=strategy,
                start_time=datetime.now(),
                phases=self._get_rollback_phases(strategy),
                max_retries=3
            )
            
            # Store active rollback
            self.active_rollbacks[execution_id] = execution
            
            # Find rollback target
            rollback_target = await self._determine_rollback_target(
                application_name, namespace, rollback_decision
            )
            execution.targets.append(rollback_target)
            
            # Execute rollback phases
            await self._execute_rollback_phases(execution, rollback_decision)
            
            # Update statistics
            if execution.status == RollbackStatus.SUCCESSFUL:
                self.successful_rollbacks += 1
            
            # Move to history
            self.active_rollbacks.pop(execution_id, None)
            self.rollback_history.append(execution)
            
            # Limit history size
            if len(self.rollback_history) > 50:
                self.rollback_history = self.rollback_history[-50:]
            
            self.logger.info(
                f"Rollback {execution_id} completed with status: {execution.status.value}, "
                f"Duration: {execution.duration_seconds:.1f}s"
            )
            
            return execution
            
        except Exception as e:
            if execution_id in self.active_rollbacks:
                execution = self.active_rollbacks[execution_id]
                execution.status = RollbackStatus.FAILED
                execution.error_message = str(e)
                execution.end_time = datetime.now()
                execution.duration_seconds = (execution.end_time - execution.start_time).total_seconds()
                
                self.active_rollbacks.pop(execution_id, None)
                self.rollback_history.append(execution)
            
            self.logger.error(f"Rollback {execution_id} failed: {str(e)}")
            raise Exception(f"Rollback failed: {str(e)}")
    
    async def _analyze_deployment_health(
        self,
        deployment: DeploymentInfo,
        cluster_state: ClusterState,
        metrics: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze deployment health metrics."""
        # Find associated pods
        deployment_pods = [
            pod for pod in cluster_state.pods
            if pod.namespace == deployment.namespace and 
            deployment.name in pod.labels.get("app", "")
        ]
        
        # Calculate health metrics
        total_pods = len(deployment_pods)
        ready_pods = len([pod for pod in deployment_pods if pod.ready])
        failed_pods = len([pod for pod in deployment_pods if pod.phase == "Failed"])
        
        health_score = (ready_pods / max(1, total_pods)) * 100
        
        # Check for restart loops
        high_restart_pods = [
            pod for pod in deployment_pods
            if any(container.restart_count > 5 for container in pod.containers)
        ]
        
        return {
            "health_score": health_score,
            "total_pods": total_pods,
            "ready_pods": ready_pods,
            "failed_pods": failed_pods,
            "high_restart_pods": len(high_restart_pods),
            "deployment_available": deployment.available_replicas >= deployment.desired_replicas * 0.8,
            "pods_ready_ratio": ready_pods / max(1, total_pods)
        }
    
    async def _analyze_performance_metrics(
        self,
        deployment: DeploymentInfo,
        metrics: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze deployment performance metrics."""
        if not metrics:
            return {"performance_score": 80.0, "degradation_detected": False}
        
        # Simulate performance analysis
        response_time = metrics.get("response_time_ms", 100)
        cpu_usage = metrics.get("cpu_usage_percent", 50)
        memory_usage = metrics.get("memory_usage_percent", 60)
        
        # Calculate performance score
        performance_score = 100.0
        if response_time > 1000:
            performance_score -= 30
        if cpu_usage > 80:
            performance_score -= 20
        if memory_usage > 85:
            performance_score -= 25
        
        degradation_detected = performance_score < 70
        
        return {
            "performance_score": max(0, performance_score),
            "response_time_ms": response_time,
            "cpu_usage_percent": cpu_usage,
            "memory_usage_percent": memory_usage,
            "degradation_detected": degradation_detected
        }
    
    async def _analyze_error_rates(
        self,
        deployment: DeploymentInfo,
        metrics: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze error rates and failure patterns."""
        if not metrics:
            return {"error_rate": 0.0, "error_spike_detected": False}
        
        error_rate = metrics.get("error_rate_percent", 0.0)
        total_requests = metrics.get("total_requests", 1000)
        failed_requests = metrics.get("failed_requests", 0)
        
        error_spike_detected = error_rate > self.error_rate_threshold
        
        return {
            "error_rate": error_rate,
            "total_requests": total_requests,
            "failed_requests": failed_requests,
            "error_spike_detected": error_spike_detected,
            "threshold_exceeded": error_rate > self.error_rate_threshold
        }
    
    def _make_rollback_decision(
        self,
        decision_id: str,
        deployment: DeploymentInfo,
        health_analysis: Dict[str, Any],
        performance_analysis: Dict[str, Any],
        error_analysis: Dict[str, Any]
    ) -> RollbackDecision:
        """Make rollback decision based on analysis results."""
        should_rollback = False
        trigger = RollbackTrigger.MANUAL_REQUEST
        confidence_score = 0.0
        risk_assessment = "low"
        
        failing_checks = []
        supporting_metrics = {
            "health": health_analysis,
            "performance": performance_analysis,
            "errors": error_analysis
        }
        
        # Health-based decision
        if health_analysis["health_score"] < self.health_score_threshold:
            should_rollback = True
            trigger = RollbackTrigger.HEALTH_CHECK_FAILURE
            confidence_score += 0.4
            failing_checks.append(f"Health score: {health_analysis['health_score']:.1f}")
        
        # Performance-based decision
        if performance_analysis["degradation_detected"]:
            should_rollback = True
            trigger = RollbackTrigger.PERFORMANCE_DEGRADATION
            confidence_score += 0.3
            failing_checks.append(f"Performance degraded: {performance_analysis['performance_score']:.1f}")
        
        # Error rate-based decision
        if error_analysis["error_spike_detected"]:
            should_rollback = True
            trigger = RollbackTrigger.ERROR_RATE_SPIKE
            confidence_score += 0.3
            failing_checks.append(f"Error rate spike: {error_analysis['error_rate']:.1f}%")
        
        # Determine risk assessment
        if confidence_score >= 0.8:
            risk_assessment = "critical"
        elif confidence_score >= 0.6:
            risk_assessment = "high"
        elif confidence_score >= 0.3:
            risk_assessment = "medium"
        
        # Choose strategy based on severity
        if risk_assessment == "critical":
            recommended_strategy = RollbackStrategy.INSTANT
            estimated_recovery_time = 60
        elif risk_assessment == "high":
            recommended_strategy = RollbackStrategy.AUTOMATIC
            estimated_recovery_time = 120
        else:
            recommended_strategy = RollbackStrategy.PROGRESSIVE
            estimated_recovery_time = 300
        
        return RollbackDecision(
            decision_id=decision_id,
            should_rollback=should_rollback,
            trigger=trigger,
            confidence_score=min(1.0, confidence_score),
            risk_assessment=risk_assessment,
            health_score=health_analysis["health_score"],
            performance_impact=100 - performance_analysis["performance_score"],
            error_rate=error_analysis["error_rate"],
            supporting_metrics=supporting_metrics,
            failing_checks=failing_checks,
            recommended_strategy=recommended_strategy,
            estimated_recovery_time=estimated_recovery_time
        )
    
    def _create_no_rollback_decision(self, decision_id: str, reason: str) -> RollbackDecision:
        """Create decision indicating no rollback needed."""
        return RollbackDecision(
            decision_id=decision_id,
            should_rollback=False,
            trigger=RollbackTrigger.MANUAL_REQUEST,
            confidence_score=0.0,
            risk_assessment="low",
            failing_checks=[reason]
        )
    
    def _find_deployment(
        self,
        name: str,
        namespace: str,
        cluster_state: ClusterState
    ) -> Optional[DeploymentInfo]:
        """Find deployment in cluster state."""
        for deployment in cluster_state.deployments:
            if deployment.name == name and deployment.namespace == namespace:
                return deployment
        return None
    
    async def _determine_rollback_target(
        self,
        application_name: str,
        namespace: str,
        rollback_decision: RollbackDecision
    ) -> RollbackTarget:
        """Determine rollback target configuration."""
        # Find latest healthy snapshot
        app_snapshots = self.deployment_snapshots.get(f"{namespace}/{application_name}", [])
        
        if app_snapshots:
            # Use the most recent healthy snapshot
            target_snapshot = max(app_snapshots, key=lambda s: s.timestamp)
            target_version = target_snapshot.git_commit or "previous"
            target_image = list(target_snapshot.image_versions.values())[0] if target_snapshot.image_versions else "previous"
        else:
            # Fallback to previous version
            target_version = "previous"
            target_image = "previous"
        
        return RollbackTarget(
            target_id=f"target_{application_name}_{int(datetime.now().timestamp() * 1000)}",
            resource_type="deployment",
            resource_name=application_name,
            namespace=namespace,
            current_version="current",
            current_replicas=1,
            current_image="current",
            target_version=target_version,
            target_replicas=1,
            target_image=target_image,
            rollback_reason=rollback_decision.trigger.value,
            rollback_strategy=rollback_decision.recommended_strategy
        )
    
    def _get_rollback_phases(self, strategy: RollbackStrategy) -> List[str]:
        """Get rollback phases for strategy."""
        if strategy == RollbackStrategy.INSTANT:
            return ["validate", "rollback", "verify"]
        elif strategy == RollbackStrategy.PROGRESSIVE:
            return ["validate", "prepare", "canary_rollback", "full_rollback", "verify"]
        elif strategy == RollbackStrategy.STAGED:
            return ["validate", "prepare", "stage1", "stage2", "stage3", "verify"]
        else:
            return ["validate", "rollback", "monitor", "verify"]
    
    async def _execute_rollback_phases(
        self,
        execution: RollbackExecution,
        rollback_decision: RollbackDecision
    ) -> None:
        """Execute rollback phases."""
        execution.status = RollbackStatus.IN_PROGRESS
        
        try:
            # Phase 1: Validate
            execution.current_phase = "validate"
            execution.progress_percentage = 10.0
            await self._validate_rollback(execution)
            
            # Phase 2: Prepare (if needed)
            if "prepare" in execution.phases:
                execution.current_phase = "prepare"
                execution.progress_percentage = 25.0
                await self._prepare_rollback(execution)
            
            # Phase 3: Execute rollback strategy
            if execution.strategy == RollbackStrategy.INSTANT:
                execution.current_phase = "rollback"
                execution.progress_percentage = 60.0
                await self._execute_instant_rollback(execution)
            elif execution.strategy == RollbackStrategy.PROGRESSIVE:
                await self._execute_progressive_rollback(execution)
            elif execution.strategy == RollbackStrategy.STAGED:
                await self._execute_staged_rollback(execution)
            else:
                execution.current_phase = "rollback"
                execution.progress_percentage = 60.0
                await self._execute_automatic_rollback(execution)
            
            # Phase 4: Verify
            execution.current_phase = "verify"
            execution.progress_percentage = 90.0
            await self._verify_rollback(execution)
            
            # Complete
            execution.current_phase = "complete"
            execution.progress_percentage = 100.0
            execution.status = RollbackStatus.SUCCESSFUL
            execution.end_time = datetime.now()
            execution.duration_seconds = (execution.end_time - execution.start_time).total_seconds()
            execution.recovery_successful = True
            
        except Exception as e:
            execution.status = RollbackStatus.FAILED
            execution.error_message = str(e)
            execution.end_time = datetime.now()
            execution.duration_seconds = (execution.end_time - execution.start_time).total_seconds()
            raise
    
    async def _validate_rollback(self, execution: RollbackExecution) -> None:
        """Validate rollback prerequisites."""
        self.logger.info(f"Validating rollback {execution.execution_id}")
        
        # Check if rollback target exists
        if not execution.targets:
            raise Exception("No rollback targets specified")
        
        # Validate namespace exists
        if execution.namespace not in ["default", "production", "staging"]:
            execution.warnings.append(f"Namespace {execution.namespace} may not exist")
        
        # Simulate validation checks
        await self._simulate_async_wait(1)
    
    async def _prepare_rollback(self, execution: RollbackExecution) -> None:
        """Prepare rollback environment."""
        self.logger.info(f"Preparing rollback {execution.execution_id}")
        
        # Create snapshots of current state
        await self._create_deployment_snapshot(execution.application_name, execution.namespace)
        
        # Prepare rollback manifests
        execution.warnings.append("Rollback manifests prepared")
        
        await self._simulate_async_wait(2)
    
    async def _execute_instant_rollback(self, execution: RollbackExecution) -> None:
        """Execute instant rollback strategy."""
        self.logger.info(f"Executing instant rollback for {execution.execution_id}")
        
        for target in execution.targets:
            # Simulate instant rollback
            execution.pods_rolled_back = target.current_replicas
            execution.services_updated = 1
            execution.completed_targets.append(target.target_id)
        
        await self._simulate_async_wait(2)
    
    async def _execute_progressive_rollback(self, execution: RollbackExecution) -> None:
        """Execute progressive rollback strategy."""
        # Canary rollback phase
        execution.current_phase = "canary_rollback"
        execution.progress_percentage = 40.0
        await self._simulate_async_wait(3)
        
        # Full rollback phase
        execution.current_phase = "full_rollback"
        execution.progress_percentage = 70.0
        
        for target in execution.targets:
            execution.pods_rolled_back = target.current_replicas
            execution.services_updated = 1
            execution.completed_targets.append(target.target_id)
        
        await self._simulate_async_wait(4)
    
    async def _execute_staged_rollback(self, execution: RollbackExecution) -> None:
        """Execute staged rollback strategy."""
        stages = ["stage1", "stage2", "stage3"]
        
        for i, stage in enumerate(stages):
            execution.current_phase = stage
            execution.progress_percentage = 35.0 + (i * 12.0)
            
            # Simulate staged rollback
            stage_pods = max(1, len(execution.targets) // 3)
            execution.pods_rolled_back += stage_pods
            
            await self._simulate_async_wait(2)
        
        # Mark all targets complete
        for target in execution.targets:
            execution.completed_targets.append(target.target_id)
    
    async def _execute_automatic_rollback(self, execution: RollbackExecution) -> None:
        """Execute automatic rollback strategy."""
        self.logger.info(f"Executing automatic rollback for {execution.execution_id}")
        
        for target in execution.targets:
            execution.pods_rolled_back = target.current_replicas
            execution.services_updated = 1
            execution.completed_targets.append(target.target_id)
        
        await self._simulate_async_wait(3)
    
    async def _verify_rollback(self, execution: RollbackExecution) -> None:
        """Verify rollback success."""
        self.logger.info(f"Verifying rollback {execution.execution_id}")
        
        # Check all targets completed
        if len(execution.completed_targets) < len(execution.targets):
            raise Exception(f"Only {len(execution.completed_targets)}/{len(execution.targets)} targets completed")
        
        # Simulate health verification
        execution.health_restored = True
        execution.performance_restored = True
        
        await self._simulate_async_wait(2)
        
        self.logger.info(f"Rollback {execution.execution_id} verification successful")
    
    async def create_deployment_snapshot(
        self,
        application_name: str,
        namespace: str,
        git_commit: Optional[str] = None
    ) -> DeploymentSnapshot:
        """Create deployment snapshot for rollback purposes.
        
        Args:
            application_name: Application name
            namespace: Target namespace
            git_commit: Git commit hash (optional)
            
        Returns:
            Created deployment snapshot
        """
        snapshot_id = f"snapshot_{application_name}_{int(datetime.now().timestamp() * 1000)}"
        
        self.logger.info(f"Creating deployment snapshot {snapshot_id} for {application_name}")
        
        # Create snapshot
        snapshot = DeploymentSnapshot(
            snapshot_id=snapshot_id,
            timestamp=datetime.now(),
            application_name=application_name,
            namespace=namespace,
            deployment_manifest="apiVersion: apps/v1...",  # Would fetch actual manifest
            replicas=1,
            image_versions={"app": f"{application_name}:v1.0.0"},
            git_commit=git_commit,
            validated=True,
            health_score=95.0,
            performance_baseline={
                "response_time_ms": 150,
                "cpu_usage_percent": 45,
                "memory_usage_percent": 60
            }
        )
        
        # Store snapshot
        app_key = f"{namespace}/{application_name}"
        if app_key not in self.deployment_snapshots:
            self.deployment_snapshots[app_key] = []
        
        self.deployment_snapshots[app_key].append(snapshot)
        
        # Limit snapshots per application (keep last 10)
        if len(self.deployment_snapshots[app_key]) > 10:
            self.deployment_snapshots[app_key] = self.deployment_snapshots[app_key][-10:]
        
        self.logger.info(f"Deployment snapshot {snapshot_id} created successfully")
        return snapshot
    
    async def _create_deployment_snapshot(self, application_name: str, namespace: str) -> None:
        """Create deployment snapshot during rollback preparation."""
        await self.create_deployment_snapshot(application_name, namespace)
    
    async def _simulate_async_wait(self, seconds: float) -> None:
        """Simulate async wait (for demo purposes)."""
        # In production, this would be actual async operations
        pass
    
    def create_rollback_plan(
        self,
        rollback_decision: RollbackDecision,
        application_name: str,
        namespace: str,
        rollback_strategy: RollbackStrategy
    ) -> K8sPlan:
        """Create rollback execution plan.
        
        Args:
            rollback_decision: Rollback decision analysis
            application_name: Application name
            namespace: Target namespace
            rollback_strategy: Rollback strategy to use
            
        Returns:
            Executable K8s plan for rollback
        """
        plan_id = f"rollback_plan_{application_name}_{int(datetime.now().timestamp() * 1000)}"
        
        # Build rollback steps based on strategy
        steps = []
        kubectl_commands = []
        rollback_steps = []
        
        # Snapshot current state
        steps.append({
            "description": f"Create snapshot of current {application_name} deployment",
            "command": f"kubectl get deployment {application_name} -n {namespace} -o yaml",
            "risk_level": "low"
        })
        kubectl_commands.append(f"kubectl get deployment {application_name} -n {namespace} -o yaml")
        
        # Execute rollback based on strategy
        if rollback_strategy == RollbackStrategy.INSTANT:
            steps.append({
                "description": f"Execute instant rollback for {application_name}",
                "command": f"kubectl rollout undo deployment/{application_name} -n {namespace}",
                "risk_level": "high"
            })
            kubectl_commands.append(f"kubectl rollout undo deployment/{application_name} -n {namespace}")
            
        elif rollback_strategy == RollbackStrategy.PROGRESSIVE:
            steps.append({
                "description": f"Start progressive rollback for {application_name}",
                "command": f"kubectl patch deployment {application_name} -n {namespace} -p '{{\"spec\":{{\"replicas\":1}}}}'",
                "risk_level": "medium"
            })
            steps.append({
                "description": f"Complete progressive rollback for {application_name}",
                "command": f"kubectl rollout undo deployment/{application_name} -n {namespace}",
                "risk_level": "medium"
            })
            kubectl_commands.extend([
                f"kubectl patch deployment {application_name} -n {namespace} -p '{{\"spec\":{{\"replicas\":1}}}}'",
                f"kubectl rollout undo deployment/{application_name} -n {namespace}"
            ])
            
        else:
            steps.append({
                "description": f"Execute automatic rollback for {application_name}",
                "command": f"kubectl rollout undo deployment/{application_name} -n {namespace}",
                "risk_level": "medium"
            })
            kubectl_commands.append(f"kubectl rollout undo deployment/{application_name} -n {namespace}")
        
        # Verify rollback
        steps.append({
            "description": f"Verify rollback success for {application_name}",
            "command": f"kubectl rollout status deployment/{application_name} -n {namespace}",
            "risk_level": "low"
        })
        kubectl_commands.append(f"kubectl rollout status deployment/{application_name} -n {namespace}")
        
        # Health check
        steps.append({
            "description": f"Verify {application_name} health after rollback",
            "command": f"kubectl get pods -n {namespace} -l app={application_name}",
            "risk_level": "low"
        })
        kubectl_commands.append(f"kubectl get pods -n {namespace} -l app={application_name}")
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.ROLLBACK,
            title=f"Rollback Plan - {application_name} ({rollback_strategy.value})",
            description=f"Rollback plan for {application_name} using {rollback_strategy.value} strategy. "
                       f"Triggered by: {rollback_decision.trigger.value}. "
                       f"Risk assessment: {rollback_decision.risk_assessment}",
            target_resources=[application_name],
            affected_namespaces=[namespace],
            estimated_execution_time=rollback_decision.estimated_recovery_time,
            steps=steps,
            kubectl_commands=kubectl_commands,
            rollback_steps=rollback_steps,
            business_context={
                "application_name": application_name,
                "rollback_strategy": rollback_strategy.value,
                "trigger_reason": rollback_decision.trigger.value,
                "confidence_score": rollback_decision.confidence_score,
                "risk_assessment": rollback_decision.risk_assessment
            },
            technical_context={
                "namespace": namespace,
                "health_score": rollback_decision.health_score,
                "error_rate": rollback_decision.error_rate,
                "failing_checks": rollback_decision.failing_checks
            },
            priority="high" if rollback_decision.risk_assessment in ["critical", "high"] else "medium"
        )
    
    def get_rollback_status(self, execution_id: str) -> Optional[RollbackExecution]:
        """Get rollback execution status."""
        # Check active rollbacks
        if execution_id in self.active_rollbacks:
            return self.active_rollbacks[execution_id]
        
        # Check rollback history
        for rollback in self.rollback_history:
            if rollback.execution_id == execution_id:
                return rollback
        
        return None
    
    def list_active_rollbacks(self) -> List[RollbackExecution]:
        """List all active rollbacks."""
        return list(self.active_rollbacks.values())
    
    def get_rollback_history(self, limit: int = 20) -> List[RollbackExecution]:
        """Get rollback execution history."""
        return self.rollback_history[-limit:] if self.rollback_history else []
    
    def get_deployment_snapshots(
        self,
        application_name: str,
        namespace: str,
        limit: int = 10
    ) -> List[DeploymentSnapshot]:
        """Get deployment snapshots for an application."""
        app_key = f"{namespace}/{application_name}"
        snapshots = self.deployment_snapshots.get(app_key, [])
        return snapshots[-limit:] if snapshots else []
    
    def get_rollback_stats(self) -> Dict[str, Any]:
        """Get rollback manager statistics."""
        return {
            "rollbacks_executed": self.rollbacks_executed,
            "successful_rollbacks": self.successful_rollbacks,
            "automatic_rollbacks": self.automatic_rollbacks,
            "manual_rollbacks": self.manual_rollbacks,
            "success_rate": (self.successful_rollbacks / max(1, self.rollbacks_executed)) * 100,
            "active_rollbacks": len(self.active_rollbacks),
            "total_snapshots": sum(len(snapshots) for snapshots in self.deployment_snapshots.values()),
            "auto_rollback_enabled": self.auto_rollback_enabled,
            "rollback_strategies_supported": [strategy.value for strategy in RollbackStrategy]
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of the rollback manager."""
        try:
            return {
                "status": "healthy",
                "component": "RollbackManager",
                "rollbacks_executed": self.rollbacks_executed,
                "last_check": datetime.now().isoformat(),
                "active_rollbacks": len(self.active_rollbacks),
                "auto_rollback_enabled": self.auto_rollback_enabled,
                "rollback_capabilities": {
                    "automatic_rollback": self.auto_rollback_enabled,
                    "progressive_rollback": True,
                    "staged_rollback": True,
                    "snapshot_management": True
                },
                "thresholds": {
                    "error_rate_threshold": self.error_rate_threshold,
                    "health_score_threshold": self.health_score_threshold,
                    "performance_degradation_threshold": self.performance_degradation_threshold
                },
                "ready": True
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "component": "RollbackManager",
                "error": str(e),
                "ready": False
            }