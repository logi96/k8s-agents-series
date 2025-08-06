# K8s 지능형 운영 시스템 - 에이전트 통신

> **K8s 지능형 운영 시스템** - 에이전트 간 통신 및 협력 패턴  
> 멀티 에이전트 시스템의 메시지 전달과 결과 통합 메커니즘

## 📖 문서 네비게이션

- [마스터 오케스트레이터](01-master-orchestrator.md)
- [운영 에이전트](02-ops-agent.md)
- [보안 에이전트](03-security-agent.md)
- [배포 에이전트](04-deployment-agent.md)
- **[에이전트 통신](05-agent-communication.md)** ← 현재 문서

---

## 5. 에이전트 간 통신 아키텍처

### 5.1 통신 패턴 개요

#### **통신 방식별 분류**
```yaml
동기 통신 (Synchronous):
  - 직접 호출: 마스터 → 에이전트 직접 호출
  - 블로킹: 응답 대기 필수
  - 용도: 실시간 쿼리 처리, 즉시 응답 필요

비동기 통신 (Asynchronous):
  - 병렬 처리: 여러 에이전트 동시 실행
  - 논블로킹: 백그라운드 작업
  - 용도: 대용량 분석, 장기 실행 작업

이벤트 기반 (Event-Driven):
  - 메시지 큐: Redis 기반 pub/sub
  - 상태 변화 알림: 에이전트 간 상태 공유
  - 용도: 상태 동기화, 알림 전파
```

#### **통신 계층 구조**
```python
from typing import Dict, List, Any, Optional
from abc import ABC, abstractmethod
import asyncio
import redis.asyncio as redis
from dataclasses import dataclass
from enum import Enum

class MessageType(Enum):
    """메시지 타입 정의"""
    QUERY = "query"
    RESPONSE = "response"
    EVENT = "event"
    NOTIFICATION = "notification"
    STATUS_UPDATE = "status_update"

@dataclass
class AgentMessage:
    """에이전트 간 메시지 구조"""
    id: str
    sender: str
    receiver: str
    message_type: MessageType
    payload: Dict[str, Any]
    timestamp: float
    correlation_id: Optional[str] = None
    priority: int = 0  # 0: normal, 1: high, 2: critical

class CommunicationChannel(ABC):
    """통신 채널 추상 클래스"""
    
    @abstractmethod
    async def send_message(self, message: AgentMessage) -> bool:
        """메시지 전송"""
        pass
    
    @abstractmethod
    async def receive_message(self, timeout: int = 30) -> Optional[AgentMessage]:
        """메시지 수신"""
        pass
    
    @abstractmethod
    async def broadcast(self, message: AgentMessage) -> int:
        """브로드캐스트 메시지 전송"""
        pass
```

### 5.2 마스터 오케스트레이터 라우팅 시스템

