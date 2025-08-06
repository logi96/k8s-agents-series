# Migration Guide: K8s 지능형 운영 시스템 → 범용 에이전트 기반 자동화 시스템

이 가이드는 기존 K8s 지능형 운영 시스템을 새로운 도메인의 에이전트 기반 자동화 시스템으로 마이그레이션하는 방법을 설명합니다.

## 📋 마이그레이션 개요

### 마이그레이션 범위
- **원본 시스템**: K8s 지능형 운영 시스템 (Kubernetes 특화)
- **목표 시스템**: 범용 에이전트 기반 자동화 시스템 (다양한 도메인 적용 가능)
- **재사용 요소**: 아키텍처 패턴, 핵심 컴포넌트, 인터페이스 설계

### 마이그레이션 전략
1. **점진적 마이그레이션**: 단계별로 진행하여 위험 최소화
2. **패턴 재사용**: 검증된 아키텍처 패턴 활용
3. **도메인 중립화**: K8s 특화 기능을 범용적으로 변환
4. **확장성 확보**: 새로운 도메인 추가 용이성

## 🎯 마이그레이션 단계별 가이드

### 1단계: 현재 시스템 분석 및 평가

#### 📊 분석 체크리스트
```bash
# 현재 K8s 시스템의 구성 요소 파악
□ OptimizationExecutor 사용 현황
□ MasterOrchestrator 설정 및 에이전트 목록
□ MCP 도구 통합 현황
□ 데이터 모델 및 워크플로우
□ 사용자 인터페이스 (CLI, Slack 등)
□ 성능 메트릭 및 모니터링 설정
```

#### 🔍 의존성 매핑
```python
# 기존 K8s 의존성 → 범용 의존성 매핑
OLD_DEPENDENCIES = {
    "kubernetes": "shell/http tools",
    "kubectl": "generic CLI tools", 
    "prometheus": "monitoring interfaces",
    "slack-sdk": "notification interfaces",
    "rich": "CLI presentation layer"
}
```

### 2단계: 핵심 컴포넌트 마이그레이션

#### 🔄 OptimizationExecutor → ExecutionEngine

**기존 코드 패턴:**
```python
# K8s OptimizationExecutor
class OptimizationExecutor:
    def execute_optimization(self, optimization_plan: OptimizationPlan):
        # K8s 특화 실행 로직
        kubectl_commands = optimization_plan.kubectl_commands
        for cmd in kubectl_commands:
            subprocess.run(f"kubectl {cmd}")
```

**마이그레이션된 코드:**
```python
# 범용 ExecutionEngine  
from sample.core.execution_engine import ExecutionEngine
from sample.core.data_models import Recommendation

class DomainExecutionEngine(ExecutionEngine):
    def __init__(self):
        super().__init__()
        # 도메인별 도구 추가
        self.add_tool_executor("kubectl", self._execute_kubectl)
        self.add_tool_executor("docker", self._execute_docker)
    
    async def _execute_kubectl(self, command, context):
        # kubectl 명령어 실행 로직
        return await self._execute_shell_command(f"kubectl {command}", context)
```

#### 🎭 MasterOrchestrator → AgentOrchestrator

**마이그레이션 매핑:**
```python
# 기존 K8s 에이전트들을 범용 에이전트로 변환
K8S_TO_GENERIC_MAPPING = {
    "CostOptimizationAgent": "ResourceOptimizationAgent",
    "ServerlessAgent": "ComputeOptimizationAgent", 
    "KubernetesExpertAgent": "InfrastructureExpertAgent",
    "MonitoringAgent": "SystemMonitoringAgent"
}
```

**변환 예시:**
```python
# 기존 K8s CostOptimizationAgent
class CostOptimizationAgent:
    def analyze_k8s_costs(self, cluster_data):
        # Kubernetes 특화 비용 분석
        pass

# 새로운 범용 ResourceOptimizationAgent  
from sample.core.orchestrator import BaseAgent

class ResourceOptimizationAgent(BaseAgent):
    def __init__(self):
        super().__init__("resource_optimizer", [TaskType.OPTIMIZATION])
    
    async def process(self, query: str, context: dict = None):
        # 범용 리소스 최적화 로직
        if "kubernetes" in query.lower():
            return await self._optimize_k8s_resources()
        elif "docker" in query.lower():
            return await self._optimize_docker_resources()
        # 다른 플랫폼 지원...
```

