# K8s 지능형 운영 시스템 - 배포 에이전트

> **K8s 지능형 운영 시스템** - 배포 에이전트 구현  
> GitOps 워크플로우, 롤백 관리, 배포 검증을 담당하는 배포 전문 에이전트

## 📖 문서 네비게이션

**에이전트 시스템**
- [마스터 오케스트레이터](01-master-orchestrator.md)
- [운영 에이전트](02-ops-agent.md)
- [보안 에이전트](03-security-agent.md)
- **[배포 에이전트](04-deployment-agent.md)** ← 현재 문서
- [에이전트 통신](05-agent-communication.md)

---

## 5. 배포 에이전트 (Deployment Agent)

### 5.1 배포 에이전트 개요

배포 에이전트는 쿠버네티스 클러스터의 애플리케이션 배포 및 생명주기 관리를 담당하는 전문 에이전트입니다. GitOps 워크플로우, 자동 롤백, 배포 상태 검증, 다중 환경 관리 등 배포와 관련된 모든 작업을 자동화합니다.

#### **핵심 역할**
- **GitOps 관리**: ArgoCD 기반 GitOps 워크플로우 자동화
- **배포 상태 추적**: 실시간 배포 진행상황 모니터링
- **자동 롤백**: 실패한 배포의 자동 감지 및 롤백
- **환경 관리**: 개발/스테이징/프로덕션 환경 간 동기화
- **배포 검증**: 배포 후 헬스체크 및 성능 검증

### 5.2 아키텍처 설계

#### **클래스 구조**

