# Agent-Based Automation System - Reusable Components

이 폴더는 **K8s 지능형 운영 시스템**에서 추출한 범용적이고 재사용 가능한 컴포넌트들을 포함합니다. 새로운 프로젝트에서 멀티 에이전트 자동화 시스템을 구축할 때 이 패턴들을 활용할 수 있습니다.

## 🎯 목적

- **패턴 재사용**: 검증된 아키텍처 패턴을 다양한 도메인에 적용
- **개발 가속화**: 기본 구조와 패턴으로 빠른 프로젝트 시작
- **일관성 보장**: 표준화된 인터페이스와 데이터 모델로 일관된 시스템 구축
- **확장성 제공**: 도메인별 요구사항에 맞게 쉽게 확장 가능한 기반 제공

## 📁 폴더 구조

```
sample/
├── README.md                  # 이 파일 - 전체 가이드
├── core/                      # 핵심 컴포넌트
│   ├── data_models.py         # 표준 데이터 모델들
│   ├── execution_engine.py    # 범용 실행 엔진
│   └── orchestrator.py        # 마스터-에이전트 오케스트레이션
├── interfaces/                # 인터페이스 패턴들 (예정)
│   ├── cli_patterns.py        # CLI 인터페이스 패턴
│   └── tool_integration.py    # 도구 통합 인터페이스
├── examples/                  # 사용 예제들 (예정)
│   ├── basic_automation.py    # 기본 자동화 예제
│   ├── web_service_agent.py   # 웹 서비스 에이전트 예제
│   └── infrastructure_agent.py # 인프라 관리 에이전트 예제
└── docs/                      # 상세 문서들 (예정)
    ├── architecture.md        # 아키텍처 설명
    ├── migration_guide.md     # 마이그레이션 가이드
    └── best_practices.md      # 모범 사례
```

## 🏗️ 핵심 아키텍처 패턴

### 1. 마스터-에이전트 오케스트레이션 패턴

```python
from sample.core.orchestrator import AgentOrchestrator, BaseAgent
from sample.core.data_models import TaskType, AgentResponse

class MySpecializedAgent(BaseAgent):
    def __init__(self):
        super().__init__("my_agent", [TaskType.ANALYSIS])
    
    async def process(self, query: str, context: dict = None) -> AgentResponse:
        # 에이전트 로직 구현
        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.ANALYSIS,
            summary="분석 완료"
        )

# 오케스트레이터 설정
orchestrator = AgentOrchestrator()
orchestrator.register_agent(MySpecializedAgent())

# 사용자 요청 처리
result = await orchestrator.process("데이터 분석해줘")
```

### 2. OptimizationExecutor 패턴 (실행 엔진)

```python
from sample.core.execution_engine import ExecutionEngine
from sample.core.data_models import Recommendation, create_simple_plan

# 권장사항 생성
recommendation = Recommendation(
    title="시스템 최적화",
    description="메모리 사용량 최적화",
    commands=["systemctl restart myservice", "echo 'optimization complete'"]
)

# 실행 엔진으로 자동 실행
engine = ExecutionEngine()
plan = await engine.create_execution_plan([recommendation])
result = await engine.execute_plan(plan, auto_approve=True)
```

### 3. 표준 데이터 모델

```python
from sample.core.data_models import (
    ExecutionPlan, ExecutionStep, ExecutionStatus,
    AgentResponse, TaskType, Priority
)

# 간단한 계획 생성
plan = create_simple_plan(
    name="데이터 백업",
    description="일일 데이터 백업 수행",
    commands=["tar -czf backup.tar.gz /data", "mv backup.tar.gz /backups/"]
)
```

## 🚀 빠른 시작 가이드

### 1단계: 기본 의존성 설치

```bash
pip install asyncio aiohttp
# 추가 의존성은 프로젝트에 따라 설치
```

### 2단계: 도메인별 에이전트 생성

```python
# my_project/agents.py
from sample.core.orchestrator import BaseAgent
from sample.core.data_models import TaskType, AgentResponse

class DatabaseAgent(BaseAgent):
    """데이터베이스 관리 전문 에이전트"""
    
    def __init__(self):
        super().__init__("database_agent", [TaskType.MAINTENANCE, TaskType.OPTIMIZATION])
    
    async def process(self, query: str, context: dict = None) -> AgentResponse:
        # 데이터베이스 관련 작업 처리
        if "backup" in query.lower():
            return AgentResponse(
                status="success",
                agent_name=self.name,
                task_type=TaskType.MAINTENANCE,
                summary="백업 작업 계획 수립",
                recommendations=["데이터베이스 백업 수행"],
                actions=[{
                    "description": "백업 스크립트 실행",
                    "command": "pg_dump mydb > backup.sql",
                    "impact": "low",
                    "urgency": "medium"
                }]
            )
        
        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.GENERAL,
            summary="일반적인 데이터베이스 상태 확인 완료"
        )

class WebServerAgent(BaseAgent):
    """웹서버 관리 전문 에이전트"""
    
    def __init__(self):
        super().__init__("webserver_agent", [TaskType.MONITORING, TaskType.OPTIMIZATION])
    
    async def process(self, query: str, context: dict = None) -> AgentResponse:
        # 웹서버 관련 작업 처리
        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.MONITORING,
            summary="웹서버 상태 모니터링 완료",
            metrics={"response_time": "120ms", "cpu_usage": "45%"}
        )
```

