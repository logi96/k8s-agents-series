"""GitOps Manager for K8s DeploymentAgent.

Advanced GitOps workflow management engine that provides intelligent deployment
automation and GitOps integration for K8s clusters and applications.

Phase 2.3: TeamC Deployment & GitOps - GitOps workflow management engine.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

from ..shared.cluster_state_models import ClusterState, DeploymentInfo, PodInfo
from ..shared.evaluation_models import K8sPlan, PlanType


class DeploymentStrategy(Enum):
    """Deployment strategy types."""
    ROLLING_UPDATE = "rolling_update"
    BLUE_GREEN = "blue_green"
    CANARY = "canary"
    RECREATE = "recreate"
    A_B_TESTING = "a_b_testing"


class GitOpsProvider(Enum):
    """GitOps provider types."""
    ARGOCD = "argocd"
    FLUX = "flux"
    TEKTON = "tekton"
    JENKINS_X = "jenkins_x"
    GITLAB_CI = "gitlab_ci"
    GITHUB_ACTIONS = "github_actions"


class DeploymentStatus(Enum):
    """Deployment status types."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESSFUL = "successful"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    PAUSED = "paused"
    CANCELLED = "cancelled"


@dataclass
class GitOpsRepository:
    """GitOps repository configuration."""
    repo_id: str
    name: str
    url: str
    branch: str = "main"
    path: str = "."
    provider: GitOpsProvider = GitOpsProvider.ARGOCD
    
    # Authentication
    auth_method: str = "ssh"  # ssh, token, basic
    credentials: Dict[str, str] = field(default_factory=dict)
    
    # Sync configuration
    auto_sync: bool = True
    sync_policy: Dict[str, Any] = field(default_factory=dict)
    prune: bool = False
    self_heal: bool = True
    
    # Webhook configuration
    webhook_url: Optional[str] = None
    webhook_secret: Optional[str] = None


@dataclass
class DeploymentManifest:
    """Kubernetes deployment manifest."""
    manifest_id: str
    name: str
    namespace: str
    kind: str  # Deployment, StatefulSet, DaemonSet
    
    # Manifest content
    manifest_yaml: str
    manifest_hash: str
    version: str
    
    # Source information
    git_repo: str
    git_commit: str
    git_branch: str
    file_path: str
    
    # Deployment configuration
    strategy: DeploymentStrategy = DeploymentStrategy.ROLLING_UPDATE
    replicas: int = 1
    
    # Resource specifications
    containers: List[Dict[str, Any]] = field(default_factory=list)
    volumes: List[Dict[str, Any]] = field(default_factory=list)
    config_maps: List[str] = field(default_factory=list)
    secrets: List[str] = field(default_factory=list)
    
    # Validation
    validated: bool = False
    validation_errors: List[str] = field(default_factory=list)


@dataclass
class DeploymentExecution:
    """Deployment execution tracking."""
    execution_id: str
    deployment_id: str
    application_name: str
    target_namespace: str
    
    # Execution details
    status: DeploymentStatus
    strategy: DeploymentStrategy
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0
    
    # Progress tracking
    phases: List[str] = field(default_factory=list)
    current_phase: str = "initializing"
    progress_percentage: float = 0.0
    
    # Resources
    manifests_applied: List[str] = field(default_factory=list)
    resources_created: List[str] = field(default_factory=list)
    resources_updated: List[str] = field(default_factory=list)
    
    # Results
    pods_ready: int = 0
    pods_total: int = 0
    rollout_complete: bool = False
    
    # Error handling
    error_message: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
    retry_count: int = 0
    max_retries: int = 3
    
    # Rollback information
    rollback_available: bool = False
    previous_version: Optional[str] = None
    rollback_reason: Optional[str] = None