#### **에이전트 라우팅 엔진**
```python
class AgentRouter:
    """에이전트 라우팅 및 통신 관리"""
    
    def __init__(self, communication_channels: Dict[str, CommunicationChannel]):
        self.channels = communication_channels
        self.active_agents = {}
        self.message_history = []
        self.logger = get_logger("AgentRouter")
    
    async def route_to_agent(self, 
                           task_types: List[TaskType], 
                           user_query: str,
                           context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """태스크 타입에 따라 적절한 에이전트로 라우팅"""
        routing_tasks = []
        correlation_id = f"route_{uuid.uuid4().hex[:8]}"
        
        # 병렬 실행을 위한 태스크 생성
        for task_type in task_types:
            if task_type in [TaskType.PERFORMANCE, TaskType.COST, TaskType.SCALING]:
                routing_tasks.append(
                    self._execute_ops_agent(user_query, context, correlation_id)
                )
            elif task_type == TaskType.SECURITY:
                routing_tasks.append(
                    self._execute_security_agent(user_query, context, correlation_id)
                )
            elif task_type in [TaskType.DEPLOYMENT, TaskType.ROLLBACK]:
                routing_tasks.append(
                    self._execute_deployment_agent(user_query, context, correlation_id)
                )
        
        # 병렬 에이전트 실행
        self.logger.info("Executing agents in parallel", 
                        agent_count=len(routing_tasks),
                        correlation_id=correlation_id)
        
        results = await asyncio.gather(*routing_tasks, return_exceptions=True)
        
        # 예외 처리 및 결과 정리
        processed_results = []
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                self.logger.error("Agent execution failed", 
                                agent_index=i, 
                                error=str(result),
                                correlation_id=correlation_id)
                processed_results.append({
                    "status": "error",
                    "agent": f"agent_{i}",
                    "error": str(result),
                    "timestamp": time.time()
                })
            else:
                processed_results.append(result)
        
        return processed_results
    
    async def _execute_ops_agent(self, 
                               query: str, 
                               context: Dict[str, Any],
                               correlation_id: str) -> Dict[str, Any]:
        """운영 에이전트 실행"""
        message = AgentMessage(
            id=f"ops_{uuid.uuid4().hex[:8]}",
            sender="master",
            receiver="ops_agent",
            message_type=MessageType.QUERY,
            payload={
                "query": query,
                "context": context,
                "requested_analyses": ["performance", "cost", "scaling"]
            },
            timestamp=time.time(),
            correlation_id=correlation_id
        )
        
        # 메시지 전송
        success = await self.channels["ops"].send_message(message)
        if not success:
            raise Exception("Failed to send message to ops agent")
        
        # 응답 대기
        response = await self.channels["ops"].receive_message(timeout=60)
        if not response:
            raise Exception("Timeout waiting for ops agent response")
        
        return response.payload
    
    async def _execute_security_agent(self, 
                                    query: str, 
                                    context: Dict[str, Any],
                                    correlation_id: str) -> Dict[str, Any]:
        """보안 에이전트 실행"""
        message = AgentMessage(
            id=f"sec_{uuid.uuid4().hex[:8]}",
            sender="master",
            receiver="security_agent",
            message_type=MessageType.QUERY,
            payload={
                "query": query,
                "context": context,
                "scan_types": ["vulnerability", "compliance", "policy"]
            },
            timestamp=time.time(),
            correlation_id=correlation_id
        )
        
        success = await self.channels["security"].send_message(message)
        if not success:
            raise Exception("Failed to send message to security agent")
        
        response = await self.channels["security"].receive_message(timeout=120)
        if not response:
            raise Exception("Timeout waiting for security agent response")
        
        return response.payload
    
    async def _execute_deployment_agent(self, 
                                      query: str,
                                      context: Dict[str, Any],
                                      correlation_id: str) -> Dict[str, Any]:
        """배포 에이전트 실행"""
        message = AgentMessage(
            id=f"deploy_{uuid.uuid4().hex[:8]}",
            sender="master",
            receiver="deployment_agent",
            message_type=MessageType.QUERY,
            payload={
                "query": query,
                "context": context,
                "operations": ["deploy", "rollback", "health_check"]
            },
            timestamp=time.time(),
            correlation_id=correlation_id
        )
        
        success = await self.channels["deployment"].send_message(message)
        if not success:
            raise Exception("Failed to send message to deployment agent")
        
        response = await self.channels["deployment"].receive_message(timeout=180)
        if not response:
            raise Exception("Timeout waiting for deployment agent response")
        
        return response.payload
```

### 5.3 결과 통합 및 합성 시스템

