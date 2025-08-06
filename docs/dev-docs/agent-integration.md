# Strands SDK 에이전트 통합 가이드

## 🤖 Strands-SDK-Integration-Patterns 개요

Strands Agents SDK와의 효과적인 통합을 위한 핵심 패턴들을 다루며, JSON 기반 프로세스에서 에이전트를 동적으로 생성하고 관리하는 방법을 제시합니다.

## 🔧 기본 에이전트 통합

### 1. Agent 초기화 패턴

```python
from strands import Agent
from strands.models import BedrockModel
from strands_tools import calculator, file_read, shell

def create_process_agent(step_config: dict) -> Agent:
    """JSON 단계 설정을 기반으로 에이전트 생성"""
    
    # 모델 설정
    model = BedrockModel(
        model_id="anthropic.claude-sonnet-4-20250514-v1:0",
        temperature=step_config.get("temperature", 0.3),
        max_tokens=step_config.get("max_tokens", 2000)
    )
    
    # 도구 매핑
    available_tools = {
        "calculator": calculator,
        "file_read": file_read,
        "shell": shell
    }
    
    selected_tools = [
        available_tools[tool_name] 
        for tool_name in step_config.get("tools", [])
        if tool_name in available_tools
    ]
    
    # 에이전트 생성
    agent = Agent(
        model=model,
        system_prompt=step_config["prompt"],
        tools=selected_tools,
        callback_handler=None  # 프로덕션에서는 로깅 핸들러 사용
    )
    
    return agent
```

### 2. 도구 동적 로딩 패턴

```python
class ToolRegistry:
    """동적 도구 등록 및 관리"""
    
    def __init__(self):
        self._tools = {}
        self._load_default_tools()
    
    def _load_default_tools(self):
        """기본 도구들 등록"""
        from strands_tools import (
            calculator, file_read, file_write, shell, 
            http_request, python_repl
        )
        
        self._tools.update({
            "calculator": calculator,
            "file_read": file_read,
            "file_write": file_write,
            "shell": shell,
            "http_request": http_request,
            "python_repl": python_repl
        })
    
    def register_custom_tool(self, name: str, tool_func):
        """커스텀 도구 등록"""
        self._tools[name] = tool_func
    
    def get_tools(self, tool_names: list) -> list:
        """요청된 도구들 반환"""
        return [
            self._tools[name] 
            for name in tool_names 
            if name in self._tools
        ]

# 사용 예시
tool_registry = ToolRegistry()

# 커스텀 도구 등록
@tool
def custom_validator(data: str) -> bool:
    """데이터 유효성 검증"""
    return len(data.strip()) > 0

tool_registry.register_custom_tool("validator", custom_validator)
```

## 🔄 Multi-Agent-Orchestration-Techniques

### 1. 순차 오케스트레이션 (Sequential)

```python
class SequentialOrchestrator:
    """순차적 멀티 에이전트 실행"""
    
    def __init__(self, process_definition: dict):
        self.steps = process_definition["steps"]
        self.agents = {}
        self._build_agents()
    
    def _build_agents(self):
        """각 단계별 에이전트 생성"""
        for step in self.steps:
            self.agents[step["id"]] = create_process_agent(step)
    
    async def execute(self, initial_input: str) -> dict:
        """순차적 실행"""
        context = {"input": initial_input, "history": []}
        
        for step in self.steps:
            step_id = step["id"]
            agent = self.agents[step_id]
            
            # 이전 단계 결과를 현재 단계 입력으로 사용
            step_input = self._build_step_input(context, step)
            
            # 에이전트 실행
            result = await agent.invoke_async(step_input)
            
            # 결과를 컨텍스트에 저장
            context["history"].append({
                "step_id": step_id,
                "input": step_input,
                "output": result.message,
                "timestamp": datetime.now().isoformat()
            })
            
            # 다음 단계를 위한 입력 준비
            context["input"] = result.message
        
        return context
    
    def _build_step_input(self, context: dict, step: dict) -> str:
        """단계별 입력 구성"""
        base_input = context["input"]
        
        # 의존성이 있는 경우 이전 단계 결과 포함
        dependencies = step.get("dependencies", [])
        if dependencies:
            dep_results = [
                h for h in context["history"] 
                if h["step_id"] in dependencies
            ]
            
            dep_context = "\n".join([
                f"단계 '{dep['step_id']}' 결과: {dep['output']}"
                for dep in dep_results
            ])
            
            return f"이전 단계 결과:\n{dep_context}\n\n현재 작업: {base_input}"
        
        return base_input
```

### 2. 병렬 오케스트레이션 (Parallel)

