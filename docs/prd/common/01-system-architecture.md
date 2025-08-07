# K8s Intelligent Operations System - 시스템 아키텍처 (공통)

> **모든 팀 필수 숙지 문서**  
> 전체 시스템 구조와 컴포넌트 관계를 정의합니다.

---

## ⚠️ **모든 팀 준수 사항**

이 문서는 **K8s 지능형 운영 시스템의 핵심 아키텍처**를 정의합니다.
- **TeamA**: MasterOrchestrator와 OpsAgent 구현 시 반드시 준수
- **TeamB**: SecurityAgent 구현 시 이 아키텍처에 맞춰 통합
- **TeamC**: DeploymentAgent 구현 시 동일한 패턴 적용

**절대 변경 금지**: 아키텍처 변경은 3개 팀 모두의 합의 필요

---

## 1. 전체 시스템 아키텍처

### 1.1 시스템 구조도

```mermaid
graph TB
    User[사용자] --> CLI[Rich CLI]
    User --> API[REST API]
    
    CLI --> Master[MasterOrchestrator]
    API --> Master
    
    Master --> OpsAgent[OpsAgent]
    Master --> SecAgent[SecurityAgent] 
    Master --> DeployAgent[DeploymentAgent]
    
    OpsAgent --> KOM[kom-sdk MCP]
    OpsAgent --> KUBERNETES[kubernetes-mcp-server]
    
    %% Phase 2/3 계획 (점선으로 표시) 
    OpsAgent -.-> VM[VictoriaMetrics MCP - Phase 2]
    DeployAgent -.-> VM
    SecAgent -.-> VM
    OpsAgent -.-> FLUENT[fluentbit MCP - Phase 3]
    
    SecAgent --> KUBESCAPE[kubescape MCP]
    SecAgent --> OPA[opa MCP]
    
    DeployAgent --> KUBERNETES
    
    KOM --> K8sCluster[Kubernetes Cluster]
    KUBERNETES --> K8sCluster
    KUBESCAPE --> K8sCluster
    
    %% Phase 2/3 계획 연결 (점선)
    VM -.-> VictoriaMetrics[VictoriaMetrics - Phase 2]
    FLUENT -.-> FluentBit[FluentBit - Phase 3]
```

### 1.2 계층별 역할

#### **사용자 인터페이스 계층**
- **CLI (Rich + Typer)**: 자연어 대화형 인터페이스
- **REST API (FastAPI)**: 프로그래밍 가능한 인터페이스

#### **조정 계층**
- **MasterOrchestrator**: 자연어 쿼리 분석 및 적절한 Agent로 라우팅

#### **에이전트 계층**  
- **OpsAgent**: 성능 분석, 비용 최적화, 스케일링 (TeamA 담당)
- **SecurityAgent**: 취약점 스캔, 정책 관리 (TeamB 담당)
- **DeploymentAgent**: GitOps, 롤아웃, 롤백 (TeamC 담당)

#### **MCP 통합 계층**
- **MCP 래퍼들**: 외부 도구와의 표준화된 인터페이스
- **kubernetes-mcp-server**: Kubernetes 클러스터 통합 관리 (기존 k8s-client-mcp 통합)
- **팀별 MCP 담당**: 각 팀이 필요한 MCP 서버 구현

#### **외부 시스템 계층**
- **Kubernetes Cluster**: 관리 대상 클러스터 (Phase 1)
- **Monitoring Systems**: Grafana (Phase 1), VictoriaMetrics (Phase 2 계획), FluentBit (Phase 3 계획)
- **Security Tools**: Kubescape (Phase 1), OPA/Kyverno (Phase 1)
- **GitOps Tools**: kubernetes-mcp-server 통합 (Phase 1)

---

## 2. 데이터 흐름

### 2.1 쿼리 처리 흐름

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant Master as MasterOrchestrator
    participant Agent as [Ops|Sec|Deploy]Agent
    participant MCP as MCP Server
    participant K8s as External System

    User->>CLI: "CPU 높은 Pod 찾아줘"
    CLI->>Master: query_text
    Master->>Master: classify_task()
    Master->>Agent: process(query)
    Agent->>MCP: call_tool(params)
    MCP->>K8s: API call
    K8s-->>MCP: response
    MCP-->>Agent: formatted_data
    Agent-->>Master: analysis_result
    Master->>Master: synthesize_results()
    Master-->>CLI: action_plan
    CLI-->>User: formatted_output