#### **멀티 에이전트 결과 합성기**
```python
class ResultSynthesizer:
    """여러 에이전트 결과를 통합하고 합성"""
    
    def __init__(self, llm_client):
        self.llm_client = llm_client
        self.synthesis_history = []
        self.logger = get_logger("ResultSynthesizer")
    
    async def synthesize_results(self, 
                               results: List[Dict[str, Any]],
                               original_query: str) -> Dict[str, Any]:
        """여러 에이전트 결과를 통합하여 일관된 응답 생성"""
        synthesis_id = f"synth_{uuid.uuid4().hex[:8]}"
        
        # 결과 검증 및 전처리
        valid_results = self._validate_results(results)
        if not valid_results:
            return {
                "status": "error",
                "message": "No valid results to synthesize",
                "synthesis_id": synthesis_id
            }
        
        # 결과 분류 및 우선순위 설정
        categorized_results = self._categorize_results(valid_results)
        
        # LLM을 통한 지능적 합성
        synthesized = await self._llm_synthesis(
            categorized_results, 
            original_query,
            synthesis_id
        )
        
        # 액션 플랜 생성
        action_plan = self._create_action_plan(synthesized)
        
        # 최종 결과 구성
        final_result = {
            "synthesis_id": synthesis_id,
            "status": "success",
            "summary": synthesized["summary"],
            "detailed_analysis": synthesized["analysis"],
            "recommendations": synthesized["recommendations"],
            "action_plan": action_plan,
            "confidence_score": synthesized["confidence"],
            "source_agents": [r.get("agent", "unknown") for r in valid_results],
            "timestamp": time.time()
        }
        
        # 합성 기록 저장
        self.synthesis_history.append({
            "synthesis_id": synthesis_id,
            "input_count": len(valid_results),
            "output_quality": final_result["confidence_score"],
            "timestamp": time.time()
        })
        
        return final_result
    
    def _validate_results(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """결과 유효성 검증"""
        valid_results = []
        
        for result in results:
            if not isinstance(result, dict):
                continue
                
            if result.get("status") == "error":
                self.logger.warning("Skipping error result", error=result.get("error"))
                continue
            
            # 필수 필드 확인
            required_fields = ["status", "summary"]
            if not all(field in result for field in required_fields):
                self.logger.warning("Result missing required fields", 
                                  missing_fields=[f for f in required_fields if f not in result])
                continue
            
            valid_results.append(result)
        
        return valid_results
    
    def _categorize_results(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """결과를 카테고리별로 분류"""
        categories = {
            "performance": [],
            "security": [],
            "deployment": [],
            "cost": [],
            "general": []
        }
        
        for result in results:
            # 에이전트 타입이나 내용을 기반으로 분류
            agent_type = result.get("agent", "").lower()
            summary = result.get("summary", "").lower()
            
            if "ops" in agent_type or any(kw in summary for kw in ["cpu", "memory", "performance"]):
                categories["performance"].append(result)
            elif "security" in agent_type or any(kw in summary for kw in ["vulnerability", "threat", "security"]):
                categories["security"].append(result)
            elif "deploy" in agent_type or any(kw in summary for kw in ["deployment", "rollback", "gitops"]):
                categories["deployment"].append(result)
            elif any(kw in summary for kw in ["cost", "budget", "optimization"]):
                categories["cost"].append(result)
            else:
                categories["general"].append(result)
        
        return categories
    
    async def _llm_synthesis(self, 
                           categorized_results: Dict[str, Any],
                           original_query: str,
                           synthesis_id: str) -> Dict[str, Any]:
        """LLM을 활용한 지능적 결과 합성"""
        
        synthesis_prompt = f"""
        사용자 질문: {original_query}
        
        다음은 여러 전문 에이전트들의 분석 결과입니다:
        
        성능 분석 결과:
        {json.dumps(categorized_results.get('performance', []), ensure_ascii=False, indent=2)}
        
        보안 분석 결과:
        {json.dumps(categorized_results.get('security', []), ensure_ascii=False, indent=2)}
        
        배포 분석 결과:
        {json.dumps(categorized_results.get('deployment', []), ensure_ascii=False, indent=2)}
        
        비용 분석 결과:
        {json.dumps(categorized_results.get('cost', []), ensure_ascii=False, indent=2)}
        
        이 결과들을 종합하여 다음 형식으로 통합 분석을 제공하세요:
        
        1. 핵심 요약 (3-5 문장)
        2. 상세 분석 (각 카테고리별 주요 발견사항)
        3. 우선순위가 반영된 권장사항 (실행 가능한 조치)
        4. 예상 효과 및 리스크
        5. 신뢰도 점수 (1-100)
        
        응답은 JSON 형식으로 제공하세요.
        """
        
        try:
            response = await self.llm_client.generate(
                prompt=synthesis_prompt,
                max_tokens=2000,
                temperature=0.3
            )
            
            return json.loads(response)
        
        except Exception as e:
            self.logger.error("LLM synthesis failed", 
                            synthesis_id=synthesis_id,
                            error=str(e))
            
            # 폴백: 규칙 기반 합성
            return self._rule_based_synthesis(categorized_results)
    
    def _rule_based_synthesis(self, categorized_results: Dict[str, Any]) -> Dict[str, Any]:
        """규칙 기반 폴백 합성"""
        all_summaries = []
        all_recommendations = []
        
        for category, results in categorized_results.items():
            for result in results:
                if result.get("summary"):
                    all_summaries.append(f"[{category.upper()}] {result['summary']}")
                if result.get("recommendations"):
                    all_recommendations.extend(result["recommendations"])
        
        return {
            "summary": "여러 에이전트의 분석을 통합한 결과",
            "analysis": {
                "findings": all_summaries,
                "total_issues": len(all_summaries),
                "categories_analyzed": list(categorized_results.keys())
            },
            "recommendations": all_recommendations[:10],  # 상위 10개만
            "confidence": 75  # 기본 신뢰도
        }
    
    def _create_action_plan(self, synthesized: Dict[str, Any]) -> List[Dict[str, Any]]:
        """실행 가능한 액션 플랜 생성"""
        recommendations = synthesized.get("recommendations", [])
        action_plan = []
        
        for i, rec in enumerate(recommendations[:5]):  # 상위 5개 권장사항
            action_plan.append({
                "priority": i + 1,
                "action": rec,
                "estimated_time": "15-30분",
                "complexity": "medium",
                "risk_level": "low",
                "prerequisites": [],
                "expected_outcome": "시스템 안정성 향상"
            })
        
        return action_plan
```

