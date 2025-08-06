# K8s Intelligent Operations System - 공통 인터페이스 (공통)

> **모든 팀 필수 준수 문서**  
> API 규약, CLI 패턴, Agent 인터페이스를 정의합니다.

---

## ⚠️ **절대 변경 금지 인터페이스**

이 문서의 모든 인터페이스는 **팀간 통합의 핵심**입니다.
- **임의 변경 시 전체 시스템 통합 실패**
- **변경 필요 시 3개 팀 모두 합의 필수**
- **하위 호환성 보장 원칙**

---

## 1. BaseAgent 인터페이스 (모든 Agent 공통)

### 1.1 추상 기본 클래스

```python
# shared/base_agent.py (TeamA 구현, 모든 팀 상속)
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
import structlog
import time
import uuid

class BaseAgent(ABC):
    """모든 Agent가 상속해야 하는 기본 클래스"""
    
    def __init__(self, mcp_clients: Dict[str, Any]):
        """
        Args:
            mcp_clients: MCP 서버 클라이언트들 {"kom": client, "prometheus": client}
        """
        self.mcp_clients = mcp_clients
        self.logger = structlog.get_logger(self.__class__.__name__)
        
    @abstractmethod
    async def process(self, query: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """
        주 처리 메소드 - 모든 Agent가 구현 필수
        
        Args:
            query: 자연어 쿼리
            context: 추가 컨텍스트 정보 (namespace, timeout 등)
            
        Returns:
            표준 응답 딕셔너리 (반드시 아래 형식 준수)
        """
        pass
    
    async def health_check(self) -> Dict[str, Any]:
        """Agent 상태 체크 (기본 구현 제공)"""
        return {
            "status": "healthy",
            "agent_type": self.__class__.__name__.lower().replace("agent", ""),
            "mcp_servers": list(self.mcp_clients.keys()),
            "timestamp": int(time.time())
        }
```

### 1.2 표준 응답 형식 (절대 변경 금지)

```python
# 모든 Agent의 process() 메소드 반환값
StandardResponse = {
    "status": str,           # "success" | "error" | "partial"
    "request_id": str,       # UUID 8자리 (추적용)
    "agent_type": str,       # "ops" | "security" | "deployment"
    "query": str,            # 원본 쿼리 (100자 제한)
    "results": {
        "summary": str,          # 분석 결과 요약 (한글/영어)
        "data": Dict[str, Any],  # 구조화된 데이터
        "recommendations": List[str],  # 권장사항 리스트
        "actions": List[Dict[str, Any]]  # 실행 가능한 액션들
    },
    "execution_time": float, # 처리 시간 (초)
    "timestamp": str,        # ISO 8601 형식
    "metadata": Dict[str, Any]  # Agent별 추가 정보
}
```

### 1.3 에러 응답 형식

```python
# 에러 발생 시 표준 응답
ErrorResponse = {
    "status": "error",
    "request_id": str,
    "agent_type": str,
    "error": {
        "type": str,        # "mcp_error" | "query_error" | "timeout_error"
        "message": str,     # 사용자 친화적 에러 메시지
        "details": str,     # 기술적 세부사항
        "retry_possible": bool  # 재시도 가능 여부
    },
    "execution_time": float,
    "timestamp": str
}
```

### 1.4 Agent 구현 예시

```python
# TeamA: OpsAgent 구현 예시
from shared.base_agent import BaseAgent
from shared.metrics import track_query

class OpsAgent(BaseAgent):
    """운영 및 성능 분석 Agent (TeamA 구현)"""
    
    @track_query(agent_name="ops", task_type="performance")
    async def process(self, query: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """OpsAgent 구현"""
        request_id = uuid.uuid4().hex[:8]
        start_time = time.time()
        
        try:
            # 쿼리 처리 로직
            if "CPU" in query or "cpu" in query:
                result = await self._analyze_cpu_usage(context)
            elif "메모리" in query or "memory" in query:
                result = await self._analyze_memory_usage(context)
            else:
                result = await self._general_analysis(query, context)
            
            # 표준 응답 형식 준수
            return {
                "status": "success",
                "request_id": request_id,
                "agent_type": "ops",
                "query": query[:100],
                "results": {
                    "summary": result["summary"],
                    "data": result["data"],
                    "recommendations": result["recommendations"],
                    "actions": result["actions"]
                },
                "execution_time": time.time() - start_time,
                "timestamp": datetime.now().isoformat(),
                "metadata": {
                    "analysis_type": result.get("analysis_type"),
                    "namespace": context.get("namespace") if context else None
                }
            }
            
        except Exception as e:
            return {
                "status": "error",
                "request_id": request_id,
                "agent_type": "ops",
                "error": {
                    "type": "processing_error",
                    "message": f"성능 분석 중 오류가 발생했습니다: {str(e)}",
                    "details": str(e),
                    "retry_possible": True
                },
                "execution_time": time.time() - start_time,
                "timestamp": datetime.now().isoformat()
            }
```