### 3단계: 데이터 모델 변환

#### 📋 K8s 모델 → 범용 모델

**변환 테이블:**
| K8s 모델 | 범용 모델 | 변경사항 |
|----------|-----------|----------|
| `OptimizationPlan` | `ExecutionPlan` | kubectl_commands → commands |
| `KubernetesResource` | `CloudResource` | k8s 특화 필드 제거 |
| `ClusterMetrics` | `SystemMetrics` | 일반적인 메트릭으로 확장 |
| `PodRecommendation` | `Recommendation` | 범용 권장사항 구조 |

**변환 스크립트 예시:**
```python
def migrate_optimization_plan(k8s_plan):
    """K8s OptimizationPlan을 범용 ExecutionPlan으로 변환"""
    from sample.core.data_models import ExecutionPlan, ExecutionStep
    
    steps = []
    for i, kubectl_cmd in enumerate(k8s_plan.kubectl_commands):
        step = ExecutionStep(
            id=f"k8s_step_{i+1}",
            description=f"Execute kubectl command: {kubectl_cmd}",
            command=f"kubectl {kubectl_cmd}",
            expected_outcome="Command executed successfully",
            validation="kubectl get pods --no-headers | wc -l"
        )
        steps.append(step)
    
    return ExecutionPlan(
        id=f"migrated_{k8s_plan.id}",
        name=k8s_plan.name,
        description=k8s_plan.description,
        task_type=TaskType.OPTIMIZATION,
        steps=steps
    )
```

### 4단계: 인터페이스 마이그레이션

#### 🖥️ CLI 인터페이스 변환

**기존 K8s CLI:**
```python
# 기존 Rich 기반 K8s CLI
@click.command()
@click.option('--cluster', help='Kubernetes cluster name')
def optimize_cluster(cluster):
    # K8s 특화 CLI 로직
    pass
```

**새로운 범용 CLI:**
```python
# sample 패턴 사용
from sample.interfaces.cli_patterns import create_cli_interface

async def setup_domain_cli():
    orchestrator = AgentOrchestrator()
    execution_engine = ExecutionEngine()
    
    # 도메인별 에이전트 등록
    orchestrator.register_agent(K8sExpertAgent())  # K8s 지원 유지
    orchestrator.register_agent(DockerAgent())     # Docker 지원 추가
    orchestrator.register_agent(AWSAgent())        # AWS 지원 추가
    
    # 범용 CLI 생성
    cli = create_cli_interface("rich", orchestrator, execution_engine)
    await cli.start()
```

#### 🔌 도구 통합 변환

**기존 MCP 통합:**
```python
# K8s 특화 MCP 도구들
mcp_tools = ["kubectl", "helm", "prometheus", "grafana"]
```

**새로운 범용 도구 통합:**
```python
from sample.interfaces.tool_integration import create_default_tool_registry

def setup_domain_tools():
    registry = create_default_tool_registry()
    
    # K8s 도구 유지
    k8s_config = ToolConfig("kubectl", "k8s", timeout=300)
    registry.register_tool(KubectlTool(k8s_config))
    
    # 새로운 도메인 도구 추가
    docker_config = ToolConfig("docker", "container", timeout=180)
    registry.register_tool(DockerTool(docker_config))
    
    return registry
```

### 5단계: 도메인별 커스터마이징

#### 🎨 TaskType 확장

```python
# 기존 K8s TaskType (제한적)
class K8sTaskType(Enum):
    COST_OPTIMIZATION = "cost_optimization"
    SERVERLESS_MIGRATION = "serverless_migration"
    MONITORING_SETUP = "monitoring_setup"

# 새로운 확장 가능한 TaskType
from sample.core.data_models import TaskType

class ExtendedTaskType(TaskType):
    # 기존 TaskType 상속
    # K8s 관련 유지
    K8S_OPTIMIZATION = "k8s_optimization"
    SERVERLESS_MIGRATION = "serverless_migration"
    # 새로운 도메인 추가
    DATABASE_OPTIMIZATION = "database_optimization"
    WEB_SERVICE_MANAGEMENT = "web_service_management"
    SECURITY_AUDIT = "security_audit"
```

#### 🔧 도메인별 에이전트 구현