```python
# agents/deployment_agent/src/agent.py
from strands_agents import Agent, AgentConfig
from typing import Dict, Any, List, Optional
import asyncio
from datetime import datetime, timedelta
from enum import Enum

class DeploymentStatus(Enum):
    """배포 상태 열거형"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"  
    SUCCESS = "success"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    UNKNOWN = "unknown"

class DeploymentAgent(Agent):
    """배포 에이전트 메인 클래스"""
    
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        
        # MCP 클라이언트들
        self.mcp_clients = {
            "kom": None,  # Kubernetes Operations Management
            "argocd": None,  # ArgoCD GitOps (Phase 2에서 구현)
            "prometheus": None,  # 배포 메트릭 수집
        }
        
        # 전문 모듈들
        self.gitops_manager = GitOpsManager(self.mcp_clients)
        self.rollback_manager = RollbackManager(self.mcp_clients)
        self.health_checker = HealthChecker(self.mcp_clients)
        self.environment_manager = EnvironmentManager(self.mcp_clients)
        
        self._init_mcp_clients()
        
    async def process(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """메인 쿼리 처리 메서드"""
        task_type = context.get("task_type", "general")
        
        self.logger.info("Processing deployment query",
                        task_type=task_type,
                        query=query[:100])
        
        try:
            # 작업 유형에 따른 처리 분기
            if "status" in query.lower() or "상태" in query:
                return await self._handle_status_query(query, context)
            elif "deploy" in query.lower() or "배포" in query:
                return await self._handle_deploy_query(query, context)
            elif "rollback" in query.lower() or "롤백" in query:
                return await self._handle_rollback_query(query, context)
            elif "environment" in query.lower() or "환경" in query:
                return await self._handle_environment_query(query, context)
            else:
                return await self._handle_general_deployment_query(query, context)
                
        except Exception as e:
            self.logger.error("Deployment agent processing failed", error=str(e))
            return {
                "status": "error",
                "error": str(e),
                "agent": "DeploymentAgent"
            }
    
    async def _handle_status_query(self, query: str, context: Dict) -> Dict[str, Any]:
        """배포 상태 쿼리 처리"""
        app_name = context.get("resource_name") or self._extract_app_name(query)
        namespace = context.get("namespace", "default")
        
        if app_name:
            # 특정 애플리케이션 상태 조회
            status = await self.get_deployment_status(app_name, namespace)
        else:
            # 전체 배포 상태 개요
            status = await self.get_all_deployments_status(namespace)
        
        return {
            "status": "success",
            "summary": "배포 상태 조회 완료",
            "data": status,
            "recommendations": self._generate_status_recommendations(status)
        }
    
    async def _handle_deploy_query(self, query: str, context: Dict) -> Dict[str, Any]:
        """배포 실행 쿼리 처리"""
        app_name = context.get("resource_name") or self._extract_app_name(query)
        target_env = context.get("environment", "staging")
        
        if not app_name:
            return {
                "status": "error",
                "error": "애플리케이션 이름을 찾을 수 없습니다"
            }
        
        # 배포 실행
        deploy_result = await self.trigger_deployment(app_name, target_env)
        
        return {
            "status": "success",
            "summary": f"{app_name} 애플리케이션을 {target_env} 환경에 배포 시작",
            "data": deploy_result,
            "actions": [
                {
                    "description": "배포 진행상황 모니터링",
                    "command": f"kubectl rollout status deployment/{app_name} -n {target_env}"
                }
            ]
        }
    
    async def get_deployment_status(self, app_name: str, namespace: str = "default") -> Dict[str, Any]:
        """특정 애플리케이션의 배포 상태 조회"""
        try:
            # Kubernetes 배포 상태 확인
            deployment_info = await self.mcp_clients["kom"].call_tool(
                "get_deployment",
                {"name": app_name, "namespace": namespace}
            )
            
            if not deployment_info.get("data"):
                return {
                    "app_name": app_name,
                    "namespace": namespace,
                    "status": DeploymentStatus.UNKNOWN.value,
                    "message": "배포를 찾을 수 없습니다"
                }
            
            deployment = deployment_info["data"]
            
            # 배포 상태 분석
            status = self._analyze_deployment_status(deployment)
            
            # 추가 정보 수집
            pods_info = await self._get_deployment_pods_info(app_name, namespace)
            events_info = await self._get_deployment_events(app_name, namespace)
            
            return {
                "app_name": app_name,
                "namespace": namespace,
                "status": status["status"],
                "replicas": {
                    "desired": deployment.get("replicas", 0),
                    "ready": deployment.get("ready_replicas", 0),
                    "available": deployment.get("available_replicas", 0),
                    "updated": deployment.get("updated_replicas", 0)
                },
                "conditions": deployment.get("conditions", []),
                "pods": pods_info,
                "recent_events": events_info,
                "deployment_info": status
            }
            
        except Exception as e:
            return {
                "app_name": app_name,
                "namespace": namespace,
                "status": DeploymentStatus.UNKNOWN.value,
                "error": str(e)
            }
    
    def _analyze_deployment_status(self, deployment: Dict[str, Any]) -> Dict[str, Any]:
        """배포 상태 분석"""
        replicas = deployment.get("replicas", 0)
        ready_replicas = deployment.get("ready_replicas", 0)
        available_replicas = deployment.get("available_replicas", 0)
        updated_replicas = deployment.get("updated_replicas", 0)
        
        conditions = deployment.get("conditions", [])
        
        # 상태 결정 로직
        if replicas == 0:
            status = DeploymentStatus.UNKNOWN
            message = "레플리카가 0으로 설정되어 있습니다"
        elif ready_replicas == replicas and available_replicas == replicas:
            status = DeploymentStatus.SUCCESS
            message = "모든 레플리카가 정상 실행 중입니다"
        elif updated_replicas < replicas:
            status = DeploymentStatus.IN_PROGRESS
            message = f"배포 진행 중 ({updated_replicas}/{replicas} 업데이트 완료)"
        elif ready_replicas < replicas:
            status = DeploymentStatus.FAILED
            message = f"일부 레플리카가 준비되지 않음 ({ready_replicas}/{replicas} 준비완료)"
        else:
            status = DeploymentStatus.PENDING
            message = "배포 상태를 확인 중입니다"
        
        # 조건 기반 추가 분석
        for condition in conditions:
            if condition.get("type") == "Progressing":
                if condition.get("status") == "False":
                    status = DeploymentStatus.FAILED
                    message = condition.get("message", "배포 진행 실패")
                    break
        
        return {
            "status": status.value,
            "message": message,
            "health_score": self._calculate_deployment_health_score(deployment),
            "last_update": deployment.get("last_update_time"),
            "generation": deployment.get("generation", 0),
            "observed_generation": deployment.get("observed_generation", 0)
        }
    
    async def trigger_deployment(self, app_name: str, target_env: str) -> Dict[str, Any]:
        """배포 트리거"""
        try:
            self.logger.info("Triggering deployment",
                           app_name=app_name,
                           target_env=target_env)
            
            # GitOps 방식 배포 (Phase 2에서 ArgoCD 통합)
            if self.mcp_clients.get("argocd"):
                return await self.gitops_manager.trigger_gitops_deployment(app_name, target_env)
            
            # kubectl 기반 배포 (MVP)
            return await self._trigger_kubectl_deployment(app_name, target_env)
            
        except Exception as e:
            return {
                "status": "failed",
                "error": str(e),
                "app_name": app_name,
                "target_env": target_env
            }
    
    async def _trigger_kubectl_deployment(self, app_name: str, target_env: str) -> Dict[str, Any]:
        """kubectl을 통한 배포 실행"""
        try:
            # 배포 실행
            deploy_result = await self.mcp_clients["kom"].call_tool(
                "restart_deployment",
                {
                    "name": app_name,
                    "namespace": target_env
                }
            )
            
            if deploy_result.get("status") == "success":
                # 배포 모니터링 시작
                monitoring_task = asyncio.create_task(
                    self._monitor_deployment_progress(app_name, target_env)
                )
                
                return {
                    "status": "started",
                    "app_name": app_name,
                    "target_env": target_env,
                    "deployment_id": deploy_result.get("deployment_id"),
                    "message": "배포가 시작되었습니다",
                    "monitoring": True
                }
            else:
                return {
                    "status": "failed",
                    "error": deploy_result.get("error", "배포 시작 실패"),
                    "app_name": app_name,
                    "target_env": target_env
                }
                
        except Exception as e:
            return {
                "status": "failed",
                "error": str(e),
                "app_name": app_name,
                "target_env": target_env
            }
```