---

## 2. MasterOrchestrator 인터페이스

### 2.1 쿼리 분류 인터페이스

```python
# agents/master/orchestrator.py (TeamA 구현)
from enum import Enum
from typing import List

class TaskType(Enum):
    """쿼리 작업 유형 (모든 팀 참조)"""
    PERFORMANCE = "performance"      # TeamA 담당
    COST = "cost"                   # TeamA 담당  
    SCALING = "scaling"             # TeamA 담당
    SECURITY = "security"           # TeamB 담당
    COMPLIANCE = "compliance"       # TeamB 담당
    DEPLOYMENT = "deployment"       # TeamC 담당
    GITOPS = "gitops"              # TeamC 담당
    TROUBLESHOOTING = "debug"       # 모든 팀 협업

class MasterOrchestrator:
    """마스터 오케스트레이터 (TeamA 구현)"""
    
    async def classify_task(self, user_query: str) -> List[TaskType]:
        """쿼리를 작업 유형으로 분류 (다른 팀이 사용)"""
        pass
    
    async def route_to_agent(self, tasks: List[TaskType], query: str) -> List[Dict]:
        """적절한 Agent로 라우팅 (다른 팀 Agent 호출)"""
        pass
```

### 2.2 Agent 등록 인터페이스

```python
# 다른 팀이 자신의 Agent를 등록하는 방식
class MasterOrchestrator:
    
    def register_agent(self, agent_type: str, agent_instance: BaseAgent):
        """Agent 등록 (TeamB, TeamC가 호출)"""
        self.agents[agent_type] = agent_instance
        
    async def get_available_agents(self) -> List[str]:
        """사용 가능한 Agent 목록"""
        return list(self.agents.keys())
```

---

## 3. MCP 클라이언트 인터페이스

### 3.1 표준 MCP 클라이언트

```python
# shared/mcp_client.py (TeamA 구현, 모든 팀 사용)
from typing import Dict, Any, Optional
import structlog
from shared.metrics import track_mcp_call

class MCPClient:
    """표준 MCP 클라이언트 (모든 팀 공통 사용)"""
    
    def __init__(self, server_url: str, server_name: str):
        self.server_url = server_url
        self.server_name = server_name
        self.logger = structlog.get_logger(f"mcp.{server_name}")
    
    @track_mcp_call
    async def call_tool(
        self, 
        tool: str, 
        parameters: Dict[str, Any], 
        timeout: int = 30
    ) -> Dict[str, Any]:
        """
        MCP 도구 호출 (모든 팀 공통 사용)
        
        Args:
            tool: 호출할 도구명
            parameters: 도구 파라미터
            timeout: 타임아웃 (초)
            
        Returns:
            표준 MCP 응답 형식
        """
        pass
    
    async def health_check(self) -> bool:
        """MCP 서버 상태 확인"""
        pass
```

### 3.2 MCP 응답 형식

```python
# 모든 MCP 서버의 표준 응답 형식
MCPResponse = {
    "status": str,          # "success" | "error"
    "data": Any,            # 도구별 응답 데이터
    "message": str,         # 상태 메시지
    "execution_time": float,
    "server": str,          # MCP 서버명
    "tool": str            # 호출된 도구명
}
```

---

## 4. CLI 인터페이스 표준

### 4.1 명령어 구조 (모든 팀 동일 패턴)

