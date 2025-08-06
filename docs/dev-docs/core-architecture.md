# 핵심 아키텍처 설계

## 🏗️ Process-Manager-Implementation 개요

**ProcessManager**는 시스템의 중추 역할을 하는 핵심 컴포넌트로, JSON 프로세스 정의를 로드하고 실행 가능한 Strands Graph로 변환하는 책임을 담당합니다.

### 설계 원칙
- **단일 책임**: 프로세스 생명주기 관리에만 집중
- **확장성**: 새로운 프로세스 타입 쉽게 추가 가능
- **상태 격리**: 각 프로세스 실행은 독립적으로 관리

## 📋 ProcessManager 핵심 구현

### 기본 구조

```python
from pathlib import Path
from typing import Dict, Optional, Any
import json
import asyncio
from strands import Agent
from strands.multiagent import GraphBuilder

class ProcessManager:
    def __init__(self, process_dir: str = "processes/"):
        self.process_dir = Path(process_dir)
        self.processes: Dict[str, ProcessDefinition] = {}
        self.graphs: Dict[str, Any] = {}
        self._load_all_processes()
    
    def _load_all_processes(self):
        """모든 JSON 프로세스 파일 로드 및 Graph 빌드"""
        for json_file in self.process_dir.glob("*.json"):
            try:
                with open(json_file) as f:
                    process_data = json.load(f)
                    process_id = process_data["id"]
                    
                    # 프로세스 정의 저장
                    self.processes[process_id] = ProcessDefinition(**process_data)
                    
                    # 실행 가능한 Graph 생성
                    self.graphs[process_id] = self._build_graph(process_data)
                    
            except Exception as e:
                print(f"프로세스 로드 실패 {json_file}: {e}")
```

### 핵심 메서드 구현

```python
def get_process_info(self, process_id: str) -> Optional[Dict]:
    """프로세스 메타데이터 조회"""
    if process_id not in self.processes:
        return None
    
    process = self.processes[process_id]
    return {
        "id": process.id,
        "name": process.name,
        "description": process.description,
        "version": process.version,
        "steps_count": len(process.steps),
        "has_dependencies": any(step.get("dependencies") for step in process.steps)
    }

def validate_process(self, process_id: str) -> Dict[str, Any]:
    """프로세스 정의 유효성 검증"""
    if process_id not in self.processes:
        return {"valid": False, "error": "프로세스를 찾을 수 없습니다"}
    
    process = self.processes[process_id]
    validation_results = {
        "valid": True,
        "warnings": [],
        "errors": []
    }
    
    # 단계별 검증
    for step in process.steps:
        if not step.get("prompt"):
            validation_results["errors"].append(f"단계 '{step['id']}'에 프롬프트가 없습니다")
        
        # 의존성 검증
        for dep in step.get("dependencies", []):
            if not any(s["id"] == dep for s in process.steps):
                validation_results["errors"].append(f"존재하지 않는 의존성: {dep}")
    
    validation_results["valid"] = len(validation_results["errors"]) == 0
    return validation_results
```

## 🔄 Graph-Converter-Design-Patterns

**GraphConverter**는 JSON 프로세스 정의를 Strands SDK가 이해할 수 있는 실행 가능한 Graph로 변환하는 핵심 변환 엔진입니다.

### 변환 패턴 종류

#### 1. Sequential Pattern (순차 실행)
```python
def _build_sequential_graph(self, process_data: dict):
    """순차 실행 패턴의 Graph 생성"""
    builder = GraphBuilder()
    
    # 각 단계를 순서대로 연결
    previous_step = "start"
    for step in process_data["steps"]:
        agent = self._create_step_agent(step)
        builder.add_node(agent, step["id"])
        builder.add_edge(previous_step, step["id"])
        previous_step = step["id"]
    
    # 마지막 단계를 end에 연결
    builder.add_edge(previous_step, "end")
    builder.set_entry_point("start")
    builder.set_finish_point("end")
    
    return builder.build()
```

#### 2. Dependency Pattern (의존성 기반)
```python
def _build_dependency_graph(self, process_data: dict):
    """의존성 기반 Graph 생성"""
    builder = GraphBuilder()
    
    # 모든 단계를 노드로 추가
    for step in process_data["steps"]:
        agent = self._create_step_agent(step)
        builder.add_node(agent, step["id"])
    
    # 의존성 기반 엣지 생성
    for step in process_data["steps"]:
        step_id = step["id"]
        dependencies = step.get("dependencies", [])
        
        if not dependencies:
            # 의존성이 없으면 시작점에서 연결
            builder.add_edge("start", step_id)
        else:
            # 의존성이 있으면 해당 단계들에서 연결
            for dep in dependencies:
                builder.add_edge(dep, step_id)
    
    return builder.build()
```