```

### 2.2 핵심 데이터 교환 형식

#### **Agent 간 공통 응답 형식**
```json
{
  "status": "success|error|partial",
  "agent_type": "ops|security|deployment",
  "data": {},
  "summary": "분석 결과 요약",
  "recommendations": [],
  "actions": []
}
```

#### **MCP 호출 표준 형식**
```json
{
  "tool": "tool_name",
  "parameters": {},
  "timeout": 30,
  "retry_count": 3
}
```

---

## 3. 컴포넌트 관계 및 의존성

### 3.1 컴포넌트 의존성 매트릭스

| 컴포넌트 | MasterOrchestrator | OpsAgent | SecurityAgent | DeploymentAgent |
|----------|-------------------|----------|---------------|-----------------|
| **MasterOrchestrator** | - | HIGH | HIGH | HIGH |
| **OpsAgent** | CRITICAL | - | LOW | LOW |
| **SecurityAgent** | CRITICAL | LOW | - | LOW |
| **DeploymentAgent** | CRITICAL | LOW | LOW | - |

### 3.2 Critical Path

1. **MasterOrchestrator** (TeamA) → 모든 Agent의 선행 조건
2. **각 Agent** → 해당 MCP 서버들
3. **MCP 서버들** → 외부 시스템 통합

### 3.3 팀별 Critical Component

- **TeamA**: MasterOrchestrator (다른 팀 블로킹 해제 역할)
- **TeamB**: SecurityAgent + Kubescape MCP (포괄적 보안 및 컴플라이언스 도메인 완전 담당)
- **TeamC**: DeploymentAgent + ArgoCD MCP (배포 도메인 완전 담당)

---

## 4. 확장성 설계 원칙

### 4.1 에이전트 확장 패턴

새로운 Agent 추가 시 준수사항:
```python
# 모든 Agent는 동일한 인터페이스 구현
class NewAgent(BaseAgent):
    async def process(self, query: str) -> Dict[str, Any]:
        # 표준 응답 형식 준수
        return {
            "status": "success",
            "agent_type": "new_domain",
            "data": {},
            "summary": "",
            "recommendations": [],
            "actions": []
        }
```

### 4.2 MCP 서버 확장 패턴

새로운 MCP 서버 추가 시:
1. 표준 MCP 프로토콜 준수
2. 공통 클라이언트 인터페이스 사용
3. 에러 핸들링 및 재시도 로직 포함
4. 메트릭 및 로깅 통합

### 4.3 멀티 클러스터 확장 (Phase 3)

현재 아키텍처는 단일 클러스터 대상이지만, 멀티 클러스터 확장을 위한 설계 고려사항:
- Cluster Context 추가
- 클러스터간 데이터 격리
- 중앙집중식 모니터링

---

## 5. 보안 아키텍처

### 5.1 권한 분리 원칙

```yaml
# 최소 권한 원칙
MasterOrchestrator:
  권한: 쿼리 분석 및 라우팅만
  접근: Agent 인터페이스에만

OpsAgent:
  권한: 읽기 + 제한적 스케일링
  접근: Metrics, 리소스 사용률

SecurityAgent:
  권한: 읽기 + 정책 검증
  접근: 이미지 스캔, 정책 엔진

DeploymentAgent:
  권한: GitOps 워크플로우
  접근: 배포 상태, 롤백 기능
```

### 5.2 네트워크 보안

- **TLS 1.3**: 모든 통신 암호화
- **mTLS**: MCP 서버 간 상호 인증
- **NetworkPolicy**: Pod 간 통신 제한
- **RBAC**: K8s 리소스 접근 제어

---

## 6. 운영 아키텍처

### 6.1 관찰성 (Observability)

#### **메트릭 수집**
```yaml
VictoriaMetrics 메트릭:
  - k8s_ops_queries_total
  - k8s_ops_query_duration_seconds  
  - k8s_ops_mcp_calls_total
  - k8s_ops_active_agents