```bash
# 기본 구조
k8s-ops <domain> <action> [options]

# TeamA 담당 명령어
k8s-ops perf analyze                    # 성능 분석
k8s-ops perf pods --namespace prod      # 네임스페이스별 Pod 성능
k8s-ops cost optimize                   # 비용 최적화
k8s-ops cost report --format json      # 비용 리포트

# TeamB 담당 명령어  
k8s-ops security scan                   # 보안 스캔
k8s-ops security policy --check        # 정책 검증
k8s-ops compliance report              # 컴플라이언스 리포트

# TeamC 담당 명령어
k8s-ops deploy status                   # 배포 상태
k8s-ops deploy rollback --app myapp    # 롤백
k8s-ops logs analyze --service api     # 로그 분석

# 공통 명령어 (TeamA 구현)
k8s-ops chat                           # 대화형 모드
k8s-ops status                         # 시스템 상태
k8s-ops config                         # 설정 관리
```

### 4.2 CLI 응답 형식

```python
# shared/cli_formatter.py (TeamA 구현, 모든 팀 사용)
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from typing import Dict, Any

class CLIFormatter:
    """CLI 출력 표준 포맷터"""
    
    def __init__(self):
        self.console = Console()
    
    def format_success_response(self, response: Dict[str, Any]) -> None:
        """성공 응답 포맷팅 (모든 팀 공통)"""
        # 요약 패널
        summary_panel = Panel(
            response["results"]["summary"],
            title=f"[bold green]✅ {response['agent_type'].title()} Analysis",
            border_style="green"
        )
        self.console.print(summary_panel)
        
        # 데이터 테이블
        if response["results"]["data"]:
            self._print_data_table(response["results"]["data"])
        
        # 권장사항
        if response["results"]["recommendations"]:
            self._print_recommendations(response["results"]["recommendations"])
            
        # 실행 시간
        self.console.print(f"\n⏱️  Execution time: {response['execution_time']:.2f}s")
    
    def format_error_response(self, response: Dict[str, Any]) -> None:
        """에러 응답 포맷팅 (모든 팀 공통)"""
        error_panel = Panel(
            f"[red]{response['error']['message']}[/red]",
            title="[bold red]❌ Error",
            border_style="red"
        )
        self.console.print(error_panel)
        
        if response['error']['retry_possible']:
            self.console.print("💡 [yellow]Tip: You can retry this query[/yellow]")
```

### 4.3 대화형 모드 표준

```python
# interfaces/cli/interactive.py (TeamA 구현, 모든 팀 기능 통합)
class InteractiveMode:
    """대화형 CLI 모드"""
    
    async def start(self):
        """대화형 모드 시작"""
        self.console.print(Panel(
            "[bold blue]K8s Intelligent Operations Interactive Mode[/bold blue]\n"
            "지원 도메인:\n"
            "🔧 [cyan]Performance & Cost[/cyan] - CPU, 메모리, 비용 분석\n"
            "🔒 [yellow]Security & Compliance[/yellow] - 취약점, 정책 검증\n"
            "🚀 [green]Deployment & GitOps[/green] - 배포, 롤백, 로그 분석\n\n"
            "예시: '프로덕션 환경에서 CPU 사용률 높은 Pod 찾아줘'\n"
            "종료: 'exit' 또는 Ctrl+C",
            title="Welcome",
            border_style="blue"
        ))
        
        while True:
            try:
                query = self.prompt_session.prompt("k8s-ops> ")
                if query.lower() in ['exit', 'quit']:
                    break
                    
                await self._process_interactive_query(query)
                
            except KeyboardInterrupt:
                break
```

---

## 5. REST API 인터페이스 표준

### 5.1 API 엔드포인트 구조

```python
# interfaces/api/main.py (TeamA 기본 구조, 모든 팀 확장)
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any

app = FastAPI(
    title="K8s Intelligent Operations API",
    version="1.0.0",
    description="쿠버네티스 지능형 운영 시스템 API"
)

# 공통 요청 모델
class QueryRequest(BaseModel):
    query: str
    namespace: Optional[str] = None
    context: Optional[Dict[str, Any]] = None
    timeout: Optional[int] = 30

# 공통 응답 모델  
class QueryResponse(BaseModel):
    status: str
    request_id: str
    agent_type: str
    results: Dict[str, Any]
    execution_time: float
    timestamp: str
```

### 5.2 팀별 API 엔드포인트