### 5.3 GitOps 관리 모듈

#### **GitOpsManager 구현**

```python
# agents/deployment_agent/src/gitops_manager.py
from typing import Dict, Any, List
import asyncio
from datetime import datetime, timedelta

class GitOpsManager:
    """GitOps 워크플로우 관리 모듈"""
    
    def __init__(self, mcp_clients: Dict[str, Any]):
        self.mcp_clients = mcp_clients
        
        # GitOps 설정
        self.gitops_config = {
            "default_branch": "main",
            "environments": {
                "dev": {"branch": "develop", "auto_sync": True},
                "staging": {"branch": "staging", "auto_sync": True},
                "prod": {"branch": "main", "auto_sync": False}
            },
            "sync_timeout": 300  # 5분
        }
    
    async def trigger_gitops_deployment(self, app_name: str, target_env: str) -> Dict[str, Any]:
        """GitOps 방식 배포 트리거 (Phase 2)"""
        try:
            if not self.mcp_clients.get("argocd"):
                return {
                    "status": "error",
                    "error": "ArgoCD MCP client not available"
                }
            
            env_config = self.gitops_config["environments"].get(target_env)
            if not env_config:
                return {
                    "status": "error",
                    "error": f"Unknown environment: {target_env}"
                }
            
            # ArgoCD 애플리케이션 동기화 트리거
            sync_result = await self.mcp_clients["argocd"].call_tool(
                "sync_application",
                {
                    "app_name": app_name,
                    "environment": target_env,
                    "branch": env_config["branch"],
                    "timeout": self.gitops_config["sync_timeout"]
                }
            )
            
            if sync_result.get("status") == "success":
                # 동기화 진행상황 모니터링
                monitoring_result = await self._monitor_argocd_sync(app_name, target_env)
                
                return {
                    "status": "success",
                    "app_name": app_name,
                    "target_env": target_env,
                    "sync_id": sync_result.get("sync_id"),
                    "branch": env_config["branch"],
                    "monitoring": monitoring_result
                }
            else:
                return {
                    "status": "failed",
                    "error": sync_result.get("error", "GitOps sync failed"),
                    "app_name": app_name,
                    "target_env": target_env
                }
                
        except Exception as e:
            return {
                "status": "failed",
                "error": str(e),
                "app_name": app_name,
                "target_env": target_env
            }
    
    async def _monitor_argocd_sync(self, app_name: str, target_env: str, 
                                  timeout: int = 300) -> Dict[str, Any]:
        """ArgoCD 동기화 진행상황 모니터링"""
        start_time = datetime.now()
        
        while (datetime.now() - start_time).total_seconds() < timeout:
            try:
                # ArgoCD 애플리케이션 상태 확인
                app_status = await self.mcp_clients["argocd"].call_tool(
                    "get_application_status",
                    {"app_name": app_name, "environment": target_env}
                )
                
                status_data = app_status.get("data", {})
                sync_status = status_data.get("sync_status")
                health_status = status_data.get("health_status")
                
                if sync_status == "Synced" and health_status == "Healthy":
                    return {
                        "status": "completed",
                        "sync_status": sync_status,
                        "health_status": health_status,
                        "duration": (datetime.now() - start_time).total_seconds()
                    }
                elif sync_status == "OutOfSync" or health_status == "Degraded":
                    return {
                        "status": "failed",
                        "sync_status": sync_status,
                        "health_status": health_status,
                        "error": "동기화 실패 또는 애플리케이션 상태 불량"
                    }
                
                # 진행 중인 경우 잠시 대기
                await asyncio.sleep(10)
                
            except Exception as e:
                self.logger.warning("ArgoCD sync monitoring error", error=str(e))
                await asyncio.sleep(10)
        
        # 타임아웃
        return {
            "status": "timeout",
            "error": f"동기화 모니터링 타임아웃 ({timeout}초)",
            "duration": timeout
        }
    
    async def get_gitops_applications(self, environment: str = None) -> Dict[str, Any]:
        """GitOps 애플리케이션 목록 조회"""
        try:
            if not self.mcp_clients.get("argocd"):
                return {"status": "error", "error": "ArgoCD not available"}
            
            apps_result = await self.mcp_clients["argocd"].call_tool(
                "list_applications",
                {"environment": environment} if environment else {}
            )
            
            applications = apps_result.get("data", [])
            
            # 애플리케이션 상태 분석
            app_summary = {
                "total": len(applications),
                "healthy": 0,
                "degraded": 0,
                "synced": 0,
                "out_of_sync": 0,
                "applications": []
            }
            
            for app in applications:
                health = app.get("health_status", "Unknown")
                sync = app.get("sync_status", "Unknown")
                
                if health == "Healthy":
                    app_summary["healthy"] += 1
                elif health == "Degraded":
                    app_summary["degraded"] += 1
                
                if sync == "Synced":
                    app_summary["synced"] += 1
                elif sync == "OutOfSync":
                    app_summary["out_of_sync"] += 1
                
                app_summary["applications"].append({
                    "name": app.get("name"),
                    "environment": app.get("environment"),
                    "health_status": health,
                    "sync_status": sync,
                    "last_sync": app.get("last_sync_time")
                })
            
            return {
                "status": "success",
                "summary": app_summary
            }
            
        except Exception as e:
            return {
                "status": "error", 
                "error": str(e)
            }
```