```python
# K8s 도메인 에이전트 (기존 기능 유지)
class K8sOptimizationAgent(BaseAgent):
    def __init__(self):
        super().__init__("k8s_optimizer", [ExtendedTaskType.K8S_OPTIMIZATION])
    
    async def process(self, query: str, context: dict = None):
        # 기존 K8s 최적화 로직 유지
        pass

# 새로운 도메인 에이전트
class DatabaseOptimizationAgent(BaseAgent):
    def __init__(self):
        super().__init__("db_optimizer", [ExtendedTaskType.DATABASE_OPTIMIZATION])
    
    async def process(self, query: str, context: dict = None):
        # 새로운 데이터베이스 최적화 로직
        pass
```

### 6단계: 데이터 마이그레이션

#### 📊 기존 데이터 변환

**설정 파일 마이그레이션:**
```python
def migrate_k8s_config():
    """K8s 설정을 범용 설정으로 변환"""
    
    # 기존 K8s 설정 읽기
    with open('k8s_config.yaml') as f:
        k8s_config = yaml.safe_load(f)
    
    # 범용 설정으로 변환
    generic_config = {
        "agents": [],
        "tools": [],
        "orchestrator": {
            "max_concurrent_agents": k8s_config.get("max_agents", 5),
            "default_timeout": k8s_config.get("timeout", 300)
        }
    }
    
    # K8s 에이전트 설정 변환
    for k8s_agent in k8s_config.get("agents", []):
        generic_agent = {
            "name": k8s_agent["name"],
            "type": map_k8s_to_generic_type(k8s_agent["type"]),
            "capabilities": k8s_agent.get("capabilities", []),
            "config": k8s_agent.get("config", {})
        }
        generic_config["agents"].append(generic_agent)
    
    # 새로운 설정 저장
    with open('generic_config.yaml', 'w') as f:
        yaml.safe_dump(generic_config, f)

def map_k8s_to_generic_type(k8s_type):
    """K8s 에이전트 타입을 범용 타입으로 매핑"""
    mapping = {
        "cost_optimizer": "resource_optimizer",
        "serverless_advisor": "compute_optimizer",
        "k8s_expert": "infrastructure_expert"
    }
    return mapping.get(k8s_type, k8s_type)
```

**히스토리 데이터 마이그레이션:**
```python
def migrate_execution_history():
    """실행 이력을 새로운 형식으로 변환"""
    
    # 기존 K8s 실행 이력
    k8s_history = load_k8s_execution_history()
    
    migrated_history = []
    for k8s_execution in k8s_history:
        # ExecutionContext로 변환
        migrated_execution = {
            "plan_id": k8s_execution["optimization_id"],
            "plan_name": k8s_execution["optimization_name"],
            "task_type": "optimization",
            "status": k8s_execution["status"],
            "start_time": k8s_execution["start_time"],
            "end_time": k8s_execution["end_time"],
            "steps": convert_k8s_steps(k8s_execution["kubectl_commands"]),
            "results": k8s_execution["results"]
        }
        migrated_history.append(migrated_execution)
    
    save_generic_execution_history(migrated_history)
```

### 7단계: 테스트 및 검증

#### 🧪 마이그레이션 검증 테스트