### 5.4 이벤트 기반 통신 시스템

#### **Redis 기반 메시지 브로커**
```python
class RedisMessageBroker(CommunicationChannel):
    """Redis 기반 메시지 브로커 구현"""
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_url = redis_url
        self.redis_client = None
        self.subscriptions = {}
        self.logger = get_logger("RedisMessageBroker")
    
    async def connect(self):
        """Redis 연결 초기화"""
        self.redis_client = await redis.from_url(self.redis_url)
        await self.redis_client.ping()
        self.logger.info("Connected to Redis message broker")
    
    async def send_message(self, message: AgentMessage) -> bool:
        """메시지 전송"""
        try:
            channel = f"agent:{message.receiver}"
            serialized = json.dumps(asdict(message))
            
            await self.redis_client.lpush(channel, serialized)
            
            # 우선순위 메시지 처리
            if message.priority > 0:
                priority_channel = f"priority:{message.receiver}"
                await self.redis_client.lpush(priority_channel, serialized)
            
            self.logger.debug("Message sent", 
                            receiver=message.receiver,
                            message_id=message.id,
                            priority=message.priority)
            
            return True
            
        except Exception as e:
            self.logger.error("Failed to send message", 
                            error=str(e),
                            message_id=message.id)
            return False
    
    async def receive_message(self, 
                            agent_name: str,
                            timeout: int = 30) -> Optional[AgentMessage]:
        """메시지 수신"""
        try:
            # 우선순위 메시지 먼저 확인
            priority_channel = f"priority:{agent_name}"
            result = await self.redis_client.brpop(priority_channel, timeout=1)
            
            if not result:
                # 일반 메시지 확인
                channel = f"agent:{agent_name}"
                result = await self.redis_client.brpop(channel, timeout=timeout)
            
            if result:
                _, message_data = result
                message_dict = json.loads(message_data)
                return AgentMessage(**message_dict)
            
            return None
            
        except Exception as e:
            self.logger.error("Failed to receive message", 
                            agent_name=agent_name,
                            error=str(e))
            return None
    
    async def broadcast(self, message: AgentMessage) -> int:
        """브로드캐스트 메시지 전송"""
        broadcast_count = 0
        agent_names = ["ops_agent", "security_agent", "deployment_agent"]
        
        for agent_name in agent_names:
            if agent_name != message.sender:  # 자기 자신에게는 전송하지 않음
                broadcast_message = AgentMessage(
                    id=f"{message.id}_broadcast_{agent_name}",
                    sender=message.sender,
                    receiver=agent_name,
                    message_type=message.message_type,
                    payload=message.payload,
                    timestamp=message.timestamp,
                    correlation_id=message.correlation_id,
                    priority=message.priority
                )
                
                if await self.send_message(broadcast_message):
                    broadcast_count += 1
        
        return broadcast_count
    
    async def subscribe_to_events(self, 
                                agent_name: str,
                                event_types: List[str],
                                callback: callable):
        """이벤트 구독"""
        pubsub = self.redis_client.pubsub()
        
        for event_type in event_types:
            channel = f"events:{event_type}"
            await pubsub.subscribe(channel)
        
        self.logger.info("Subscribed to events", 
                        agent_name=agent_name,
                        event_types=event_types)
        
        # 백그라운드에서 이벤트 수신
        asyncio.create_task(
            self._event_listener(pubsub, agent_name, callback)
        )
    
    async def _event_listener(self, 
                            pubsub,
                            agent_name: str,
                            callback: callable):
        """이벤트 리스너"""
        try:
            async for message in pubsub.listen():
                if message["type"] == "message":
                    event_data = json.loads(message["data"])
                    await callback(agent_name, event_data)
                    
        except Exception as e:
            self.logger.error("Event listener error", 
                            agent_name=agent_name,
                            error=str(e))
```