```python
import asyncio
from typing import List, Dict

class ParallelOrchestrator:
    """병렬 멀티 에이전트 실행"""
    
    def __init__(self, process_definition: dict):
        self.process_def = process_definition
        self.dependency_graph = self._build_dependency_graph()
        self.agents = self._build_agents()
    
    def _build_dependency_graph(self) -> Dict[str, List[str]]:
        """의존성 그래프 구성"""
        graph = {}
        for step in self.process_def["steps"]:
            step_id = step["id"]
            dependencies = step.get("dependencies", [])
            graph[step_id] = dependencies
        return graph
    
    async def execute_parallel(self, initial_input: str) -> dict:
        """병렬 실행 관리"""
        completed_steps = set()
        step_results = {}
        
        while len(completed_steps) < len(self.process_def["steps"]):
            # 실행 가능한 단계들 식별
            ready_steps = self._get_ready_steps(completed_steps)
            
            if not ready_steps:
                break  # 데드락 방지
            
            # 병렬 실행
            tasks = []
            for step_id in ready_steps:
                step = next(s for s in self.process_def["steps"] if s["id"] == step_id)
                task = self._execute_step_async(
                    step, initial_input, step_results
                )
                tasks.append((step_id, task))
            
            # 모든 태스크 완료 대기
            for step_id, task in tasks:
                result = await task
                step_results[step_id] = result
                completed_steps.add(step_id)
        
        return {
            "completed_steps": list(completed_steps),
            "results": step_results,
            "execution_summary": self._generate_summary(step_results)
        }
    
    def _get_ready_steps(self, completed_steps: set) -> List[str]:
        """실행 준비된 단계들 반환"""
        ready = []
        
        for step_id, dependencies in self.dependency_graph.items():
            if step_id not in completed_steps:
                # 모든 의존성이 완료되었는지 확인
                if all(dep in completed_steps for dep in dependencies):
                    ready.append(step_id)
        
        return ready
    
    async def _execute_step_async(self, step: dict, base_input: str, 
                                 previous_results: dict) -> dict:
        """개별 단계 비동기 실행"""
        agent = self.agents[step["id"]]
        
        # 의존성 결과를 포함한 입력 구성
        step_input = self._build_contextual_input(
            step, base_input, previous_results
        )
        
        start_time = asyncio.get_event_loop().time()
        result = await agent.invoke_async(step_input)
        end_time = asyncio.get_event_loop().time()
        
        return {
            "step_id": step["id"],
            "input": step_input,
            "output": result.message,
            "execution_time": end_time - start_time,
            "timestamp": datetime.now().isoformat()
        }
```

### 3. 조건부 오케스트레이션 (Conditional)

```python
class ConditionalOrchestrator:
    """조건부 분기를 포함한 멀티 에이전트 실행"""
    
    async def execute_with_conditions(self, process_def: dict, 
                                    initial_input: str) -> dict:
        """조건부 실행 로직"""
        current_step = "start"
        execution_path = []
        context = {"input": initial_input, "variables": {}}
        
        while current_step != "end":
            step = self._find_step(process_def, current_step)
            
            if not step:
                break
            
            # 조건 평가
            if "condition" in step:
                condition_result = await self._evaluate_condition(
                    step["condition"], context
                )
                
                if not condition_result:
                    # 조건 불만족 시 다음 단계로 스킵
                    current_step = step.get("skip_to", "end")
                    continue
            
            # 에이전트 실행
            agent = self.agents[step["id"]]
            result = await agent.invoke_async(context["input"])
            
            # 결과 처리 및 변수 업데이트
            execution_path.append({
                "step_id": step["id"],
                "result": result.message
            })
            
            # 다음 단계 결정
            current_step = self._determine_next_step(step, result, context)
            context["input"] = result.message
        
        return {
            "execution_path": execution_path,
            "final_context": context
        }
    
    async def _evaluate_condition(self, condition: dict, context: dict) -> bool:
        """조건 평가"""
        condition_type = condition.get("type")
        
        if condition_type == "contains_keyword":
            keyword = condition["keyword"]
            return keyword.lower() in context["input"].lower()
        
        elif condition_type == "variable_equals":
            var_name = condition["variable"]
            expected_value = condition["value"]
            return context["variables"].get(var_name) == expected_value
        
        return True
```

## 🎯 베스트 프랙티스

### 1. 에이전트 재사용 패턴

```python
class AgentPool:
    """에이전트 풀을 통한 리소스 최적화"""
    
    def __init__(self, max_agents: int = 10):
        self.max_agents = max_agents
        self.available_agents = []
        self.busy_agents = {}
    
    def get_agent(self, step_config: dict) -> Agent:
        """에이전트 할당"""
        config_hash = self._hash_config(step_config)
        
        # 동일한 설정의 사용 가능한 에이전트 찾기
        for agent in self.available_agents:
            if agent.config_hash == config_hash:
                self.available_agents.remove(agent)
                return agent
        
        # 새 에이전트 생성
        if len(self.busy_agents) < self.max_agents:
            agent = create_process_agent(step_config)
            agent.config_hash = config_hash
            return agent
        
        # 풀이 가득 찬 경우 대기
        raise ResourceExhaustedException("에이전트 풀이 가득 참")
    
    def return_agent(self, agent: Agent):
        """에이전트 반환"""
        # 에이전트 상태 초기화
        agent.conversation_manager.clear()
        self.available_agents.append(agent)
```

### 2. 오류 복구 전략

```python
class ResilientOrchestrator:
    """복원력 있는 오케스트레이션"""
    
    async def execute_with_retry(self, step: dict, input_data: str, 
                               max_retries: int = 3) -> dict:
        """재시도 로직이 포함된 실행"""
        
        for attempt in range(max_retries):
            try:
                agent = self.agents[step["id"]]
                result = await agent.invoke_async(input_data)
                
                # 결과 검증
                if self._validate_result(result, step):
                    return {"success": True, "result": result}
                
            except Exception as e:
                if attempt == max_retries - 1:
                    return {
                        "success": False, 
                        "error": str(e),
                        "attempts": attempt + 1
                    }
                
                # 백오프 대기
                await asyncio.sleep(2 ** attempt)
        
        return {"success": False, "error": "최대 재시도 횟수 초과"}
    
    def _validate_result(self, result, step: dict) -> bool:
        """결과 유효성 검증"""
        validation = step.get("validation", {})
        
        if validation.get("type") == "min_length":
            min_len = validation.get("value", 10)
            return len(result.message) >= min_len
        
        return True
```

이러한 통합 패턴들을 통해 Strands SDK의 강력한 기능을 최대한 활용하면서도 안정적이고 확장 가능한 멀티 에이전트 시스템을 구축할 수 있습니다.