```python
import asyncio
import pytest
from sample.core.orchestrator import AgentOrchestrator
from sample.core.execution_engine import ExecutionEngine

class TestMigration:
    """마이그레이션 검증 테스트"""
    
    @pytest.fixture
    async def migrated_system(self):
        """마이그레이션된 시스템 설정"""
        orchestrator = AgentOrchestrator()
        execution_engine = ExecutionEngine()
        
        # 마이그레이션된 에이전트들 등록
        orchestrator.register_agent(MigratedK8sAgent())
        orchestrator.register_agent(NewDomainAgent())
        
        return orchestrator, execution_engine
    
    @pytest.mark.asyncio
    async def test_k8s_functionality_preserved(self, migrated_system):
        """기존 K8s 기능이 보존되는지 테스트"""
        orchestrator, _ = migrated_system
        
        # 기존 K8s 쿼리 테스트
        result = await orchestrator.process("Kubernetes 클러스터 비용을 최적화해줘")
        
        assert result["status"] == "success"
        assert any("k8s" in agent.lower() for agent in result["involved_agents"])
        assert "optimization" in result["response"].lower()
    
    @pytest.mark.asyncio
    async def test_new_domain_functionality(self, migrated_system):
        """새로운 도메인 기능이 동작하는지 테스트"""
        orchestrator, _ = migrated_system
        
        # 새로운 도메인 쿼리 테스트  
        result = await orchestrator.process("데이터베이스 성능을 최적화해줘")
        
        assert result["status"] == "success"
        assert len(result["involved_agents"]) > 0
    
    @pytest.mark.asyncio
    async def test_execution_engine_compatibility(self, migrated_system):
        """실행 엔진 호환성 테스트"""
        _, execution_engine = migrated_system
        
        # 기존 K8s 스타일 권장사항 테스트
        k8s_recommendation = create_k8s_style_recommendation()
        plan = await execution_engine.create_execution_plan([k8s_recommendation])
        
        assert len(plan.steps) > 0
        assert all("kubectl" in step.command for step in plan.steps)
    
    def test_data_migration_integrity(self):
        """데이터 마이그레이션 무결성 테스트"""
        # 마이그레이션 전후 데이터 비교
        original_count = count_k8s_executions()
        migrated_count = count_migrated_executions()
        
        assert migrated_count == original_count
        
        # 주요 필드 보존 확인
        original_ids = get_k8s_execution_ids()
        migrated_ids = get_migrated_execution_ids()
        
        assert set(original_ids) == set(migrated_ids)

def create_k8s_style_recommendation():
    """K8s 스타일 권장사항 생성 (호환성 테스트용)"""
    from sample.core.data_models import Recommendation
    
    return Recommendation(
        title="Kubernetes 리소스 최적화",
        description="Pod 리소스 할당 최적화",
        commands=[
            "get pods -o wide",
            "describe node",
            "apply -f optimized-deployment.yaml"
        ],
        category="k8s_optimization"
    )
```

#### 📋 성능 비교 테스트

```python
def performance_comparison_test():
    """마이그레이션 전후 성능 비교"""
    
    # 기존 K8s 시스템 성능 측정
    k8s_performance = benchmark_k8s_system()
    
    # 마이그레이션된 시스템 성능 측정  
    migrated_performance = benchmark_migrated_system()
    
    # 성능 비교 리포트
    comparison = {
        "response_time": {
            "k8s": k8s_performance["avg_response_time"],
            "migrated": migrated_performance["avg_response_time"],
            "improvement": calculate_improvement(
                k8s_performance["avg_response_time"],
                migrated_performance["avg_response_time"]
            )
        },
        "memory_usage": {
            "k8s": k8s_performance["memory_usage"],
            "migrated": migrated_performance["memory_usage"]
        },
        "throughput": {
            "k8s": k8s_performance["requests_per_second"],
            "migrated": migrated_performance["requests_per_second"]
        }
    }
    
    return comparison
```

### 8단계: 배포 및 운영 전환

#### 🚀 점진적 배포 전략

```bash
# 1. 병렬 운영 단계 (2주)
# 기존 K8s 시스템과 새 시스템 동시 운영
./deploy_migrated_system.sh --mode=parallel

# 2. 트래픽 분할 단계 (2주)  
# 10% → 50% → 90% 순차적 트래픽 이전
./switch_traffic.sh --ratio=10
./switch_traffic.sh --ratio=50  
./switch_traffic.sh --ratio=90

# 3. 완전 전환 단계
./switch_traffic.sh --ratio=100
./decommission_k8s_system.sh
```

#### 📊 모니터링 설정

```python
def setup_migration_monitoring():
    """마이그레이션 모니터링 설정"""
    
    # 핵심 메트릭 모니터링
    metrics_to_monitor = [
        "system_response_time",
        "agent_success_rate", 
        "execution_completion_rate",
        "error_rate",
        "resource_utilization"
    ]
    
    # 알림 설정
    alerts = [
        {
            "metric": "error_rate",
            "threshold": "5%",
            "action": "immediate_notification"
        },
        {
            "metric": "response_time", 
            "threshold": "5s",
            "action": "performance_alert"
        }
    ]
    
    return metrics_to_monitor, alerts
```

## 🔧 도메인별 마이그레이션 가이드

### 웹 서비스 관리 도메인