#### 3. Parallel Pattern (병렬 실행)
```python
def _build_parallel_graph(self, process_data: dict):
    """병렬 실행 가능한 단계들을 식별하고 Graph 구성"""
    builder = GraphBuilder()
    
    # 의존성 분석을 통한 병렬 그룹 식별
    parallel_groups = self._identify_parallel_groups(process_data["steps"])
    
    for group_index, group in enumerate(parallel_groups):
        group_name = f"parallel_group_{group_index}"
        
        # 병렬 그룹 내 모든 단계를 동시 실행
        for step in group:
            agent = self._create_step_agent(step)
            builder.add_node(agent, step["id"])
            
            # 그룹의 첫 번째 단계들은 이전 그룹에서 연결
            if group_index == 0:
                builder.add_edge("start", step["id"])
            else:
                # 이전 그룹의 모든 단계 완료 후 실행
                for prev_step in parallel_groups[group_index - 1]:
                    builder.add_edge(prev_step["id"], step["id"])
    
    return builder.build()
```

### Agent 생성 로직

```python
def _create_step_agent(self, step: dict) -> Agent:
    """단계 정의를 기반으로 Strands Agent 생성"""
    
    # 도구 로드
    tools = self._load_tools(step.get("tools", []))
    
    # 검증 규칙 적용
    enhanced_prompt = self._apply_validation_rules(step)
    
    # Agent 생성
    agent = Agent(
        name=step["name"],
        system_prompt=enhanced_prompt,
        tools=tools,
        temperature=step.get("temperature", 0.3),
        max_retries=step.get("max_retries", 2)
    )
    
    return agent

def _apply_validation_rules(self, step: dict) -> str:
    """단계에 정의된 검증 규칙을 프롬프트에 적용"""
    base_prompt = step["prompt"]
    validation = step.get("validation", {})
    
    if validation.get("type") == "contains_keywords":
        keywords = validation.get("keywords", [])
        validation_prompt = f"""
        {base_prompt}
        
        중요 검증 규칙:
        - 다음 키워드를 반드시 포함하세요: {', '.join(keywords)}
        - 응답이 완료되면 자체 검증을 수행하세요
        """
        return validation_prompt
    
    elif validation.get("type") == "output_format":
        format_type = validation.get("format", "text")
        format_prompt = f"""
        {base_prompt}
        
        출력 형식 요구사항:
        - 반드시 {format_type} 형식으로 응답하세요
        - 형식이 올바른지 검증 후 제출하세요
        """
        return format_prompt
    
    return base_prompt
```

## 🔄 상태 관리 패턴

### State Handler 구현

```python
class StateHandler:
    def __init__(self, state_dir: str = "states/"):
        self.state_dir = Path(state_dir)
        self.state_dir.mkdir(exist_ok=True)
        self.active_executions: Dict[str, ExecutionState] = {}
    
    def start_execution(self, session_id: str, process_id: str) -> ExecutionState:
        """새로운 실행 세션 시작"""
        execution_state = ExecutionState(
            session_id=session_id,
            process_id=process_id,
            status="running",
            started_at=datetime.now(),
            steps_completed=[],
            current_step=None
        )
        
        self.active_executions[session_id] = execution_state
        self._persist_state(session_id, execution_state)
        return execution_state
    
    def update_step_completion(self, session_id: str, step_id: str, result: Any):
        """단계 완료 상태 업데이트"""
        if session_id in self.active_executions:
            execution = self.active_executions[session_id]
            execution.steps_completed.append({
                "step_id": step_id,
                "completed_at": datetime.now(),
                "result": result
            })
            execution.current_step = step_id
            self._persist_state(session_id, execution)
```

## 🚀 성능 최적화 전략

### 1. Graph 캐싱
```python
def _get_cached_graph(self, process_id: str, cache_key: str):
    """Graph 캐싱을 통한 빌드 시간 단축"""
    cache_file = self.cache_dir / f"{process_id}_{cache_key}.pkl"
    
    if cache_file.exists():
        with open(cache_file, 'rb') as f:
            return pickle.load(f)
    
    return None
```

### 2. 비동기 실행
```python
async def execute_process_async(self, process_id: str, input_data: dict):
    """비동기 프로세스 실행"""
    if process_id not in self.graphs:
        raise ValueError(f"프로세스 {process_id}를 찾을 수 없습니다")
    
    graph = self.graphs[process_id]
    session_id = str(uuid.uuid4())
    
    # 상태 추적 시작
    execution_state = self.state_handler.start_execution(session_id, process_id)
    
    try:
        # 비동기 실행
        result = await graph.run_async(input_data)
        execution_state.status = "completed"
        execution_state.completed_at = datetime.now()
        
        return {
            "session_id": session_id,
            "status": "completed",
            "result": result
        }
        
    except Exception as e:
        execution_state.status = "failed"
        execution_state.error = str(e)
        raise
    
    finally:
        self.state_handler._persist_state(session_id, execution_state)
```

이 아키텍처 설계는 확장성과 유지보수성을 고려하여 각 컴포넌트가 명확한 책임을 가지도록 구성되었습니다.