### 5.4 롤백 관리 모듈

#### **RollbackManager 구현**

```python
# agents/deployment_agent/src/rollback_manager.py
from typing import Dict, Any, List, Optional
import asyncio
from datetime import datetime, timedelta

class RollbackManager:
    """롤백 관리 전문 모듈"""
    
    def __init__(self, mcp_clients: Dict[str, Any]):
        self.mcp_clients = mcp_clients
        
        # 자동 롤백 조건
        self.auto_rollback_conditions = {
            "failure_threshold": 0.8,  # 80% 이상 실패 시
            "timeout_minutes": 10,     # 10분 이상 진행 안됨
            "error_rate_threshold": 0.5,  # 50% 이상 에러율
            "health_check_failures": 3  # 연속 3회 헬스체크 실패
        }
    
    async def rollback_deployment(self, app_name: str, namespace: str = "default", 
                                 target_revision: str = None) -> Dict[str, Any]:
        """배포 롤백 실행"""
        try:
            self.logger.info("Starting rollback",
                           app_name=app_name,
                           namespace=namespace,
                           target_revision=target_revision)
            
            # 롤백 가능한 버전 확인
            available_revisions = await self._get_rollback_revisions(app_name, namespace)
            
            if not available_revisions:
                return {
                    "status": "failed",
                    "error": "롤백 가능한 버전이 없습니다",
                    "app_name": app_name
                }
            
            # 타겟 리비전 결정
            if not target_revision:
                target_revision = available_revisions[0]["revision"]  # 가장 최근 안정 버전
            
            # 롤백 실행
            rollback_result = await self._execute_rollback(app_name, namespace, target_revision)
            
            if rollback_result.get("status") == "success":
                # 롤백 후 검증
                validation_result = await self._validate_rollback(app_name, namespace)
                
                return {
                    "status": "success",
                    "app_name": app_name,
                    "namespace": namespace,
                    "target_revision": target_revision,
                    "rollback_result": rollback_result,
                    "validation": validation_result,
                    "message": f"{app_name} 애플리케이션이 리비전 {target_revision}으로 롤백되었습니다"
                }
            else:
                return {
                    "status": "failed",
                    "error": rollback_result.get("error", "롤백 실행 실패"),
                    "app_name": app_name,
                    "target_revision": target_revision
                }
                
        except Exception as e:
            return {
                "status": "failed",
                "error": str(e),
                "app_name": app_name
            }
    
    async def _get_rollback_revisions(self, app_name: str, namespace: str) -> List[Dict[str, Any]]:
        """롤백 가능한 버전 목록 조회"""
        try:
            # ReplicaSet 히스토리 조회
            replicasets_result = await self.mcp_clients["kom"].call_tool(
                "get_replicasets",
                {
                    "namespace": namespace,
                    "label_selector": f"app={app_name}"
                }
            )
            
            replicasets = replicasets_result.get("data", [])
            
            # 롤백 가능한 버전들 필터링 및 정렬
            rollback_candidates = []
            for rs in replicasets:
                revision = rs.get("annotations", {}).get("deployment.kubernetes.io/revision")
                if revision and rs.get("replicas", 0) == 0:  # 현재 활성화되지 않은 버전들
                    rollback_candidates.append({
                        "revision": revision,
                        "name": rs.get("name"),
                        "creation_time": rs.get("creation_timestamp"),
                        "image": self._extract_image_from_replicaset(rs),
                        "reason": rs.get("annotations", {}).get("deployment.kubernetes.io/revision-history-limit", "")
                    })
            
            # 리비전 번호로 역순 정렬 (최신부터)
            rollback_candidates.sort(key=lambda x: int(x["revision"]), reverse=True)
            
            return rollback_candidates
            
        except Exception as e:
            self.logger.error("Failed to get rollback revisions", error=str(e))
            return []
    
    async def _execute_rollback(self, app_name: str, namespace: str, 
                               target_revision: str) -> Dict[str, Any]:
        """롤백 실행"""
        try:
            # kubectl rollout undo 명령 실행
            rollback_result = await self.mcp_clients["kom"].call_tool(
                "rollback_deployment",
                {
                    "name": app_name,
                    "namespace": namespace,
                    "revision": target_revision
                }
            )
            
            if rollback_result.get("status") == "success":
                # 롤백 진행상황 모니터링
                monitoring_task = asyncio.create_task(
                    self._monitor_rollback_progress(app_name, namespace)
                )
                
                return {
                    "status": "success",
                    "rollback_id": rollback_result.get("rollback_id"),
                    "message": "롤백이 시작되었습니다"
                }
            else:
                return {
                    "status": "failed",
                    "error": rollback_result.get("error", "롤백 명령 실행 실패")
                }
                
        except Exception as e:
            return {
                "status": "failed",
                "error": str(e)
            }
    
    async def _monitor_rollback_progress(self, app_name: str, namespace: str, 
                                       timeout: int = 300) -> Dict[str, Any]:
        """롤백 진행상황 모니터링"""
        start_time = datetime.now()
        
        while (datetime.now() - start_time).total_seconds() < timeout:
            try:
                # 배포 상태 확인
                status = await self.mcp_clients["kom"].call_tool(
                    "get_rollout_status",
                    {"name": app_name, "namespace": namespace}
                )
                
                rollout_status = status.get("data", {}).get("status")
                
                if rollout_status == "successfully rolled out":
                    return {
                        "status": "completed",
                        "duration": (datetime.now() - start_time).total_seconds()
                    }
                elif "failed" in rollout_status.lower() if rollout_status else False:
                    return {
                        "status": "failed",
                        "error": rollout_status
                    }
                
                # 진행 중인 경우 잠시 대기
                await asyncio.sleep(5)
                
            except Exception as e:
                self.logger.warning("Rollback monitoring error", error=str(e))
                await asyncio.sleep(5)
        
        # 타임아웃
        return {
            "status": "timeout",
            "error": f"롤백 모니터링 타임아웃 ({timeout}초)"
        }
    
    async def check_auto_rollback_conditions(self, app_name: str, 
                                           namespace: str = "default") -> Dict[str, Any]:
        """자동 롤백 조건 확인"""
        try:
            # 현재 배포 상태 확인
            deployment_status = await self.mcp_clients["kom"].call_tool(
                "get_deployment",
                {"name": app_name, "namespace": namespace}
            )
            
            deployment = deployment_status.get("data", {})
            if not deployment:
                return {"auto_rollback_needed": False, "reason": "배포를 찾을 수 없음"}
            
            checks = []
            
            # 1. 실패율 체크
            replicas = deployment.get("replicas", 0)
            ready_replicas = deployment.get("ready_replicas", 0)
            failure_rate = (replicas - ready_replicas) / replicas if replicas > 0 else 0
            
            if failure_rate > self.auto_rollback_conditions["failure_threshold"]:
                checks.append({
                    "condition": "high_failure_rate",
                    "triggered": True,
                    "value": failure_rate,
                    "threshold": self.auto_rollback_conditions["failure_threshold"]
                })
            
            # 2. 배포 진행 시간 체크
            conditions = deployment.get("conditions", [])
            progressing_condition = next(
                (c for c in conditions if c.get("type") == "Progressing"), None
            )
            
            if progressing_condition:
                last_update = progressing_condition.get("lastUpdateTime")
                if last_update:
                    # 간단한 시간 비교 (실제로는 ISO 8601 파싱 필요)
                    time_stuck = True  # 실제 구현에서는 시간 계산
                    
                    if time_stuck:
                        checks.append({
                            "condition": "deployment_stuck",
                            "triggered": True,
                            "reason": "배포가 오랫동안 진행되지 않음"
                        })
            
            # 3. 헬스체크 실패 체크 (Prometheus 메트릭 기반)
            try:
                health_metrics = await self.mcp_clients["prometheus"].call_tool(
                    "query",
                    {
                        "query": f'up{{job="{app_name}"}} == 0'
                    }
                )
                
                unhealthy_instances = health_metrics.get("data", {}).get("result", [])
                if len(unhealthy_instances) >= self.auto_rollback_conditions["health_check_failures"]:
                    checks.append({
                        "condition": "health_check_failures",
                        "triggered": True,
                        "unhealthy_count": len(unhealthy_instances)
                    })
                    
            except Exception as health_error:
                self.logger.warning("Health check failed", error=str(health_error))
            
            # 자동 롤백 필요 여부 결정
            triggered_conditions = [c for c in checks if c.get("triggered")]
            auto_rollback_needed = len(triggered_conditions) > 0
            
            return {
                "auto_rollback_needed": auto_rollback_needed,
                "triggered_conditions": triggered_conditions,
                "all_checks": checks,
                "recommendation": "즉시 롤백 실행 권장" if auto_rollback_needed else "정상 상태"
            }
            
        except Exception as e:
            return {
                "auto_rollback_needed": False,
                "error": str(e)
            }
    
    async def _validate_rollback(self, app_name: str, namespace: str) -> Dict[str, Any]:
        """롤백 후 검증"""
        try:
            # 1. 기본 배포 상태 확인
            deployment_check = await self.mcp_clients["kom"].call_tool(
                "get_deployment",
                {"name": app_name, "namespace": namespace}
            )
            
            deployment = deployment_check.get("data", {})
            replicas = deployment.get("replicas", 0)
            ready_replicas = deployment.get("ready_replicas", 0)
            
            deployment_healthy = ready_replicas == replicas and replicas > 0
            
            # 2. Pod 상태 확인
            pods_check = await self.mcp_clients["kom"].call_tool(
                "get_pods",
                {
                    "namespace": namespace,
                    "label_selector": f"app={app_name}"
                }
            )
            
            pods = pods_check.get("data", [])
            running_pods = [p for p in pods if p.get("status") == "Running"]
            pods_healthy = len(running_pods) == replicas
            
            # 3. 서비스 연결성 확인 (선택적)
            service_healthy = True  # 실제로는 서비스 엔드포인트 테스트
            
            validation_score = sum([
                deployment_healthy,
                pods_healthy,
                service_healthy
            ]) / 3
            
            return {
                "overall_health": validation_score >= 1.0,
                "validation_score": validation_score,
                "checks": {
                    "deployment": deployment_healthy,
                    "pods": pods_healthy,
                    "service": service_healthy
                },
                "details": {
                    "ready_replicas": f"{ready_replicas}/{replicas}",
                    "running_pods": len(running_pods),
                    "total_pods": len(pods)
                }
            }
            
        except Exception as e:
            return {
                "overall_health": False,
                "error": str(e)
            }
```