```python
# TeamA 담당 엔드포인트
@app.post("/api/v1/operations/performance")
async def analyze_performance(request: QueryRequest):
    """성능 분석 API (TeamA 구현)"""
    pass

@app.post("/api/v1/operations/cost")  
async def analyze_cost(request: QueryRequest):
    """비용 분석 API (TeamA 구현)"""
    pass

# TeamB 담당 엔드포인트
@app.post("/api/v1/security/scan")
async def security_scan(request: QueryRequest):
    """보안 스캔 API (TeamB 구현)"""
    pass

@app.post("/api/v1/security/compliance")
async def compliance_check(request: QueryRequest):
    """컴플라이언스 검증 API (TeamB 구현)"""
    pass

# TeamC 담당 엔드포인트
@app.post("/api/v1/deployment/status")
async def deployment_status(request: QueryRequest):
    """배포 상태 API (TeamC 구현)"""
    pass

@app.post("/api/v1/deployment/logs")
async def analyze_logs(request: QueryRequest):
    """로그 분석 API (TeamC 구현)"""
    pass

# 공통 엔드포인트 (TeamA 구현)
@app.post("/api/v1/query")
async def general_query(request: QueryRequest):
    """일반 쿼리 처리 (MasterOrchestrator 사용)"""
    pass

@app.get("/api/v1/health")
async def health_check():
    """시스템 상태 확인"""
    pass

@app.get("/api/v1/agents")
async def list_agents():
    """사용 가능한 Agent 목록"""
    pass
```

### 5.3 에러 처리

```python
# 공통 에러 핸들러 (TeamA 구현, 모든 팀 사용)
@app.exception_handler(AgentError)
async def agent_error_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "error": {
                "type": "agent_error",
                "message": str(exc),
                "retry_possible": True
            },
            "timestamp": datetime.now().isoformat()
        }
    )

@app.exception_handler(MCPError)  
async def mcp_error_handler(request, exc):
    return JSONResponse(
        status_code=503,
        content={
            "status": "error", 
            "error": {
                "type": "mcp_error",
                "message": "External service unavailable",
                "retry_possible": True
            },
            "timestamp": datetime.now().isoformat()
        }
    )
```

---

## 6. 통합 테스트 인터페이스

### 6.1 Agent 통합 테스트 표준

```python
# tests/integration/test_agent_interface.py
import pytest
from shared.base_agent import BaseAgent

class TestAgentInterface:
    """모든 Agent가 통과해야 하는 인터페이스 테스트"""
    
    @pytest.mark.parametrize("agent_class", [
        "agents.ops_agent.OpsAgent",
        "agents.security_agent.SecurityAgent", 
        "agents.deployment_agent.DeploymentAgent"
    ])
    @pytest.mark.asyncio
    async def test_agent_implements_base_interface(self, agent_class):
        """모든 Agent가 BaseAgent 인터페이스 구현 확인"""
        agent = self._get_agent_instance(agent_class)
        
        # BaseAgent 상속 확인
        assert isinstance(agent, BaseAgent)
        
        # 필수 메소드 구현 확인
        assert hasattr(agent, 'process')
        assert hasattr(agent, 'health_check')
    
    @pytest.mark.asyncio
    async def test_agent_response_format(self, agent_instance):
        """응답 형식 표준 준수 확인"""
        response = await agent_instance.process("test query")
        
        # 필수 필드 존재 확인
        required_fields = ["status", "request_id", "agent_type", "results", "execution_time"]
        for field in required_fields:
            assert field in response
            
        # 결과 구조 확인
        assert "summary" in response["results"]
        assert "data" in response["results"]
        assert "recommendations" in response["results"]
        assert "actions" in response["results"]
```

---

## 7. 인터페이스 호환성 매트릭스

### 7.1 팀간 인터페이스 의존성

| Interface | TeamA (Ops) | TeamB (Security) | TeamC (Deployment) |
|-----------|-------------|------------------|-------------------|
| **BaseAgent** | 구현 | 상속 필수 | 상속 필수 |
| **MasterOrchestrator** | 구현 | 사용 | 사용 |
| **MCPClient** | 구현 | 사용 | 사용 |
| **CLIFormatter** | 구현 | 사용 | 사용 |
| **API 기본구조** | 구현 | 확장 | 확장 |

### 7.2 버전 호환성 정책