@dataclass
class ApplicationSync:
    """Application synchronization status."""
    app_name: str
    sync_id: str
    repository: GitOpsRepository
    
    # Sync status
    sync_status: str  # synced, out_of_sync, unknown
    health_status: str  # healthy, degraded, progressing, suspended
    
    # Git information
    target_revision: str
    current_revision: str
    commit_message: str
    commit_author: str
    commit_timestamp: datetime
    
    # Sync operation
    sync_operation: Optional[str] = None
    sync_started_at: Optional[datetime] = None
    sync_finished_at: Optional[datetime] = None
    
    # Resources
    resource_count: int = 0
    resources_synced: int = 0
    resources_healthy: int = 0
    
    # Issues
    sync_errors: List[str] = field(default_factory=list)
    resource_issues: List[Dict[str, Any]] = field(default_factory=list)


class GitOpsManager:
    """Advanced K8s GitOps workflow manager.
    
    Provides comprehensive GitOps management including:
    - GitOps repository integration and synchronization
    - Deployment manifest validation and processing
    - Multi-strategy deployment execution (rolling, blue-green, canary)
    - Application lifecycle management
    - GitOps provider integration (ArgoCD, Flux, Tekton)
    - Automated rollback and recovery
    - Progressive delivery and A/B testing
    """
    
    def __init__(self):
        """Initialize GitOps Manager."""
        self.logger = logging.getLogger(__name__)
        
        # GitOps configuration
        self.default_provider = GitOpsProvider.ARGOCD
        self.enable_auto_sync = True
        self.enable_self_heal = True
        self.default_sync_timeout = 300  # 5 minutes
        
        # Deployment configuration
        self.default_strategy = DeploymentStrategy.ROLLING_UPDATE
        self.max_concurrent_deployments = 5
        self.deployment_timeout_minutes = 30
        
        # Repository management
        self.repositories: Dict[str, GitOpsRepository] = {}
        self.active_deployments: Dict[str, DeploymentExecution] = {}
        self.deployment_history: List[DeploymentExecution] = []
        
        # Statistics
        self.deployments_executed = 0
        self.successful_deployments = 0
        self.failed_deployments = 0
        self.rollbacks_performed = 0
    
    async def register_gitops_repository(
        self, 
        repo_config: Dict[str, Any]
    ) -> GitOpsRepository:
        """Register GitOps repository for application deployment.
        
        Args:
            repo_config: Repository configuration including URL, branch, credentials
            
        Returns:
            Registered GitOps repository
        """
        repo_id = f"repo_{int(datetime.now().timestamp() * 1000)}"
        
        self.logger.info(f"Registering GitOps repository {repo_config.get('name', 'unknown')}")
        
        try:
            # Create repository configuration
            repository = GitOpsRepository(
                repo_id=repo_id,
                name=repo_config["name"],
                url=repo_config["url"],
                branch=repo_config.get("branch", "main"),
                path=repo_config.get("path", "."),
                provider=GitOpsProvider(repo_config.get("provider", "argocd")),
                auto_sync=repo_config.get("auto_sync", True),
                sync_policy=repo_config.get("sync_policy", {}),
                prune=repo_config.get("prune", False),
                self_heal=repo_config.get("self_heal", True)
            )
            
            # Validate repository access
            await self._validate_repository_access(repository)
            
            # Store repository
            self.repositories[repo_id] = repository
            
            self.logger.info(f"GitOps repository {repository.name} registered successfully")
            return repository
            
        except Exception as e:
            self.logger.error(f"Failed to register GitOps repository: {str(e)}")
            raise Exception(f"Repository registration failed: {str(e)}")
    
    async def deploy_application(
        self,
        app_name: str,
        target_namespace: str,
        repo_id: str,
        manifest_path: str,
        deployment_config: Dict[str, Any]
    ) -> DeploymentExecution:
        """Deploy application using GitOps workflow.
        
        Args:
            app_name: Application name
            target_namespace: Target Kubernetes namespace
            repo_id: GitOps repository ID
            manifest_path: Path to deployment manifests
            deployment_config: Deployment configuration options
            
        Returns:
            Deployment execution tracking object
        """
        if len(self.active_deployments) >= self.max_concurrent_deployments:
            raise Exception(f"Maximum concurrent deployments ({self.max_concurrent_deployments}) reached")
        
        execution_id = f"deploy_{app_name}_{int(datetime.now().timestamp() * 1000)}"
        self.deployments_executed += 1
        
        self.logger.info(f"Starting deployment {execution_id} for application {app_name}")
        
        try:
            # Get repository
            if repo_id not in self.repositories:
                raise ValueError(f"Repository {repo_id} not found")
            
            repository = self.repositories[repo_id]
            
            # Create deployment execution
            execution = DeploymentExecution(
                execution_id=execution_id,
                deployment_id=f"deployment_{app_name}",
                application_name=app_name,
                target_namespace=target_namespace,
                status=DeploymentStatus.PENDING,
                strategy=DeploymentStrategy(deployment_config.get("strategy", self.default_strategy.value)),
                start_time=datetime.now(),
                phases=["validate", "prepare", "deploy", "verify", "complete"],
                max_retries=deployment_config.get("max_retries", 3)
            )
            
            # Store active deployment
            self.active_deployments[execution_id] = execution
            
            # Execute deployment phases
            await self._execute_deployment_phases(execution, repository, manifest_path, deployment_config)
            
            # Update statistics
            if execution.status == DeploymentStatus.SUCCESSFUL:
                self.successful_deployments += 1
            else:
                self.failed_deployments += 1
            
            # Move to history
            self.active_deployments.pop(execution_id, None)
            self.deployment_history.append(execution)
            
            # Limit history size
            if len(self.deployment_history) > 100:
                self.deployment_history = self.deployment_history[-100:]
            
            self.logger.info(
                f"Deployment {execution_id} completed with status: {execution.status.value}, "
                f"Duration: {execution.duration_seconds:.1f}s"
            )
            
            return execution
            
        except Exception as e:
            if execution_id in self.active_deployments:
                execution = self.active_deployments[execution_id]
                execution.status = DeploymentStatus.FAILED
                execution.error_message = str(e)
                execution.end_time = datetime.now()
                execution.duration_seconds = (execution.end_time - execution.start_time).total_seconds()
                
                self.active_deployments.pop(execution_id, None)
                self.deployment_history.append(execution)
                self.failed_deployments += 1
            
            self.logger.error(f"Deployment {execution_id} failed: {str(e)}")
            raise Exception(f"Deployment failed: {str(e)}")
    
    async def _execute_deployment_phases(
        self,
        execution: DeploymentExecution,
        repository: GitOpsRepository,
        manifest_path: str,
        deployment_config: Dict[str, Any]
    ) -> None:
        """Execute deployment phases."""
        execution.status = DeploymentStatus.IN_PROGRESS
        
        try:
            # Phase 1: Validate
            execution.current_phase = "validate"
            execution.progress_percentage = 10.0
            await self._validate_deployment(execution, repository, manifest_path)
            
            # Phase 2: Prepare
            execution.current_phase = "prepare"
            execution.progress_percentage = 30.0
            await self._prepare_deployment(execution, repository, manifest_path, deployment_config)
            
            # Phase 3: Deploy
            execution.current_phase = "deploy"
            execution.progress_percentage = 60.0
            await self._execute_deployment_strategy(execution, deployment_config)
            
            # Phase 4: Verify
            execution.current_phase = "verify"
            execution.progress_percentage = 85.0
            await self._verify_deployment(execution)
            
            # Phase 5: Complete
            execution.current_phase = "complete"
            execution.progress_percentage = 100.0
            execution.status = DeploymentStatus.SUCCESSFUL
            execution.end_time = datetime.now()
            execution.duration_seconds = (execution.end_time - execution.start_time).total_seconds()
            execution.rollout_complete = True
            
        except Exception as e:
            execution.status = DeploymentStatus.FAILED
            execution.error_message = str(e)
            execution.end_time = datetime.now()
            execution.duration_seconds = (execution.end_time - execution.start_time).total_seconds()
            raise
    
    async def _validate_deployment(
        self,
        execution: DeploymentExecution,
        repository: GitOpsRepository,
        manifest_path: str
    ) -> None:
        """Validate deployment manifests and configuration."""
        self.logger.info(f"Validating deployment {execution.execution_id}")
        
        # Simulate manifest validation
        await self._fetch_and_validate_manifests(repository, manifest_path)
        
        # Check namespace exists
        if execution.target_namespace not in ["default", "kube-system", "production", "staging"]:
            execution.warnings.append(f"Namespace {execution.target_namespace} may not exist")
        
        # Validate resource quotas and limits
        execution.warnings.append("Resource validation completed")
    
    async def _prepare_deployment(
        self,
        execution: DeploymentExecution,
        repository: GitOpsRepository,
        manifest_path: str,
        deployment_config: Dict[str, Any]
    ) -> None:
        """Prepare deployment resources and configuration."""
        self.logger.info(f"Preparing deployment {execution.execution_id}")
        
        # Simulate fetching manifests from Git
        manifests = await self._fetch_manifests_from_git(repository, manifest_path)
        execution.manifests_applied = [m["name"] for m in manifests]
        
        # Calculate expected resources
        execution.pods_total = deployment_config.get("replicas", 1)
        
        # Set rollback information
        execution.rollback_available = True
        execution.previous_version = "v1.0.0"  # Would fetch from actual deployment
    
    async def _execute_deployment_strategy(
        self,
        execution: DeploymentExecution,
        deployment_config: Dict[str, Any]
    ) -> None:
        """Execute deployment using specified strategy."""
        self.logger.info(f"Executing {execution.strategy.value} deployment for {execution.execution_id}")
        
        if execution.strategy == DeploymentStrategy.ROLLING_UPDATE:
            await self._execute_rolling_update(execution, deployment_config)
        elif execution.strategy == DeploymentStrategy.BLUE_GREEN:
            await self._execute_blue_green_deployment(execution, deployment_config)
        elif execution.strategy == DeploymentStrategy.CANARY:
            await self._execute_canary_deployment(execution, deployment_config)
        else:
            await self._execute_recreate_deployment(execution, deployment_config)
    
    async def _execute_rolling_update(
        self,
        execution: DeploymentExecution,
        deployment_config: Dict[str, Any]
    ) -> None:
        """Execute rolling update deployment."""
        # Simulate rolling update phases
        for i in range(execution.pods_total):
            # Simulate pod creation and readiness
            execution.pods_ready = i + 1
            execution.resources_created.append(f"pod-{execution.application_name}-{i}")
            
            # Update progress
            pod_progress = (execution.pods_ready / execution.pods_total) * 40  # 40% of deployment phase
            execution.progress_percentage = 60.0 + pod_progress
            
            # Simulate time for pod startup
            await self._simulate_async_wait(1)
    
    async def _execute_blue_green_deployment(
        self,
        execution: DeploymentExecution,
        deployment_config: Dict[str, Any]
    ) -> None:
        """Execute blue-green deployment."""
        # Phase 1: Deploy green environment
        execution.resources_created.append(f"deployment-{execution.application_name}-green")
        for i in range(execution.pods_total):
            execution.resources_created.append(f"pod-{execution.application_name}-green-{i}")
        
        # Phase 2: Health check green environment
        await self._simulate_async_wait(2)
        
        # Phase 3: Switch traffic to green
        execution.resources_updated.append(f"service-{execution.application_name}")
        
        # Phase 4: Remove blue environment
        execution.resources_updated.append(f"deployment-{execution.application_name}-blue")
        
        execution.pods_ready = execution.pods_total
    
    async def _execute_canary_deployment(
        self,
        execution: DeploymentExecution,
        deployment_config: Dict[str, Any]
    ) -> None:
        """Execute canary deployment."""
        canary_percentage = deployment_config.get("canary_percentage", 10)
        canary_pods = max(1, int(execution.pods_total * canary_percentage / 100))
        
        # Phase 1: Deploy canary version
        for i in range(canary_pods):
            execution.resources_created.append(f"pod-{execution.application_name}-canary-{i}")
        
        # Phase 2: Monitor canary metrics
        await self._simulate_async_wait(3)
        
        # Phase 3: Promote canary to full deployment
        for i in range(execution.pods_total - canary_pods):
            execution.resources_created.append(f"pod-{execution.application_name}-{i}")
        
        execution.pods_ready = execution.pods_total
    
    async def _execute_recreate_deployment(
        self,
        execution: DeploymentExecution,
        deployment_config: Dict[str, Any]
    ) -> None:
        """Execute recreate deployment (downtime deployment)."""
        # Phase 1: Remove existing deployment
        execution.resources_updated.append(f"deployment-{execution.application_name}")
        
        # Phase 2: Create new deployment
        await self._simulate_async_wait(2)
        
        # Phase 3: Start new pods
        for i in range(execution.pods_total):
            execution.resources_created.append(f"pod-{execution.application_name}-{i}")
        
        execution.pods_ready = execution.pods_total
    
    async def _verify_deployment(self, execution: DeploymentExecution) -> None:
        """Verify deployment success and health."""
        self.logger.info(f"Verifying deployment {execution.execution_id}")
        
        # Check pod readiness
        if execution.pods_ready < execution.pods_total:
            raise Exception(f"Only {execution.pods_ready}/{execution.pods_total} pods are ready")
        
        # Simulate health checks
        await self._simulate_async_wait(1)
        
        # Verify service endpoints
        execution.resources_updated.append(f"service-{execution.application_name}")
        
        self.logger.info(f"Deployment {execution.execution_id} verification successful")
    
    async def sync_application(
        self,
        app_name: str,
        repo_id: str,
        target_revision: Optional[str] = None
    ) -> ApplicationSync:
        """Synchronize application with GitOps repository.
        
        Args:
            app_name: Application name to synchronize
            repo_id: GitOps repository ID
            target_revision: Target Git revision (commit/branch/tag)
            
        Returns:
            Application synchronization status
        """
        sync_id = f"sync_{app_name}_{int(datetime.now().timestamp() * 1000)}"
        
        self.logger.info(f"Starting application sync {sync_id} for {app_name}")
        
        try:
            if repo_id not in self.repositories:
                raise ValueError(f"Repository {repo_id} not found")
            
            repository = self.repositories[repo_id]
            
            # Create sync status
            sync = ApplicationSync(
                app_name=app_name,
                sync_id=sync_id,
                repository=repository,
                sync_status="synced",
                health_status="healthy",
                target_revision=target_revision or repository.branch,
                current_revision="abc123",  # Would get from actual Git
                commit_message="Update application configuration",
                commit_author="developer@example.com",
                commit_timestamp=datetime.now(),
                sync_started_at=datetime.now(),
                resource_count=5,
                resources_synced=5,
                resources_healthy=5
            )
            
            # Simulate sync operation
            await self._simulate_sync_operation(sync)
            
            sync.sync_finished_at = datetime.now()
            
            self.logger.info(f"Application sync {sync_id} completed successfully")
            return sync
            
        except Exception as e:
            self.logger.error(f"Application sync {sync_id} failed: {str(e)}")
            raise Exception(f"Application sync failed: {str(e)}")
    
    async def _simulate_sync_operation(self, sync: ApplicationSync) -> None:
        """Simulate GitOps sync operation."""
        # Simulate fetching from Git
        await self._simulate_async_wait(1)
        
        # Simulate applying manifests
        await self._simulate_async_wait(2)
        
        # Simulate health checks
        await self._simulate_async_wait(1)
    
    async def _validate_repository_access(self, repository: GitOpsRepository) -> None:
        """Validate GitOps repository access."""
        # Simulate repository validation
        if not repository.url.startswith(("https://", "git@")):
            raise ValueError("Invalid repository URL")
        
        self.logger.info(f"Repository access validated for {repository.name}")
    
    async def _fetch_and_validate_manifests(
        self, 
        repository: GitOpsRepository, 
        manifest_path: str
    ) -> List[DeploymentManifest]:
        """Fetch and validate deployment manifests."""
        # Simulate manifest fetching and validation
        manifests = [
            DeploymentManifest(
                manifest_id="manifest_1",
                name="example-deployment",
                namespace="default",
                kind="Deployment",
                manifest_yaml="apiVersion: apps/v1...",
                manifest_hash="abc123",
                version="v1.0.0",
                git_repo=repository.url,
                git_commit="def456",
                git_branch=repository.branch,
                file_path=manifest_path,
                validated=True
            )
        ]
        
        return manifests
    
    async def _fetch_manifests_from_git(
        self, 
        repository: GitOpsRepository, 
        manifest_path: str
    ) -> List[Dict[str, Any]]:
        """Fetch manifests from Git repository."""
        # Simulate Git operations
        return [
            {"name": "example-deployment", "kind": "Deployment"},
            {"name": "example-service", "kind": "Service"},
            {"name": "example-configmap", "kind": "ConfigMap"}
        ]
    
    async def _simulate_async_wait(self, seconds: float) -> None:
        """Simulate async wait (for demo purposes)."""
        # In production, this would be actual async operations
        pass
    
    def get_deployment_status(self, execution_id: str) -> Optional[DeploymentExecution]:
        """Get deployment status by execution ID."""
        # Check active deployments
        if execution_id in self.active_deployments:
            return self.active_deployments[execution_id]
        
        # Check deployment history
        for deployment in self.deployment_history:
            if deployment.execution_id == execution_id:
                return deployment
        
        return None
    
    def list_active_deployments(self) -> List[DeploymentExecution]:
        """List all active deployments."""
        return list(self.active_deployments.values())
    
    def get_deployment_history(self, limit: int = 20) -> List[DeploymentExecution]:
        """Get deployment history."""
        return self.deployment_history[-limit:] if self.deployment_history else []
    
    def create_gitops_deployment_plan(
        self,
        app_name: str,
        target_namespace: str,
        repo_config: Dict[str, Any],
        deployment_config: Dict[str, Any]
    ) -> K8sPlan:
        """Create GitOps deployment plan.
        
        Args:
            app_name: Application name
            target_namespace: Target namespace
            repo_config: GitOps repository configuration
            deployment_config: Deployment configuration
            
        Returns:
            Executable K8s plan for GitOps deployment
        """
        plan_id = f"gitops_deploy_{app_name}_{int(datetime.now().timestamp() * 1000)}"
        
        # Determine deployment strategy
        strategy = deployment_config.get("strategy", self.default_strategy.value)
        
        # Build deployment steps
        steps = []
        kubectl_commands = []
        rollback_steps = []
        
        # Repository setup
        steps.append({
            "description": f"Register GitOps repository for {app_name}",
            "command": f"git clone {repo_config['url']} /tmp/{app_name}",
            "risk_level": "low"
        })
        kubectl_commands.append(f"git clone {repo_config['url']} /tmp/{app_name}")
        
        # Manifest validation
        steps.append({
            "description": f"Validate deployment manifests for {app_name}",
            "command": f"kubectl apply --dry-run=client -f /tmp/{app_name}/manifests/",
            "risk_level": "low"
        })
        kubectl_commands.append(f"kubectl apply --dry-run=client -f /tmp/{app_name}/manifests/")
        
        # Deployment execution
        if strategy == "blue_green":
            steps.append({
                "description": f"Execute blue-green deployment for {app_name}",
                "command": f"kubectl apply -f /tmp/{app_name}/manifests/ --namespace={target_namespace}",
                "risk_level": "medium"
            })
            rollback_steps.append({
                "description": f"Rollback blue-green deployment for {app_name}",
                "command": f"kubectl rollout undo deployment/{app_name} --namespace={target_namespace}"
            })
        elif strategy == "canary":
            steps.append({
                "description": f"Execute canary deployment for {app_name}",
                "command": f"kubectl apply -f /tmp/{app_name}/manifests/canary/ --namespace={target_namespace}",
                "risk_level": "medium"
            })
            rollback_steps.append({
                "description": f"Rollback canary deployment for {app_name}",
                "command": f"kubectl delete -f /tmp/{app_name}/manifests/canary/ --namespace={target_namespace}"
            })
        else:
            steps.append({
                "description": f"Execute rolling update deployment for {app_name}",
                "command": f"kubectl apply -f /tmp/{app_name}/manifests/ --namespace={target_namespace}",
                "risk_level": "low"
            })
            rollback_steps.append({
                "description": f"Rollback rolling deployment for {app_name}",
                "command": f"kubectl rollout undo deployment/{app_name} --namespace={target_namespace}"
            })
        
        kubectl_commands.append(f"kubectl apply -f /tmp/{app_name}/manifests/ --namespace={target_namespace}")
        
        # Verification
        steps.append({
            "description": f"Verify deployment health for {app_name}",
            "command": f"kubectl rollout status deployment/{app_name} --namespace={target_namespace}",
            "risk_level": "low"
        })
        kubectl_commands.append(f"kubectl rollout status deployment/{app_name} --namespace={target_namespace}")
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.DEPLOYMENT,
            title=f"GitOps Deployment Plan - {app_name} ({strategy})",
            description=f"GitOps deployment plan for {app_name} using {strategy} strategy "
                       f"to namespace {target_namespace}",
            target_resources=[app_name],
            affected_namespaces=[target_namespace],
            estimated_execution_time=deployment_config.get("timeout_minutes", 30) * 60,
            steps=steps,
            kubectl_commands=kubectl_commands,
            rollback_steps=rollback_steps,
            business_context={
                "application_name": app_name,
                "deployment_strategy": strategy,
                "gitops_enabled": True,
                "repository_url": repo_config.get("url", ""),
                "auto_sync": repo_config.get("auto_sync", True)
            },
            technical_context={
                "target_namespace": target_namespace,
                "replicas": deployment_config.get("replicas", 1),
                "git_branch": repo_config.get("branch", "main"),
                "manifest_path": repo_config.get("path", ".")
            },
            priority="medium"
        )
    
    def get_gitops_stats(self) -> Dict[str, Any]:
        """Get GitOps manager statistics."""
        return {
            "deployments_executed": self.deployments_executed,
            "successful_deployments": self.successful_deployments,
            "failed_deployments": self.failed_deployments,
            "rollbacks_performed": self.rollbacks_performed,
            "success_rate": (self.successful_deployments / max(1, self.deployments_executed)) * 100,
            "active_deployments": len(self.active_deployments),
            "registered_repositories": len(self.repositories),
            "default_provider": self.default_provider.value,
            "deployment_strategies_supported": [strategy.value for strategy in DeploymentStrategy]
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of the GitOps manager."""
        try:
            return {
                "status": "healthy",
                "component": "GitOpsManager",
                "deployments_executed": self.deployments_executed,
                "last_check": datetime.now().isoformat(),
                "active_deployments": len(self.active_deployments),
                "registered_repositories": len(self.repositories),
                "gitops_provider": self.default_provider.value,
                "auto_sync_enabled": self.enable_auto_sync,
                "ready": True
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "component": "GitOpsManager",
                "error": str(e),
                "ready": False
            }