### 5.5 에이전트 상태 동기화

#### **분산 상태 관리자**
```python
class AgentStateManager:
    """에이전트 상태 동기화 및 관리"""
    
    def __init__(self, message_broker: RedisMessageBroker):
        self.broker = message_broker
        self.agent_states = {}
        self.state_history = []
        self.logger = get_logger("AgentStateManager")
    
    async def update_agent_state(self, 
                               agent_name: str,
                               state: Dict[str, Any]):
        """에이전트 상태 업데이트"""
        previous_state = self.agent_states.get(agent_name, {})
        self.agent_states[agent_name] = {
            **state,
            "last_updated": time.time(),
            "status": state.get("status", "unknown")
        }
        
        # 상태 변화 감지
        state_changes = self._detect_state_changes(previous_state, state)
        
        if state_changes:
            # 상태 변화 이벤트 브로드캐스트
            event_message = AgentMessage(
                id=f"state_update_{uuid.uuid4().hex[:8]}",
                sender=agent_name,
                receiver="all",
                message_type=MessageType.STATUS_UPDATE,
                payload={
                    "agent": agent_name,
                    "state_changes": state_changes,
                    "current_state": state,
                    "timestamp": time.time()
                },
                timestamp=time.time()
            )
            
            await self.broker.broadcast(event_message)
            
            self.logger.info("Agent state updated", 
                           agent_name=agent_name,
                           changes=len(state_changes))
    
    def _detect_state_changes(self, 
                            previous: Dict[str, Any],
                            current: Dict[str, Any]) -> List[Dict[str, Any]]:
        """상태 변화 감지"""
        changes = []
        
        # 새로운 키 확인
        for key, value in current.items():
            if key not in previous:
                changes.append({
                    "type": "added",
                    "key": key,
                    "value": value
                })
            elif previous[key] != value:
                changes.append({
                    "type": "changed",
                    "key": key,
                    "old_value": previous[key],
                    "new_value": value
                })
        
        # 삭제된 키 확인
        for key in previous:
            if key not in current:
                changes.append({
                    "type": "removed",
                    "key": key,
                    "old_value": previous[key]
                })
        
        return changes
    
    async def get_system_health(self) -> Dict[str, Any]:
        """전체 시스템 상태 확인"""
        current_time = time.time()
        system_health = {
            "timestamp": current_time,
            "total_agents": len(self.agent_states),
            "healthy_agents": 0,
            "unhealthy_agents": 0,
            "agent_details": {}
        }
        
        for agent_name, state in self.agent_states.items():
            last_updated = state.get("last_updated", 0)
            time_since_update = current_time - last_updated
            
            is_healthy = (
                state.get("status") == "active" and 
                time_since_update < 300  # 5분 이내 업데이트
            )
            
            if is_healthy:
                system_health["healthy_agents"] += 1
            else:
                system_health["unhealthy_agents"] += 1
            
            system_health["agent_details"][agent_name] = {
                "status": state.get("status", "unknown"),
                "last_updated": last_updated,
                "time_since_update": time_since_update,
                "is_healthy": is_healthy,
                "current_tasks": state.get("active_tasks", 0)
            }
        
        return system_health
```

### 5.6 통신 패턴 최적화