```

#### **로깅**
```yaml
구조화된 로깅 (structlog):
  - request_id: 쿼리 추적
  - agent_type: 담당 Agent 식별
  - execution_time: 성능 모니터링
  - error_details: 디버깅 정보
```

#### **추적 (Tracing)**
```yaml
분산 추적:
  - User Query → MasterOrchestrator
  - MasterOrchestrator → Agent
  - Agent → MCP Server
  - MCP Server → External System
```

### 6.2 고가용성 설계

- **Stateless Architecture**: 모든 컴포넌트 무상태
- **Horizontal Scaling**: Pod 수평 확장
- **Circuit Breaker**: MCP 서버 장애 격리
- **Graceful Degradation**: 부분 서비스 실패 시 대안 제공

---

## 7. 팀별 아키텍처 준수 체크리스트

### 📋 **TeamA (Operations & Performance)**
- [ ] MasterOrchestrator가 모든 Agent 타입 라우팅 지원
- [ ] OpsAgent가 표준 BaseAgent 인터페이스 구현
- [ ] kom-sdk, VictoriaMetrics MCP 서버 표준 프로토콜 준수
- [ ] 공통 메트릭 및 로깅 프레임워크 사용

### 📋 **TeamB (Security & Compliance)**  
- [ ] SecurityAgent가 표준 BaseAgent 인터페이스 구현
- [ ] MasterOrchestrator의 라우팅 규칙에 맞춰 쿼리 분류 지원
- [ ] kubescape, opa MCP 서버 표준 프로토콜 준수
- [ ] 보안 메트릭이 공통 VictoriaMetrics에 통합

### 📋 **TeamC (Deployment & GitOps)**
- [ ] DeploymentAgent가 표준 BaseAgent 인터페이스 구현  
- [ ] MasterOrchestrator의 라우팅 규칙에 맞춰 쿼리 분류 지원
- [ ] argocd, fluentbit MCP 서버 표준 프로토콜 준수
- [ ] 배포 메트릭이 공통 VictoriaMetrics에 통합

---

## 8. 아키텍처 변경 절차

### 8.1 변경 제안 프로세스

1. **제안서 작성**: 변경 사유, 영향도 분석, 대안 검토
2. **팀별 검토**: 3개 팀 모두 영향도 평가
3. **아키텍처 리뷰**: 전체 시스템 일관성 검토
4. **합의 도출**: 모든 팀의 동의 필요
5. **문서 업데이트**: 아키텍처 문서 및 팀별 PRD 동시 업데이트

### 8.2 긴급 변경 (Hot Fix)

- **범위**: 보안 취약점, 심각한 성능 이슈만
- **절차**: 최소 2개 팀 리더 승인
- **사후 처리**: 24시간 내 정식 변경 절차 진행

---

## 📖 **세부 구현 가이드 (아키텍처 기반)**

### **🏗️ 시스템 아키텍처 상세 설계**
> **📖 시스템 개요**: [시스템 전체 개요](../../k8s-agents-series/architecture/01-system-overview.md) - 전체 시스템 아키텍처와 주요 구성요소 상세 설명
> **📖 핵심 컴포넌트**: [핵심 컴포넌트 설계](../../k8s-agents-series/architecture/02-core-components.md) - MasterOrchestrator, Agent 계층, MCP 래퍼 상세 구현
> **📖 기술 스택**: [기술 스택 아키텍처](../../k8s-agents-series/architecture/03-technology-stack.md) - Python, FastAPI, Rich, MCP 프로토콜 기술적 구현
> **📖 배포 아키텍처**: [배포 아키텍처 설계](../../k8s-agents-series/architecture/04-deployment-architecture.md) - Kubernetes 배포, 네트워킹, 보안 아키텍처

### **🤖 Agent 구현 가이드**
> **📖 MasterOrchestrator**: [마스터 오케스트레이터 구현](../../k8s-agents-series/agents/01-master-orchestrator.md) - 자연어 처리, Agent 라우팅, 작업 분류 상세 구현
> **📖 OpsAgent**: [운영 에이전트 구현](../../k8s-agents-series/agents/02-ops-agent.md) - 성능 분석, 비용 최적화, 자동 스케일링 구현
> **📖 SecurityAgent**: [보안 에이전트 구현](../../k8s-agents-series/agents/03-security-agent.md) - 취약점 스캔, 정책 관리, 컴플라이언스 체크
> **📖 DeploymentAgent**: [배포 에이전트 구현](../../k8s-agents-series/agents/04-deployment-agent.md) - GitOps 워크플로우, 롤아웃/롤백 자동화
> **📖 Agent 통신**: [에이전트 간 통신](../../k8s-agents-series/agents/05-agent-communication.md) - Agent 간 데이터 교환, 동기화, 협력 패턴

### **🔌 MCP 통합 상세 구현**
> **📖 kom-sdk MCP**: [kom-sdk MCP 통합](../../k8s-agents-series/mcp-integration/01-kom-sdk-integration.md) - Kubernetes 운영 도구 48개 MCP 래퍼 구현
> **📖 VictoriaMetrics MCP**: [VictoriaMetrics MCP 통합](../plan/active/victoriametrics-mcp-integration.md) - AI 기반 메트릭 수집, 이상 탐지 MCP 구현
> **📖 Kubescape MCP**: [Kubescape MCP 통합](../../k8s-agents-series/mcp-integration/03-kubescape-integration.md) - 포괄적 보안 스캔, 컴플라이언스 검증, 다중 프레임워크 지원 MCP 구현
> **📖 FluentBit MCP**: [FluentBit MCP 통합](../../k8s-agents-series/mcp-integration/04-fluentbit-integration.md) - 로그 수집, 분석, 알람 MCP 구현
> **📖 Kubernetes MCP**: [Kubernetes 통합 MCP](../../k8s-agents-series/mcp-integration/05-k8s-client-integration.md) - Kubernetes 클러스터 통합 관리 MCP 구현 (kubernetes-mcp-server)
> **📖 MCP 패턴**: [MCP 표준 패턴](../../k8s-agents-series/mcp-integration/06-mcp-patterns.md) - MCP 서버 개발 표준, 에러 핸들링, 재시도 로직

### **⚙️ 개발 환경 및 운영**
> **📖 환경 설정**: [개발 환경 구축](../../k8s-agents-series/development/01-environment-setup.md) - Python 3.11+, uv, Docker 개발환경 구성
> **📖 테스트 전략**: [테스트 전략](../../k8s-agents-series/development/02-testing-strategy.md) - 단위/통합/E2E 테스트, Mock MCP 서버
> **📖 배포 가이드**: [배포 자동화](../../k8s-agents-series/development/03-deployment-guide.md) - CI/CD 파이프라인, Kubernetes 배포 자동화
> **📖 디버깅**: [디버깅 가이드](../../k8s-agents-series/development/04-debugging-guide.md) - 로깅, 메트릭, 분산 추적을 통한 문제 해결

### **📊 운영 모니터링 상세**
> **📖 모니터링 설정**: [모니터링 시스템](../../k8s-agents-series/operations/01-monitoring-setup.md) - VictoriaMetrics, Grafana 대시보드 구성
> **📖 로깅 시스템**: [중앙화 로깅](../../k8s-agents-series/operations/02-logging-system.md) - structlog, ELK Stack 통합
> **📖 알림 시스템**: [알림 자동화](../../k8s-agents-series/operations/03-alerting-system.md) - Alert Manager, 장애 감지 및 통지
> **📖 성능 메트릭**: [성능 측정](../../k8s-agents-series/operations/04-performance-metrics.md) - SLA 지표, 성능 벤치마크

---

## 📚 **관련 문서**

- [기술 스택 표준](02-tech-stack-standards.md) - 사용 기술과 버전 정의
- [공통 인터페이스](03-common-interfaces.md) - API, CLI 규약
- [통합점 명세](04-integration-points.md) - 팀간 인터페이스
- [배포 인프라](05-deployment-infrastructure.md) - 공통 배포 전략
- [품질 기준](06-testing-quality-standards.md) - 테스트 및 품질 요구사항

---

**문서 상태**: v1.0 | **최종 수정**: 2025-08-03 | **다음 리뷰**: 매주 월요일