### 5.5 헬스체크 모듈

#### **HealthChecker 구현**

```python
# agents/deployment_agent/src/health_checker.py
from typing import Dict, Any, List
import asyncio
from datetime import datetime, timedelta

class HealthChecker:
    """배포 후 헬스체크 전문 모듈"""
    
    def __init__(self, mcp_clients: Dict[str, Any]):
        self.mcp_clients = mcp_clients
        
        # 헬스체크 설정
        self.health_check_config = {
            "timeout": 300,  # 5분
            "interval": 10,  # 10초 간격
            "success_threshold": 3,  # 연속 3회 성공
            "failure_threshold": 3   # 연속 3회 실패
        }
    
    async def validate_deployment(self, app_name: str, namespace: str = "default") -> Dict[str, Any]:
        """배포 검증 수행"""
        try:
            validation_tasks = [
                self._check_deployment_status(app_name, namespace),
                self._check_pod_health(app_name, namespace),
                self._check_service_connectivity(app_name, namespace),
                self._check_application_metrics(app_name, namespace)
            ]
            
            results = await asyncio.gather(*validation_tasks, return_exceptions=True)
            
            # 결과 분석
            validation_result = self._analyze_validation_results(results)
            
            return {
                "status": "success",
                "app_name": app_name,
                "namespace": namespace,
                "validation_time": datetime.now().isoformat(),
                "overall_health": validation_result["overall_health"],
                "health_score": validation_result["health_score"],
                "detailed_checks": validation_result["detailed_checks"],
                "recommendations": validation_result["recommendations"]
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "app_name": app_name,
                "namespace": namespace
            }
    
    async def _check_deployment_status(self, app_name: str, namespace: str) -> Dict[str, Any]:
        """배포 상태 확인"""
        try:
            deployment_result = await self.mcp_clients["kom"].call_tool(
                "get_deployment",
                {"name": app_name, "namespace": namespace}
            )
            
            deployment = deployment_result.get("data", {})
            if not deployment:
                return {
                    "check": "deployment_status",
                    "status": "failed",
                    "error": "배포를 찾을 수 없습니다"
                }
            
            replicas = deployment.get("replicas", 0)
            ready_replicas = deployment.get("ready_replicas", 0)
            available_replicas = deployment.get("available_replicas", 0)
            updated_replicas = deployment.get("updated_replicas", 0)
            
            # 배포 상태 점수 계산
            if replicas == 0:
                score = 0
                status = "failed"
                message = "레플리카가 0으로 설정됨"
            elif ready_replicas == replicas and available_replicas == replicas and updated_replicas == replicas:
                score = 100
                status = "passed"
                message = "모든 레플리카가 정상 상태"
            else:
                score = (ready_replicas / replicas) * 100 if replicas > 0 else 0
                status = "partial" if score > 50 else "failed"
                message = f"{ready_replicas}/{replicas} 레플리카 준비완료"
            
            return {
                "check": "deployment_status",
                "status": status,
                "score": score,
                "message": message,
                "details": {
                    "replicas": replicas,
                    "ready_replicas": ready_replicas,
                    "available_replicas": available_replicas,
                    "updated_replicas": updated_replicas
                }
            }
            
        except Exception as e:
            return {
                "check": "deployment_status",
                "status": "failed",
                "error": str(e)
            }
    
    async def _check_pod_health(self, app_name: str, namespace: str) -> Dict[str, Any]:
        """Pod 헬스 상태 확인"""
        try:
            pods_result = await self.mcp_clients["kom"].call_tool(
                "get_pods",
                {
                    "namespace": namespace,
                    "label_selector": f"app={app_name}"
                }
            )
            
            pods = pods_result.get("data", [])
            if not pods:
                return {
                    "check": "pod_health",
                    "status": "failed",
                    "error": "Pod를 찾을 수 없습니다"
                }
            
            pod_statuses = {
                "Running": 0,
                "Pending": 0,
                "Failed": 0,
                "Unknown": 0
            }
            
            unhealthy_pods = []
            
            for pod in pods:
                status = pod.get("status", "Unknown")
                pod_statuses[status] = pod_statuses.get(status, 0) + 1
                
                if status != "Running":
                    unhealthy_pods.append({
                        "name": pod.get("name"),
                        "status": status,
                        "reason": pod.get("reason", ""),
                        "message": pod.get("message", "")
                    })
            
            total_pods = len(pods)
            healthy_pods = pod_statuses["Running"]
            health_score = (healthy_pods / total_pods) * 100 if total_pods > 0 else 0
            
            if health_score == 100:
                status = "passed"
                message = "모든 Pod가 정상 실행 중"
            elif health_score >= 80:
                status = "partial"
                message = f"{healthy_pods}/{total_pods} Pod가 정상 실행 중"
            else:
                status = "failed"
                message = f"다수의 Pod에 문제 발생 ({healthy_pods}/{total_pods} 정상)"
            
            return {
                "check": "pod_health",
                "status": status,
                "score": health_score,
                "message": message,
                "details": {
                    "total_pods": total_pods,
                    "pod_statuses": pod_statuses,
                    "unhealthy_pods": unhealthy_pods[:5]  # 최대 5개만
                }
            }
            
        except Exception as e:
            return {
                "check": "pod_health",
                "status": "failed",
                "error": str(e)
            }
    
    async def _check_service_connectivity(self, app_name: str, namespace: str) -> Dict[str, Any]:
        """서비스 연결성 확인"""
        try:
            # 서비스 존재 확인
            service_result = await self.mcp_clients["kom"].call_tool(
                "get_service",
                {"name": app_name, "namespace": namespace}
            )
            
            service = service_result.get("data")
            if not service:
                return {
                    "check": "service_connectivity",
                    "status": "warning",
                    "message": "서비스가 구성되지 않음"
                }
            
            # 엔드포인트 확인
            endpoints_result = await self.mcp_clients["kom"].call_tool(
                "get_endpoints",
                {"name": app_name, "namespace": namespace}
            )
            
            endpoints = endpoints_result.get("data", {})
            ready_addresses = endpoints.get("ready_addresses", [])
            not_ready_addresses = endpoints.get("not_ready_addresses", [])
            
            if ready_addresses:
                status = "passed"
                message = f"{len(ready_addresses)}개 엔드포인트 활성화"
                score = 100
            elif not_ready_addresses:
                status = "partial"
                message = f"{len(not_ready_addresses)}개 엔드포인트 준비 중"
                score = 50
            else:
                status = "failed"
                message = "활성화된 엔드포인트 없음"
                score = 0
            
            return {
                "check": "service_connectivity",
                "status": status,
                "score": score,
                "message": message,
                "details": {
                    "service_name": service.get("name"),
                    "service_type": service.get("type"),
                    "ready_endpoints": len(ready_addresses),
                    "not_ready_endpoints": len(not_ready_addresses)
                }
            }
            
        except Exception as e:
            return {
                "check": "service_connectivity",
                "status": "failed",
                "error": str(e)
            }
    
    async def _check_application_metrics(self, app_name: str, namespace: str) -> Dict[str, Any]:
        """애플리케이션 메트릭 확인"""
        try:
            if not self.mcp_clients.get("prometheus"):
                return {
                    "check": "application_metrics",
                    "status": "skipped",
                    "message": "Prometheus 연결 없음"
                }
            
            # HTTP 요청 성공률 확인
            success_rate_query = f'rate(http_requests_total{{job="{app_name}", status!~"5.."}})/ rate(http_requests_total{{job="{app_name}"}})'
            
            success_rate_result = await self.mcp_clients["prometheus"].call_tool(
                "query",
                {"query": success_rate_query}
            )
            
            success_data = success_rate_result.get("data", {}).get("result", [])
            
            if success_data:
                success_rate = float(success_data[0].get("value", [None, "0"])[1])
                success_percentage = success_rate * 100
                
                if success_percentage >= 95:
                    status = "passed"
                    message = f"HTTP 성공률 {success_percentage:.1f}%"
                elif success_percentage >= 80:
                    status = "partial"
                    message = f"HTTP 성공률 {success_percentage:.1f}% (개선 필요)"
                else:
                    status = "failed"
                    message = f"HTTP 성공률 {success_percentage:.1f}% (문제 있음)"
                
                return {
                    "check": "application_metrics",
                    "status": status,
                    "score": success_percentage,
                    "message": message,
                    "details": {
                        "http_success_rate": success_percentage
                    }
                }
            else:
                return {
                    "check": "application_metrics",
                    "status": "warning",
                    "message": "애플리케이션 메트릭을 찾을 수 없음"
                }
                
        except Exception as e:
            return {
                "check": "application_metrics",
                "status": "failed",
                "error": str(e)
            }
    
    def _analyze_validation_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """검증 결과 분석"""
        detailed_checks = []
        total_score = 0
        passed_checks = 0
        total_checks = 0
        
        for result in results:
            if isinstance(result, Exception):
                detailed_checks.append({
                    "check": "unknown",
                    "status": "error",
                    "error": str(result)
                })
                continue
            
            detailed_checks.append(result)
            total_checks += 1
            
            if result.get("status") == "passed":
                passed_checks += 1
                
            score = result.get("score", 0)
            if score > 0:
                total_score += score
        
        overall_score = total_score / total_checks if total_checks > 0 else 0
        overall_health = overall_score >= 80 and passed_checks / total_checks >= 0.75
        
        # 권장사항 생성
        recommendations = []
        failed_checks = [c for c in detailed_checks if c.get("status") == "failed"]
        
        if failed_checks:
            recommendations.append({
                "type": "fix_failed_checks",
                "description": f"{len(failed_checks)}개의 실패한 검사 항목 해결 필요",
                "priority": "high"
            })
        
        partial_checks = [c for c in detailed_checks if c.get("status") == "partial"]
        if partial_checks:
            recommendations.append({
                "type": "improve_partial_checks", 
                "description": f"{len(partial_checks)}개 항목의 성능 개선 권장",
                "priority": "medium"
            })
        
        if overall_score < 80:
            recommendations.append({
                "type": "overall_improvement",
                "description": "전체적인 배포 상태 개선 필요",
                "priority": "high"
            })
        
        return {
            "overall_health": overall_health,
            "health_score": overall_score,
            "detailed_checks": detailed_checks,
            "summary": {
                "total_checks": total_checks,
                "passed_checks": passed_checks,
                "failed_checks": len(failed_checks),
                "partial_checks": len(partial_checks)
            },
            "recommendations": recommendations
        }
```

---

## 다음 단계

배포 에이전트의 구현을 확인했다면, 다음 문서에서 에이전트들 간의 협력과 통신 방식을 살펴보세요.

**[에이전트 통신 →](05-agent-communication.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: DevOps 엔지니어, 배포 관리자, GitOps 실무자
- **필수 배경 지식**: Kubernetes 배포, GitOps, ArgoCD, CI/CD 파이프라인
- **예상 읽기 시간**: 25분