### 3단계: 시스템 통합

```python
# my_project/main.py
import asyncio
from sample.core.orchestrator import AgentOrchestrator
from sample.core.execution_engine import ExecutionEngine
from my_project.agents import DatabaseAgent, WebServerAgent

async def main():
    # 오케스트레이터 설정
    orchestrator = AgentOrchestrator()
    orchestrator.register_agent(DatabaseAgent())
    orchestrator.register_agent(WebServerAgent())
    
    # 사용자 요청 처리
    query = "데이터베이스 백업을 수행하고 웹서버 상태를 확인해줘"
    result = await orchestrator.process(query, execute=True, auto_approve=True)
    
    print(f"처리 결과: {result['status']}")
    print(f"참여 에이전트: {result['involved_agents']}")
    print(f"응답: {result['response']}")

if __name__ == "__main__":
    asyncio.run(main())
```

## 🔧 도메인별 커스터마이징

### 작업 유형 확장

```python
# my_project/custom_models.py
from enum import Enum

class MyProjectTaskType(Enum):
    """프로젝트별 작업 유형 정의"""
    DATA_PROCESSING = "data_processing"
    MODEL_TRAINING = "model_training" 
    API_MANAGEMENT = "api_management"
    REPORT_GENERATION = "report_generation"
```

### 권장사항 모델 확장

```python
from dataclasses import dataclass
from sample.core.data_models import Recommendation

@dataclass
class MLModelRecommendation(Recommendation):
    """머신러닝 모델 최적화 권장사항"""
    model_name: str = ""
    current_accuracy: float = 0.0
    target_accuracy: float = 0.0
    training_data_size: int = 0
    estimated_training_time: int = 0
```

### 실행 엔진 확장

```python
# 도메인별 실행 함수 추가
from sample.core.execution_engine import ExecutionEngine

class MLExecutionEngine(ExecutionEngine):
    def __init__(self):
        super().__init__()
        # ML 도구들을 위한 실행 함수 추가
        self.add_tool_executor("tensorflow", self._execute_tensorflow_script)
        self.add_tool_executor("pytorch", self._execute_pytorch_script)
    
    async def _execute_tensorflow_script(self, command, context):
        # TensorFlow 스크립트 실행 로직
        pass
```

## 📊 사용 사례별 가이드

### 웹 서비스 자동화

```python
# 웹 서비스 성능 모니터링 및 최적화
class WebServiceAgent(BaseAgent):
    def __init__(self):
        super().__init__("webservice_agent", [TaskType.MONITORING, TaskType.OPTIMIZATION])
    
    async def process(self, query: str, context: dict = None) -> AgentResponse:
        # 응답 시간 확인
        response_time = await self._check_response_time()
        
        if response_time > 1000:  # 1초 이상
            return AgentResponse(
                status="warning",
                agent_name=self.name,
                task_type=TaskType.OPTIMIZATION,
                summary=f"응답 시간이 느림: {response_time}ms",
                recommendations=[
                    "캐시 설정 최적화",
                    "데이터베이스 쿼리 최적화",
                    "CDN 설정 검토"
                ],
                actions=[{
                    "description": "Redis 캐시 서버 재시작",
                    "command": "systemctl restart redis",
                    "impact": "medium",
                    "urgency": "high"
                }]
            )
```

### 인프라 관리 자동화

```python
# 서버 리소스 모니터링 및 스케일링
class InfrastructureAgent(BaseAgent):
    def __init__(self):
        super().__init__("infra_agent", [TaskType.MONITORING, TaskType.DEPLOYMENT])
    
    async def process(self, query: str, context: dict = None) -> AgentResponse:
        # CPU/메모리 사용량 확인
        cpu_usage = await self._get_cpu_usage()
        memory_usage = await self._get_memory_usage()
        
        if cpu_usage > 80 or memory_usage > 85:
            return AgentResponse(
                status="warning", 
                agent_name=self.name,
                task_type=TaskType.DEPLOYMENT,
                summary="리소스 사용량 임계치 초과",
                recommendations=["인스턴스 스케일 아웃"],
                actions=[{
                    "description": "Docker 컨테이너 스케일링",
                    "command": "docker-compose up --scale web=3",
                    "impact": "high",
                    "urgency": "high"
                }]
            )
```