#### **성능 최적화된 멀티 에이전트 실행**
```python
class OptimizedAgentExecutor:
    """최적화된 에이전트 실행 관리자"""
    
    def __init__(self, max_concurrent: int = 5):
        self.max_concurrent = max_concurrent
        self.execution_semaphore = asyncio.Semaphore(max_concurrent)
        self.execution_metrics = {
            "total_executions": 0,
            "successful_executions": 0,
            "failed_executions": 0,
            "average_execution_time": 0
        }
        self.logger = get_logger("OptimizedAgentExecutor")
    
    async def execute_agents_with_priority(self, 
                                         agent_tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """우선순위 기반 에이전트 실행"""
        # 우선순위로 정렬 (높은 우선순위 먼저)
        sorted_tasks = sorted(agent_tasks, 
                            key=lambda x: x.get("priority", 0), 
                            reverse=True)
        
        # 배치 실행 그룹 생성
        execution_batches = self._create_execution_batches(sorted_tasks)
        
        all_results = []
        for batch_idx, batch in enumerate(execution_batches):
            self.logger.info("Executing batch", 
                           batch_idx=batch_idx,
                           batch_size=len(batch))
            
            batch_results = await self._execute_batch(batch)
            all_results.extend(batch_results)
        
        return all_results
    
    def _create_execution_batches(self, 
                                tasks: List[Dict[str, Any]]) -> List[List[Dict[str, Any]]]:
        """실행 배치 생성"""
        batches = []
        current_batch = []
        
        for task in tasks:
            # 의존성 확인
            dependencies = task.get("dependencies", [])
            
            # 의존성이 있는 경우 새 배치 시작
            if dependencies and current_batch:
                batches.append(current_batch)
                current_batch = [task]
            else:
                current_batch.append(task)
                
                # 최대 동시 실행 수 확인
                if len(current_batch) >= self.max_concurrent:
                    batches.append(current_batch)
                    current_batch = []
        
        if current_batch:
            batches.append(current_batch)
        
        return batches
    
    async def _execute_batch(self, 
                           batch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """배치 실행"""
        async def execute_single_task(task):
            async with self.execution_semaphore:
                start_time = time.time()
                
                try:
                    result = await self._execute_agent_task(task)
                    execution_time = time.time() - start_time
                    
                    # 메트릭 업데이트
                    self.execution_metrics["successful_executions"] += 1
                    self._update_average_execution_time(execution_time)
                    
                    return {
                        **result,
                        "execution_time": execution_time,
                        "task_id": task.get("task_id")
                    }
                    
                except Exception as e:
                    execution_time = time.time() - start_time
                    self.execution_metrics["failed_executions"] += 1
                    
                    self.logger.error("Task execution failed", 
                                    task_id=task.get("task_id"),
                                    error=str(e),
                                    execution_time=execution_time)
                    
                    return {
                        "status": "error",
                        "error": str(e),
                        "execution_time": execution_time,
                        "task_id": task.get("task_id")
                    }
                finally:
                    self.execution_metrics["total_executions"] += 1
        
        # 배치 내 모든 태스크 병렬 실행
        results = await asyncio.gather(
            *[execute_single_task(task) for task in batch],
            return_exceptions=True
        )
        
        return [r for r in results if not isinstance(r, Exception)]
    
    def _update_average_execution_time(self, execution_time: float):
        """평균 실행 시간 업데이트"""
        current_avg = self.execution_metrics["average_execution_time"]
        total_successful = self.execution_metrics["successful_executions"]
        
        if total_successful == 1:
            self.execution_metrics["average_execution_time"] = execution_time
        else:
            # 이동 평균 계산
            self.execution_metrics["average_execution_time"] = (
                (current_avg * (total_successful - 1) + execution_time) / total_successful
            )
```

---

## 다음 단계

에이전트 통신 시스템을 완료했다면, 이제 MCP 통합 패턴과 래퍼 구현을 살펴보세요.

**[MCP 통합 문서 →](../mcp-integration/01-kom-sdk-integration.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: 시스템 아키텍트, 백엔드 개발자, DevOps 엔지니어
- **필수 배경 지식**: 분산 시스템, 메시지 큐, 비동기 프로그래밍, Redis
- **예상 읽기 시간**: 20분