```yaml
# 인터페이스 변경 정책
Major Version (1.x → 2.x):
  - Breaking change 허용
  - 6개월 전 예고 필요
  - 모든 팀 동의 필수

Minor Version (1.1 → 1.2):  
  - 하위 호환 기능 추가만
  - 2주 전 공지
  - 선택적 기능만 추가

Patch Version (1.1.1 → 1.1.2):
  - 버그 수정만
  - 인터페이스 변경 금지
  - 즉시 적용 가능
```

---

## 8. 인터페이스 검증 도구

### 8.1 자동 검증 스크립트

```python
# scripts/validate_interfaces.py (TeamA 구현)
#!/usr/bin/env python3
"""인터페이스 호환성 자동 검증"""

def validate_agent_interfaces():
    """모든 Agent가 표준 인터페이스 준수하는지 확인"""
    agents = discover_agents()
    
    for agent_class in agents:
        assert_implements_base_agent(agent_class)
        assert_response_format_valid(agent_class)
        assert_error_handling_correct(agent_class)
        
    print("✅ All agents implement standard interfaces correctly")

def validate_api_interfaces():
    """API 엔드포인트 표준 준수 확인"""
    endpoints = discover_api_endpoints()
    
    for endpoint in endpoints:
        assert_request_format_valid(endpoint)
        assert_response_format_valid(endpoint)
        assert_error_handling_standard(endpoint)
        
    print("✅ All API endpoints follow standard format")

if __name__ == "__main__":
    validate_agent_interfaces()
    validate_api_interfaces()
```

### 8.2 CI/CD 통합

```yaml
# .github/workflows/interface-validation.yml
name: Interface Validation

on: [pull_request]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Validate Interfaces
        run: |
          uv run python scripts/validate_interfaces.py
          echo "Interface validation passed"
```

---

## 📋 **팀별 인터페이스 체크리스트**

### **TeamA (Operations & Performance)**
- [ ] BaseAgent 추상 클래스 구현 완료
- [ ] MasterOrchestrator 인터페이스 구현  
- [ ] MCPClient 공통 클래스 구현
- [ ] CLIFormatter 공통 포맷터 구현
- [ ] API 기본 구조 및 공통 엔드포인트 구현

### **TeamB (Security & Compliance)**  
- [ ] SecurityAgent가 BaseAgent 상속
- [ ] 표준 응답 형식 준수 확인
- [ ] MasterOrchestrator 라우팅 규칙 지원
- [ ] 공통 MCPClient 사용
- [ ] CLI/API 표준 패턴 적용

### **TeamC (Deployment & GitOps)**
- [ ] DeploymentAgent가 BaseAgent 상속
- [ ] 표준 응답 형식 준수 확인  
- [ ] MasterOrchestrator 라우팅 규칙 지원
- [ ] 공통 MCPClient 사용
- [ ] CLI/API 표준 패턴 적용

---

## 📖 **세부 구현 가이드 (인터페이스 기반)**

### **🔗 BaseAgent 및 Agent 구현 상세**
> **📖 MasterOrchestrator**: [마스터 오케스트레이터 구현](../../k8s-agents-series/agents/01-master-orchestrator.md) - 쿼리 분류, Agent 라우팅, 자연어 처리 상세 구현
> **📖 OpsAgent**: [운영 에이전트 구현](../../k8s-agents-series/agents/02-ops-agent.md) - BaseAgent 상속, 성능 분석, 표준 응답 형식 구현
> **📖 SecurityAgent**: [보안 에이전트 구현](../../k8s-agents-series/agents/03-security-agent.md) - BaseAgent 상속, 보안 스캔, 컴플라이언스 인터페이스
> **📖 DeploymentAgent**: [배포 에이전트 구현](../../k8s-agents-series/agents/04-deployment-agent.md) - BaseAgent 상속, GitOps 워크플로우, 로그 분석 인터페이스
> **📖 Agent 통신**: [에이전트 간 통신](../../k8s-agents-series/agents/05-agent-communication.md) - Agent 간 데이터 교환, 동기화, 협력 패턴

### **🏗️ 시스템 아키텍처 및 컴포넌트**
> **📖 핵심 컴포넌트**: [컴포넌트 설계](../../k8s-agents-series/architecture/02-core-components.md) - BaseAgent 패턴, MCP 클라이언트 표준화, 공통 인터페이스
> **📖 시스템 개요**: [시스템 아키텍처](../../k8s-agents-series/architecture/01-system-overview.md) - 전체 시스템 구조, 컴포넌트 관계, 데이터 흐름
> **📖 배포 아키텍처**: [배포 설계](../../k8s-agents-series/architecture/04-deployment-architecture.md) - API 서버 배포, CLI 배포, 인터페이스 노출 전략

