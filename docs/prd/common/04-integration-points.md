# K8s Intelligent Operations System - 팀간 통합점 (공통)

> **모든 팀 필수 숙지 문서**  
> 팀간 종속성, 데이터 교환, 협업 지점을 정의합니다.

---

## ⚠️ **Critical Path 및 블로킹 관계**

이 문서는 **언제 작업을 중단하고 기다려야 하는지**를 명확히 정의합니다.
- **종속성 체크 필수**: 매일 오전 해당 팀 상태 확인
- **블로킹 발생 시**: 즉시 독립 작업으로 전환
- **완료 알림**: 블로킹 해제 시 즉시 대기 팀에 알림

---

## 1. 팀간 종속성 매트릭스

### 1.1 Critical Path 정의

```mermaid
graph LR
    A[TeamA: MasterOrchestrator] --> B[TeamB: SecurityAgent]
    A --> C[TeamC: DeploymentAgent]
    A1[TeamA: MCPClient] --> B1[TeamB: Kubescape MCP]
    A1 --> C1[TeamC: ArgoCD MCP]
    A2[TeamA: CLI Framework] --> B2[TeamB: Security CLI]
    A2 --> C2[TeamC: Deploy CLI]
```

### 1.2 종속성 우선순위

| 우선순위 | 컴포넌트 | 담당팀 | 블로킹 대상 | 대기 불가 기간 |
|---------|----------|--------|-------------|---------------|
| **P0 Critical** | MasterOrchestrator | TeamA | TeamB, TeamC 전체 | > 3일 위험 |
| **P1 High** | MCPClient 기반 클래스 | TeamA | 모든 MCP 서버 | > 2일 지연 |
| **P1 High** | CLI Framework | TeamA | TeamB, TeamC CLI | > 2일 지연 |
| **P2 Medium** | 개별 MCP 서버 | 각 팀 | 해당 Agent만 | > 1주 지연 |
| **P3 Low** | API 확장 | 각 팀 | 없음 | 무제한 |

---

## 2. 블로킹 상황별 대응 전략

### 2.1 TeamA → TeamB/TeamC 블로킹

#### **상황 1: MasterOrchestrator 미완성**

```markdown
# TeamB/TeamC 대응 전략
🚨 **블로킹 상태**: MasterOrchestrator 미완성

## 즉시 전환 작업 (독립 가능)
✅ MCP 서버 구현 (완전 독립)
✅ Agent 클래스 구조 설계
✅ 단위 테스트 작성
✅ CLI 명령어 기본 구조
✅ API 엔드포인트 스키마 설계
✅ 문서화 작업

## 대기 필요 작업
❌ Agent.process() 메소드 구현 
❌ MasterOrchestrator와 통합 테스트
❌ 전체 워크플로우 테스트

## 상태 체크 방법
파일: `docs/prd/teams/TeamA-Operations-Performance-PRD.md`
섹션: "🚦 MasterOrchestrator 개발 상태"
확인: 매일 오전 9시
```

#### **상황 2: MCPClient 기반 클래스 미완성**

```markdown
# 모든 팀 대응 전략
🚨 **블로킹 상태**: MCPClient 기반 클래스 미완성

## 임시 대안 (Mock 사용)
✅ Mock MCP 클라이언트로 개발 진행
✅ 인터페이스는 미리 정의된 것 사용
✅ 실제 MCP 서버 로직 구현
✅ 단위 테스트는 Mock으로 진행

## 통합 대기 작업
❌ 실제 MCP 서버와 연동 테스트
❌ 성능 테스트
❌ 에러 핸들링 테스트

## Mock 인터페이스 예시
```python
# 임시 Mock (실제 MCPClient 완성 전까지 사용)
class MockMCPClient:
    async def call_tool(self, tool: str, params: dict) -> dict:
        return {"status": "success", "data": {"mock": True}}