```python
# K8s → 웹 서비스 마이그레이션 예시
class WebServiceMigration:
    def migrate_k8s_to_web_service(self):
        """K8s 기능을 웹 서비스 관리로 확장"""
        
        # K8s Ingress → 로드 밸런서 관리
        # K8s Service → 웹 서비스 설정  
        # K8s HPA → 웹 서버 오토스케일링
        # K8s Monitoring → 웹 성능 모니터링
        
        mapping = {
            "k8s_ingress_optimization": "load_balancer_optimization",
            "k8s_service_scaling": "web_service_scaling",
            "k8s_resource_monitoring": "web_performance_monitoring"
        }
        
        return mapping
```

### 데이터베이스 관리 도메인

```python
class DatabaseMigration:
    def migrate_k8s_to_database(self):
        """K8s 패턴을 데이터베이스 관리로 적용"""
        
        # K8s StatefulSet → 데이터베이스 클러스터 관리
        # K8s PV/PVC → 데이터베이스 스토리지 관리
        # K8s Backup → 데이터베이스 백업 관리
        
        mapping = {
            "k8s_stateful_optimization": "database_cluster_optimization",
            "k8s_storage_management": "database_storage_optimization",
            "k8s_backup_strategy": "database_backup_strategy"
        }
        
        return mapping
```

## 📈 마이그레이션 성공 메트릭

### 성공 기준
- **기능 보존률**: 기존 K8s 기능 100% 보존
- **성능 유지**: 응답 시간 기존 대비 +10% 이내
- **확장성**: 새 도메인 3개 이상 성공적 추가
- **안정성**: 30일간 99.9% 가용성 유지
- **사용자 만족도**: 기존 사용자 90% 이상 만족

### 측정 방법
```python
def measure_migration_success():
    """마이그레이션 성공도 측정"""
    
    metrics = {
        "functionality_preservation": measure_k8s_feature_coverage(),
        "performance_impact": measure_performance_delta(),
        "extensibility": count_new_domains_added(), 
        "stability": measure_system_uptime(),
        "user_satisfaction": conduct_user_survey()
    }
    
    success_score = calculate_weighted_score(metrics)
    return success_score, metrics
```

## 🚨 주의사항 및 위험 관리

### 마이그레이션 위험요소
1. **데이터 손실**: 실행 이력, 설정 정보 손실 위험
2. **성능 저하**: 새로운 아키텍처로 인한 일시적 성능 저하
3. **기능 누락**: K8s 특화 기능의 불완전한 이전
4. **사용자 혼란**: 인터페이스 변경으로 인한 사용성 저하

### 위험 완화 방안
```python
# 위험 완화 체크리스트
RISK_MITIGATION_CHECKLIST = [
    "✅ 전체 시스템 백업 완료",
    "✅ 롤백 계획 수립",
    "✅ 병렬 운영 기간 확보", 
    "✅ 사용자 교육 자료 준비",
    "✅ 24/7 모니터링 체계 구축",
    "✅ 긴급 대응 팀 구성"
]
```

## 🎯 마이그레이션 완료 후 확장 전략

### 새로운 도메인 추가 로드맵
1. **1개월 후**: 웹 서비스 관리 도메인 완전 구현
2. **3개월 후**: 데이터베이스 관리 도메인 추가
3. **6개월 후**: 보안 감사 및 컴플라이언스 도메인 추가
4. **12개월 후**: AI/ML 모델 관리 도메인 추가

### 지속적인 개선 계획
```python
def continuous_improvement_plan():
    """지속적인 개선 계획"""
    
    improvement_areas = [
        {
            "area": "성능 최적화",
            "target": "응답 시간 50% 단축",
            "timeline": "3개월"
        },
        {
            "area": "AI 기능 강화",
            "target": "자연어 이해도 90% 향상",
            "timeline": "6개월"
        },
        {
            "area": "멀티 클라우드 지원",
            "target": "AWS, Azure, GCP 완전 지원",
            "timeline": "9개월"
        }
    ]
    
    return improvement_areas
```

이 마이그레이션 가이드를 따라 진행하면 기존 K8s 지능형 운영 시스템의 가치를 보존하면서도 다양한 도메인으로 확장 가능한 범용 에이전트 기반 자동화 시스템을 구축할 수 있습니다.

---

**💡 추가 지원이 필요한 경우:**
- 상세한 코드 예제: `/sample/examples/` 참조
- 아키텍처 설명: `/sample/docs/architecture.md` 참조  
- 실제 구현 가이드: `/sample/README.md` 참조