### **💻 CLI 및 API 인터페이스 구현**
> **📖 CLI 구현**: [CLI 상세 구현](../../k8s-agents-series/interfaces/01-cli-implementation.md) - Rich + Typer 기반 CLI, 대화형 모드, 출력 포맷팅
> **📖 API 설계**: [API 상세 설계](../../k8s-agents-series/interfaces/02-api-design.md) - FastAPI 기반 REST API, 엔드포인트 설계, 에러 핸들링
> **📖 사용자 경험**: [UX 설계](../../k8s-agents-series/interfaces/03-user-experience.md) - 사용자 인터페이스 디자인, 응답 형식, 에러 메시지

### **🔌 MCP 인터페이스 및 패턴**
> **📖 MCP 패턴**: [MCP 표준 패턴](../../k8s-agents-series/mcp-integration/06-mcp-patterns.md) - 표준 MCP 클라이언트, 에러 핸들링, 재시도 로직, 응답 형식
> **📖 kom-sdk MCP**: [kom-sdk 클라이언트](../../k8s-agents-series/mcp-integration/01-kom-sdk-integration.md) - Kubernetes 도구 MCP 클라이언트 구현
> **📖 Prometheus MCP**: [Prometheus 클라이언트](../../k8s-agents-series/mcp-integration/02-prometheus-integration.md) - 메트릭 수집 MCP 클라이언트 구현
> **📖 Kubernetes MCP**: [Kubernetes 통합 MCP](../../k8s-agents-series/mcp-integration/05-k8s-client-integration.md) - kubernetes-mcp-server 통합 구현

### **🧪 테스트 및 검증 전략**
> **📖 테스트 전략**: [테스트 자동화](../../k8s-agents-series/development/02-testing-strategy.md) - 인터페이스 테스트, Mock 구현, 통합 테스트 전략
> **📖 디버깅 가이드**: [디버깅 전략](../../k8s-agents-series/development/04-debugging-guide.md) - 인터페이스 호환성 검증, 에러 추적, 로그 분석
> **📖 배포 가이드**: [CI/CD 통합](../../k8s-agents-series/development/03-deployment-guide.md) - 인터페이스 검증 자동화, 호환성 테스트

### **📊 모니터링 및 관찰성**
> **📖 모니터링 설정**: [모니터링 시스템](../../k8s-agents-series/operations/01-monitoring-setup.md) - 인터페이스 메트릭, API 성능 모니터링
> **📖 로깅 시스템**: [로깅 표준화](../../k8s-agents-series/operations/02-logging-system.md) - 구조화된 로깅, 인터페이스 추적, 에러 로깅
> **📖 성능 메트릭**: [성능 측정](../../k8s-agents-series/operations/04-performance-metrics.md) - API 응답 시간, Agent 처리 시간, MCP 호출 성능

### **💡 실제 구현 시나리오 참조**
> **📖 멀티 에이전트 협력**: [에이전트 협력](../../k8s-agents-series/scenarios/05-multi-agent-coordination.md) - 실제 Agent 간 인터페이스 사용 패턴, 협력 시나리오
> **📖 성능 분석**: [성능 분석 시나리오](../../k8s-agents-series/scenarios/01-performance-analysis.md) - OpsAgent 인터페이스 활용 예시
> **📖 보안 스캔**: [보안 스캔 시나리오](../../k8s-agents-series/scenarios/03-security-scanning.md) - SecurityAgent 인터페이스 활용 예시
> **📖 배포 문제 해결**: [배포 트러블슈팅](../../k8s-agents-series/scenarios/04-deployment-troubleshooting.md) - DeploymentAgent 인터페이스 활용 예시

---

## 📚 **관련 문서**

- [시스템 아키텍처](01-system-architecture.md) - 전체 컴포넌트 관계
- [기술 스택 표준](02-tech-stack-standards.md) - 구현 기술 및 품질 기준
- [통합점 명세](04-integration-points.md) - 팀간 데이터 교환 상세

---

**문서 상태**: v1.0 | **최종 수정**: 2025-08-03 | **다음 리뷰**: 매주 화요일