## 🔗 도구 통합 패턴

### 외부 API 통합

```python
# 슬랙, 이메일 등 외부 서비스 연동
async def _execute_slack_notification(self, command: str, context) -> ToolResult:
    """슬랙 알림 전송"""
    webhook_url = "https://hooks.slack.com/..."
    message = command.replace("slack:", "")
    
    async with aiohttp.ClientSession() as session:
        async with session.post(webhook_url, json={"text": message}) as response:
            return ToolResult(
                tool_name="slack",
                command=command,
                status="success" if response.status == 200 else "error",
                output=await response.text()
            )

# 실행 엔진에 등록
engine = ExecutionEngine()
engine.add_tool_executor("slack", _execute_slack_notification)
```

### 데이터베이스 통합

```python
async def _execute_database_query(self, command: str, context) -> ToolResult:
    """데이터베이스 쿼리 실행"""
    # "db:SELECT * FROM users" 형태 파싱
    query = command.replace("db:", "")
    
    # 데이터베이스 연결 및 쿼리 실행
    # (실제 구현에서는 connection pool 사용)
    return ToolResult(
        tool_name="database",
        command=command,
        status="success",
        output="Query executed successfully"
    )
```

## 🎯 모범 사례

### 1. 에이전트 설계

- **단일 책임 원칙**: 각 에이전트는 특정 도메인에 특화
- **느슨한 결합**: 에이전트 간 직접 의존성 최소화
- **표준 인터페이스**: AgentResponse 형식으로 일관된 응답
- **오류 처리**: 예외 상황에 대한 명확한 에러 메시지

### 2. 실행 계획 설계

- **멱등성**: 동일한 실행을 여러 번 해도 같은 결과
- **롤백 가능**: 실패 시 이전 상태로 복구 가능
- **타임아웃 설정**: 각 단계별 적절한 타임아웃 설정
- **의존성 관리**: 단계 간 의존성을 명확히 정의

### 3. 모니터링 및 로깅

```python
import logging

# 구조화된 로깅
logger = logging.getLogger(__name__)
logger.info("Agent processing started", extra={
    "agent_name": self.name,
    "query": query,
    "task_type": task_type.value
})
```

### 4. 테스트 가능한 설계

```python
# 의존성 주입으로 테스트 용이성 확보
class TestableAgent(BaseAgent):
    def __init__(self, external_service=None):
        super().__init__("testable_agent", [TaskType.GENERAL])
        self.external_service = external_service or RealExternalService()
    
    async def process(self, query: str, context: dict = None) -> AgentResponse:
        result = await self.external_service.call_api()
        # 테스트에서는 mock service 주입 가능
```

## 🔧 확장 가이드

### 새로운 작업 유형 추가

1. `TaskType` enum에 새 값 추가
2. 해당 작업을 처리할 에이전트 생성
3. `TaskClassifier`에 관련 키워드 추가

### 새로운 도구 통합

1. 도구별 실행 함수 구현
2. `ExecutionEngine`에 등록
3. 필요시 별도 validation 로직 추가

### 복잡한 워크플로우 구현

1. 다단계 `ExecutionPlan` 설계
2. 단계 간 의존성 정의
3. 조건부 실행 로직 구현

## 📚 추가 리소스

### 참고 문서

- `docs/architecture.md` - 상세 아키텍처 설명
- `docs/migration_guide.md` - 기존 시스템 마이그레이션
- `docs/best_practices.md` - 개발 모범 사례

### 예제 프로젝트

- `examples/basic_automation.py` - 기본 자동화 시스템
- `examples/web_service_agent.py` - 웹 서비스 관리
- `examples/infrastructure_agent.py` - 인프라 관리

## 🤝 기여 가이드

1. **코드 스타일**: PEP 8 준수
2. **타입 힌트**: 모든 함수에 타입 힌트 추가
3. **문서화**: 모든 클래스/메서드에 docstring 작성
4. **테스트**: 새 기능에 대한 단위 테스트 작성

## 📄 라이선스

이 코드는 원본 K8s 지능형 운영 시스템 프로젝트와 동일한 라이선스를 따릅니다.

---

**💡 도움이 필요하신가요?**

- GitHub Issues에 질문 등록
- 예제 코드 참조
- 상세 문서 확인

이 sample 폴더의 패턴들을 활용하여 여러분만의 지능형 자동화 시스템을 구축해보세요! 🚀