```

### 2.2 TeamB ↔ TeamC 독립성

```yaml
# TeamB와 TeamC는 완전 독립 작업 가능
상호 의존성: 없음
공유 리소스: 없음
독립 개발: 100% 가능
통합 지점: MasterOrchestrator에서만
```

---

## 3. 데이터 교환 인터페이스

### 3.1 MasterOrchestrator → Agent 통신

#### **표준 호출 인터페이스**
```python
# TeamA가 구현, TeamB/TeamC가 준수
class AgentInterface:
    async def process(
        self, 
        query: str, 
        context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        표준 Agent 호출 인터페이스
        
        Args:
            query: 분류된 자연어 쿼리
            context: {
                "namespace": str,
                "timeout": int,
                "user_id": str,
                "priority": "high|medium|low"
            }
            
        Returns:
            표준 응답 형식 (03-common-interfaces.md 참조)
        """
        pass
```

#### **컨텍스트 데이터 구조**
```python
# 모든 Agent가 받는 공통 컨텍스트
ContextData = {
    "namespace": str,           # K8s 네임스페이스
    "timeout": int,             # 타임아웃 (초)
    "user_id": str,             # 사용자 식별자
    "priority": str,            # high, medium, low
    "correlation_id": str,      # 요청 추적 ID
    "query_type": str,          # 쿼리 분류 결과
    "metadata": Dict[str, Any]  # 추가 메타데이터
}
```

### 3.2 Agent → MCP Server 통신

#### **표준 MCP 호출 패턴**
```python
# 모든 팀이 동일하게 사용
class StandardMCPCall:
    async def call_with_retry(
        self, 
        mcp_client: MCPClient,
        tool: str, 
        params: Dict[str, Any],
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        재시도 로직이 포함된 표준 MCP 호출
        """
        for attempt in range(max_retries):
            try:
                result = await mcp_client.call_tool(tool, params)
                if result["status"] == "success":
                    return result
                    
            except MCPError as e:
                if attempt == max_retries - 1:
                    raise
                await asyncio.sleep(2 ** attempt)  # 지수 백오프
                
        raise MCPError("Max retry attempts exceeded")
```

#### **MCP 서버별 표준 도구**

```yaml
# TeamA 담당 MCP 서버
kom-sdk-mcp:
  tools:
    - list_pods: {namespace?, label_selector?, field_selector?}
    - get_pod_metrics: {pod_name, namespace, time_range?}
    - scale_deployment: {deployment, namespace, replicas}
    - get_node_resources: {node_name?}

prometheus-mcp: # Phase 2 계획
  tools:
    - query_metrics: {query, start_time?, end_time?}
    - get_alerts: {state?, severity?}
    - query_range: {query, start, end, step}

# TeamB 담당 MCP 서버  
kubescape-mcp:
  tools:
    - scan_security: {target, frameworks?}
    - check_compliance: {framework, namespace?}
    - scan_vulnerabilities: {severity?, resource_type?}

opa-mcp:
  tools:
    - evaluate_policy: {policy, input}
    - list_policies: {namespace?}
    - validate_resource: {resource_yaml}

# TeamC 담당 MCP 서버
argocd-mcp:
  tools:
    - get_applications: {namespace?}
    - sync_application: {app_name, namespace}
    - rollback_application: {app_name, revision}

fluentbit-mcp: # Phase 3 계획
  tools:
    - query_logs: {namespace, pod?, time_range?, level?}
    - analyze_errors: {namespace, time_range?}
    - get_log_summary: {service, time_range?}
```

---

## 4. 실시간 상태 추적 시스템

### 4.1 팀별 상태 파일 구조

#### **TeamA 상태 파일 (다른 팀이 체크)**
```markdown
# docs/prd/teams/TeamA-Operations-Performance-PRD.md
## 🚦 다른 팀 블로킹 컴포넌트 상태

### MasterOrchestrator (Critical Path)
- **상태**: ✅ 완료 / 🟡 진행중 / ❌ 미시작
- **완료율**: 85%
- **예상 완료**: 2025-08-10 (금요일)
- **블로킹 해제**: TeamB, TeamC Agent 통합 가능
- **최종 업데이트**: 2025-08-08 14:30

### MCPClient 기반 클래스
- **상태**: ✅ 완료
- **블로킹 해제**: 모든 MCP 서버 구현 가능
- **사용법**: `from shared.mcp_client import MCPClient`

### CLI Framework  
- **상태**: 🟡 진행중 (70%)
- **예상 완료**: 2025-08-09 (목요일)
- **블로킹 해제**: TeamB, TeamC CLI 구현 가능
```

#### **TeamB/TeamC 상태 파일 (종속성 체크)**  
```markdown
# docs/prd/teams/TeamB-Security-Compliance-PRD.md
## 🚦 종속성 체크 현황

### TeamA MasterOrchestrator 의존성
- **체크 파일**: [TeamA PRD](TeamA-Operations-Performance-PRD.md#마스터오케스트레이터)
- **마지막 체크**: 2025-08-08 09:00
- **상태**: ❌ 대기중 → **독립 작업으로 전환**
- **대기 작업**: SecurityAgent.process() 메소드 구현
- **진행 작업**: Kubescape MCP 서버 구현 (독립)

### 독립 작업 진행률
- **Kubescape MCP 서버**: 90% 완료
- **OPA MCP 서버**: 60% 완료  
- **Security CLI 구조**: 80% 완료
- **단위 테스트**: 70% 완료
```

### 4.2 자동 알림 시스템

#### **블로킹 해제 알림**
```bash
# scripts/notify_blocking_release.sh (TeamA가 실행)
#!/bin/bash

# MasterOrchestrator 완료 시 자동 실행
echo "🎉 BLOCKING RELEASED: MasterOrchestrator completed!"
echo "TeamB, TeamC can now implement Agent.process() methods"

# Slack 알림
curl -X POST -H 'Content-type: application/json' \
  --data '{"text":"🚦 MasterOrchestrator completed! TeamB & TeamC can proceed with Agent integration."}' \
  $SLACK_WEBHOOK_URL

# GitHub Issue 생성
gh issue create \
  --title "✅ MasterOrchestrator Ready - TeamB/TeamC Integration" \
  --body "MasterOrchestrator implementation completed. Teams can now integrate their agents." \
  --assignee @teamB-lead,@teamC-lead
```

#### **종속성 체크 스크립트**
```python
# scripts/check_dependencies.py (모든 팀이 실행)
#!/usr/bin/env python3
"""팀별 종속성 상태 자동 체크"""

import re
from pathlib import Path

def check_team_dependencies(team_name: str) -> Dict[str, str]:
    """특정 팀의 종속성 상태 체크"""
    prd_file = Path(f"docs/prd/teams/{team_name}-PRD.md")
    
    dependencies = {}
    with open(prd_file) as f:
        content = f.read()
        
        # 종속성 상태 패턴 매칭
        pattern = r"### (.+) 의존성\s*- \*\*상태\*\*: (✅|🟡|❌)"
        matches = re.findall(pattern, content)
        
        for dep_name, status in matches:
            dependencies[dep_name] = status
            
    return dependencies

def main():
    team = os.getenv("TEAM_NAME")  # TeamB-Security-Compliance
    deps = check_team_dependencies(team)
    
    blocked_count = sum(1 for status in deps.values() if status == "❌")
    
    if blocked_count > 0:
        print(f"⚠️  {blocked_count} dependencies are blocking your work")
        print("💡 Focus on independent tasks listed in your PRD")
    else:
        print("✅ All dependencies satisfied - full development possible")

if __name__ == "__main__":
    main()
```

---

## 5. 통합 테스트 전략

### 5.1 단계별 통합 테스트

#### **Level 1: Agent Interface 통합**
```python
# tests/integration/test_agent_integration.py
@pytest.mark.integration
async def test_master_to_agent_communication():
    """MasterOrchestrator → Agent 통신 테스트"""
    
    # TeamA 준비 완료 후 실행
    master = MasterOrchestrator()
    
    # TeamB Agent 통합 테스트
    security_agent = SecurityAgent(mock_mcp_clients)
    master.register_agent("security", security_agent)
    
    result = await master.process("nginx 이미지 취약점 스캔해줘")
    
    assert result["status"] == "success"
    assert result["agent_type"] == "security"
```

#### **Level 2: MCP Server 통합**
```python
@pytest.mark.integration  
async def test_agent_to_mcp_communication():
    """Agent → MCP Server 통신 테스트"""
    
    # 각 팀의 MCP 서버 준비 완료 후 실행
    mcp_clients = {
        "kubescape": KubescapeMCPClient("localhost:50055"),
        "opa": OPAMCPClient("localhost:50056")
    }
    
    security_agent = SecurityAgent(mcp_clients)
    result = await security_agent.process("보안 스캔")
    
    assert "vulnerabilities" in result["results"]["data"]
```

#### **Level 3: End-to-End 통합**
```python
@pytest.mark.e2e
async def test_full_system_integration():
    """전체 시스템 통합 테스트"""
    
    # 모든 팀 완료 후 실행
    cli = CLIInterface()
    result = await cli.process_query("프로덕션에서 보안 위험 높은 Pod 찾아서 배포 롤백까지")
    
    # TeamA: 쿼리 분류
    # TeamB: 보안 스캔  
    # TeamC: 배포 롤백
    assert "security" in result["analysis"]
    assert "deployment" in result["actions"]
```

### 5.2 통합 테스트 일정

```yaml
# 통합 테스트 실행 시점
Week 1-2: 독립 개발
  - 각 팀 단위 테스트만 실행
  - Mock 기반 Agent 테스트

Week 3: Level 1 통합  
  - TeamA MasterOrchestrator 완료 후
  - Agent Interface 통합 테스트

Week 4: Level 2 통합
  - 각 팀 MCP 서버 완료 후
  - MCP 통신 통합 테스트  

Week 5: Level 3 E2E
  - 모든 컴포넌트 완료 후
  - 전체 시나리오 테스트
```

---

## 6. 데이터 일관성 보장

### 6.1 공통 데이터 모델

#### **Pod 정보 표준**
```python
# shared/models.py (TeamA 정의, 모든 팀 사용)
from pydantic import BaseModel
from typing import Optional, Dict, List

class PodInfo(BaseModel):
    """모든 팀이 사용하는 표준 Pod 정보"""
    name: str
    namespace: str
    status: str
    node: str
    cpu_usage: Optional[float] = None      # TeamA가 채움
    memory_usage: Optional[float] = None   # TeamA가 채움  
    security_scan: Optional[Dict] = None   # TeamB가 채움
    last_deployment: Optional[str] = None  # TeamC가 채움
    
class ClusterResource(BaseModel):
    """클러스터 리소스 표준 모델"""
    type: str  # "pod", "deployment", "service"
    name: str
    namespace: str
    labels: Dict[str, str]
    annotations: Dict[str, str]
    metadata: Dict[str, Any]
```

#### **쿼리 분류 표준**
```python
# shared/query_types.py (TeamA 정의, 모든 팀 참조)
from enum import Enum

class QueryDomain(Enum):
    OPERATIONS = "operations"      # TeamA 담당
    SECURITY = "security"          # TeamB 담당  
    DEPLOYMENT = "deployment"      # TeamC 담당
    MIXED = "mixed"               # 여러 팀 협업

class QueryIntent(Enum):
    ANALYZE = "analyze"           # 분석 요청
    SCAN = "scan"                # 스캔 요청
    OPTIMIZE = "optimize"        # 최적화 요청
    DEPLOY = "deploy"            # 배포 요청
    TROUBLESHOOT = "troubleshoot" # 문제 해결
```

### 6.2 데이터 동기화 메커니즘

```python
# shared/data_sync.py (TeamA 구현, 모든 팀 사용)
class DataSynchronizer:
    """팀간 데이터 동기화"""
    
    async def sync_pod_data(self, pod_info: PodInfo) -> PodInfo:
        """Pod 정보를 모든 관련 팀에서 동기화"""
        
        # TeamA: 성능 데이터 추가
        if hasattr(self, 'ops_agent'):
            performance_data = await self.ops_agent.get_pod_metrics(pod_info.name)
            pod_info.cpu_usage = performance_data.get('cpu')
            pod_info.memory_usage = performance_data.get('memory')
            
        # TeamB: 보안 데이터 추가
        if hasattr(self, 'security_agent'):
            security_data = await self.security_agent.scan_pod(pod_info.name)
            pod_info.security_scan = security_data
            
        # TeamC: 배포 정보 추가  
        if hasattr(self, 'deployment_agent'):
            deploy_data = await self.deployment_agent.get_deployment_info(pod_info.name)
            pod_info.last_deployment = deploy_data.get('last_update')
            
        return pod_info
```

---

## 7. 에러 전파 및 복구

### 7.1 에러 전파 체인

```python
# 에러 전파 우선순위
class ErrorPropagation:
    """팀간 에러 전파 규칙"""
    
    CRITICAL_ERRORS = [
        "mcp_server_down",      # MCP 서버 다운
        "k8s_cluster_unreachable",  # 클러스터 접근 불가
        "auth_failure"          # 인증 실패
    ]
    
    RECOVERABLE_ERRORS = [
        "timeout",              # 타임아웃
        "partial_data",         # 부분 데이터
        "rate_limit"           # 속도 제한
    ]
    
    async def handle_error(self, error: Exception, context: Dict) -> Dict:
        """에러 처리 및 복구 전략"""
        
        if self._is_critical_error(error):
            # 즉시 전체 시스템 알림
            await self._notify_all_teams(error, context)
            return {"status": "error", "recovery": "manual_intervention"}
            
        elif self._is_recoverable_error(error):
            # 자동 복구 시도
            recovery_result = await self._attempt_recovery(error, context)
            return {"status": "partial", "recovery": recovery_result}
            
        else:
            # 로그만 기록
            logger.error("Minor error occurred", error=str(error), context=context)
            return {"status": "success", "recovery": "none_needed"}
```

### 7.2 복구 시나리오

```yaml
# 팀별 복구 전략
TeamA MCP 서버 다운:
  영향: TeamB, TeamC도 기본 K8s 정보 접근 불가
  복구: 
    - TeamA: 백업 MCP 서버 활성화
    - TeamB/TeamC: 캐시된 데이터로 임시 대응
  
TeamB 보안 MCP 다운:
  영향: 보안 관련 쿼리만 실패
  복구:
    - TeamB: Kubescape 직접 호출로 대안
    - 다른 팀: 영향 없음
    
TeamC 배포 MCP 다운:  
  영향: 배포 관련 쿼리만 실패
  복구:
    - TeamC: ArgoCD API 직접 호출
    - 다른 팀: 영향 없음
```

---

## 📋 **팀별 통합점 체크리스트**

### **TeamA (Critical Path 담당)**
- [ ] MasterOrchestrator 인터페이스 완성 및 다른 팀 알림
- [ ] MCPClient 기반 클래스 구현 및 문서화
- [ ] CLI Framework 기본 구조 제공
- [ ] 공통 데이터 모델 정의 및 배포
- [ ] 에러 처리 프레임워크 구현

### **TeamB (Security Domain)**  
- [ ] TeamA 종속성 상태 매일 체크
- [ ] 블로킹 시 독립 작업으로 즉시 전환
- [ ] SecurityAgent가 표준 인터페이스 준수
- [ ] Kubescape, OPA MCP 서버 독립 구현
- [ ] TeamA 알림 시 즉시 통합 테스트

### **TeamC (Deployment Domain)**
- [ ] TeamA 종속성 상태 매일 체크  
- [ ] 블로킹 시 독립 작업으로 즉시 전환
- [ ] DeploymentAgent가 표준 인터페이스 준수
- [ ] ArgoCD, Fluentbit MCP 서버 독립 구현
- [ ] TeamA 알림 시 즉시 통합 테스트

---

## 📖 **세부 구현 가이드 (팀간 통합 기반)**

### **🤝 Agent 간 통신 및 협력 패턴**
> **📖 Agent 통신**: [에이전트 간 통신](../../k8s-agents-series/agents/05-agent-communication.md) - Agent 간 데이터 교환, 동기화, 협력 패턴 상세 구현
> **📖 MasterOrchestrator**: [마스터 오케스트레이터](../../k8s-agents-series/agents/01-master-orchestrator.md) - 쿼리 분류, Agent 라우팅, 중앙 집중식 조정
> **📖 멀티 에이전트 협력**: [에이전트 협력 시나리오](../../k8s-agents-series/scenarios/05-multi-agent-coordination.md) - 실제 팀간 협력 워크플로우, 복합 시나리오

### **🔌 MCP 통합 및 표준화**
> **📖 MCP 패턴**: [MCP 표준 패턴](../../k8s-agents-series/mcp-integration/06-mcp-patterns.md) - MCP 서버 간 통신, 에러 처리, 재시도 로직 표준
> **📖 kom-sdk MCP**: [kom-sdk 통합](../../k8s-agents-series/mcp-integration/01-kom-sdk-integration.md) - TeamA 핵심 MCP 서버, 다른 팀과의 데이터 공유
> **📖 Prometheus MCP**: [Prometheus 통합 (Phase 2)](../../k8s-agents-series/mcp-integration/02-prometheus-integration.md) - 성능 메트릭 공유, 팀간 모니터링 데이터 (Phase 2 계획)
> **📖 Kubescape MCP**: [Kubescape 통합](../../k8s-agents-series/mcp-integration/03-kubescape-integration.md) - TeamB 포괄적 보안 MCP 서버, 다중 프레임워크 컴플라이언스 데이터 공유
> **📖 FluentBit MCP**: [FluentBit 통합 (Phase 3)](../../k8s-agents-series/mcp-integration/04-fluentbit-integration.md) - TeamC 로그 MCP 서버, 로그 데이터 공유 (Phase 3 계획)

### **🏗️ 시스템 아키텍처 및 통합점**
> **📖 시스템 개요**: [시스템 아키텍처](../../k8s-agents-series/architecture/01-system-overview.md) - 전체 시스템 통합 아키텍처, 컴포넌트 관계
> **📖 핵심 컴포넌트**: [컴포넌트 설계](../../k8s-agents-series/architecture/02-core-components.md) - BaseAgent 패턴, 공통 인터페이스, 통합점 설계
> **📖 배포 아키텍처**: [배포 설계](../../k8s-agents-series/architecture/04-deployment-architecture.md) - 팀별 배포 전략, 서비스 메시, 네트워킹

### **🧪 통합 테스트 및 검증**
> **📖 테스트 전략**: [테스트 자동화](../../k8s-agents-series/development/02-testing-strategy.md) - 통합 테스트, Mock 전략, 팀간 테스트 협력
> **📖 디버깅 가이드**: [디버깅 전략](../../k8s-agents-series/development/04-debugging-guide.md) - 팀간 통합 이슈 디버깅, 에러 추적, 분산 시스템 디버깅
> **📖 배포 가이드**: [CI/CD 통합](../../k8s-agents-series/development/03-deployment-guide.md) - 팀별 독립 배포, 통합 배포 파이프라인

### **📊 모니터링 및 관찰성**
> **📖 모니터링 설정**: [모니터링 시스템](../../k8s-agents-series/operations/01-monitoring-setup.md) - 팀간 메트릭 공유, 통합 대시보드, 의존성 모니터링
> **📖 로깅 시스템**: [중앙화 로깅](../../k8s-agents-series/operations/02-logging-system.md) - 팀간 로그 통합, 상관관계 분석, 추적
> **📖 알림 시스템**: [알림 자동화](../../k8s-agents-series/operations/03-alerting-system.md) - 팀간 알림 전파, 블로킹 해제 통지
> **📖 성능 메트릭**: [성능 측정](../../k8s-agents-series/operations/04-performance-metrics.md) - 통합 성능 지표, 팀별 SLA 측정
> **📖 운영 절차**: [운영 표준화](../../k8s-agents-series/operations/05-operational-procedures.md) - 팀간 협력 절차, 장애 대응, 에스컬레이션

### **💡 실제 통합 시나리오**
> **📖 성능 분석**: [성능 분석 시나리오](../../k8s-agents-series/scenarios/01-performance-analysis.md) - TeamA OpsAgent 중심 워크플로우
> **📖 비용 최적화**: [비용 최적화 시나리오](../../k8s-agents-series/scenarios/02-cost-optimization.md) - TeamA 주도, 다른 팀 데이터 활용
> **📖 보안 스캔**: [보안 스캔 시나리오](../../k8s-agents-series/scenarios/03-security-scanning.md) - TeamB SecurityAgent 중심 워크플로우
> **📖 배포 문제 해결**: [배포 트러블슈팅](../../k8s-agents-series/scenarios/04-deployment-troubleshooting.md) - TeamC DeploymentAgent 중심 워크플로우

### **🔧 개발 환경 및 협력 도구**
> **📖 환경 설정**: [개발 환경 구축](../../k8s-agents-series/development/01-environment-setup.md) - 팀별 독립 개발환경, 통합 환경 구성
> **📖 기술 스택**: [기술 스택 아키텍처](../../k8s-agents-series/architecture/03-technology-stack.md) - 공통 기술 스택, 팀별 특화 도구

---

## 📚 **관련 문서**

- [시스템 아키텍처](01-system-architecture.md) - 전체 컴포넌트 관계
- [공통 인터페이스](03-common-interfaces.md) - Agent, API 표준 인터페이스
- [배포 인프라](05-deployment-infrastructure.md) - 공통 배포 및 모니터링
- [품질 기준](06-testing-quality-standards.md) - 통합 테스트 전략

---

**문서 상태**: v1.0 | **최종 수정**: 2025-08-03 | **실시간 업데이트**: 매일 오전