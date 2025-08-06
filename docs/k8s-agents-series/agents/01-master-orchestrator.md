# K8s 지능형 운영 시스템 - 마스터 오케스트레이터

> **K8s 지능형 운영 시스템** - 마스터 오케스트레이터 구현  
> 자연어 쿼리 처리 및 에이전트 조율의 핵심 컴포넌트

## 📖 문서 네비게이션

**에이전트 시스템**
- **[마스터 오케스트레이터](01-master-orchestrator.md)** ← 현재 문서
- [운영 에이전트](02-ops-agent.md)
- [보안 에이전트](03-security-agent.md)
- [배포 에이전트](04-deployment-agent.md)
- [에이전트 통신](05-agent-communication.md)

---

## 2. 마스터 에이전트 구현

### 2.1 마스터 오케스트레이터 개요

마스터 오케스트레이터는 K8s Intelligent Operations System의 두뇌 역할을 담당합니다. 사용자의 자연어 쿼리를 받아 의도를 분석하고, 적절한 전문 에이전트에게 작업을 분배하며, 최종 결과를 통합하여 실행 가능한 형태로 제공합니다.

#### **핵심 책임**
- **자연어 처리**: 사용자 쿼리의 의도 분석 및 분류
- **작업 분배**: 적절한 전문 에이전트로 작업 라우팅
- **결과 통합**: 다중 에이전트 결과의 종합 분석
- **액션 플랜**: 실행 가능한 해결책 및 명령어 생성

### 2.2 아키텍처 설계

#### **클래스 구조**

```python
# agents/master/src/orchestrator.py
from strands_agents import Agent, AgentConfig
from typing import List, Dict, Any, Optional
from enum import Enum
import asyncio
import uuid

class TaskType(Enum):
    """지원되는 작업 유형"""
    PERFORMANCE = "performance"
    COST = "cost" 
    SECURITY = "security"
    DEPLOYMENT = "deployment"
    TROUBLESHOOTING = "troubleshooting"
    SCALING = "scaling"
    MONITORING = "monitoring"
    GENERAL = "general"

class MasterOrchestrator(Agent):
    """마스터 오케스트레이터 메인 클래스"""
    
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        self.task_classifier = TaskClassifier()
        self.result_synthesizer = ResultSynthesizer()
        self.action_planner = ActionPlanner()
        
        # 전문 에이전트들
        self.ops_agent = None  # 운영 에이전트
        self.security_agent = None  # 보안 에이전트
        self.deployment_agent = None  # 배포 에이전트
        
        # 세션 관리
        self.session_id = str(uuid.uuid4())
        self.conversation_history = []
        
        self.logger.info("Master Orchestrator initialized", 
                        session_id=self.session_id)
    
    async def process(self, user_query: str, context: Dict = None) -> str:
        """메인 쿼리 처리 메서드"""
        request_id = uuid.uuid4().hex[:8]
        
        self.logger.info("Processing query",
                        request_id=request_id,
                        query=user_query[:100],
                        session_id=self.session_id)
        
        try:
            # 1. 작업 분류
            task_types = await self.classify_task(user_query, context)
            
            # 2. 컨텍스트 추출
            extracted_context = await self.extract_context(user_query, context)
            
            # 3. 에이전트 라우팅
            results = await self.route_to_agent(task_types, user_query, extracted_context)
            
            # 4. 결과 종합
            synthesized = self.synthesize_results(results)
            
            # 5. 액션 플랜 생성
            action_plan = self.create_action_plan(synthesized)
            
            # 6. 대화 히스토리 저장
            self.conversation_history.append({
                "query": user_query,
                "task_types": [t.value for t in task_types],
                "response": action_plan,
                "timestamp": datetime.now().isoformat()
            })
            
            self.logger.info("Query processed successfully",
                           request_id=request_id,
                           task_types=[t.value for t in task_types],
                           response_length=len(action_plan))
            
            return action_plan
            
        except Exception as e:
            self.logger.error("Query processing failed",
                            request_id=request_id,
                            error=str(e),
                            error_type=type(e).__name__)
            
            return self.generate_error_response(str(e))
```

### 2.3 의도 분류 시스템 (Task Classification)

#### **TaskClassifier 구현**

```python
# agents/master/src/task_classifier.py
import re
from typing import List, Dict, Any
from dataclasses import dataclass

@dataclass
class ClassificationRule:
    """분류 규칙 정의"""
    task_type: TaskType
    keywords: List[str]
    patterns: List[str]
    priority: int = 1
    context_requirements: List[str] = None

class TaskClassifier:
    """자연어 쿼리 의도 분류기"""
    
    def __init__(self):
        self.rules = self._load_classification_rules()
        self.llm_client = self._init_llm_client()
        
    def _load_classification_rules(self) -> List[ClassificationRule]:
        """분류 규칙 정의"""
        return [
            # 성능 관련
            ClassificationRule(
                task_type=TaskType.PERFORMANCE,
                keywords=["성능", "느림", "지연", "CPU", "메모리", "응답시간", "병목", 
                         "performance", "slow", "latency", "bottleneck"],
                patterns=[
                    r"(.+)가?\s*(느려|지연|병목)",
                    r"CPU|메모리\s*사용률",
                    r"response\s*time",
                    r"performance\s*(issue|problem)"
                ],
                priority=2
            ),
            
            # 비용 관련
            ClassificationRule(
                task_type=TaskType.COST,
                keywords=["비용", "절감", "최적화", "요금", "cost", "save", "optimize", "expensive"],
                patterns=[
                    r"비용\s*(절감|최적화|줄)",
                    r"cost\s*(saving|optimization|reduce)",
                    r"돈\s*(아끼|절약)"
                ],
                priority=2
            ),
            
            # 보안 관련
            ClassificationRule(
                task_type=TaskType.SECURITY,
                keywords=["보안", "취약점", "스캔", "CVE", "security", "vulnerability", 
                         "scan", "threat"],
                patterns=[
                    r"보안\s*(취약점|스캔|검사)",
                    r"vulnerability\s*(scan|check)",
                    r"security\s*(audit|assessment)"
                ],
                priority=3
            ),
            
            # 스케일링 관련
            ClassificationRule(
                task_type=TaskType.SCALING,
                keywords=["스케일", "확장", "축소", "scale", "autoscale", "HPA", "VPA"],
                patterns=[
                    r"스케일\s*(링|아웃|인)",
                    r"scale\s*(up|down|out)",
                    r"auto\s*scal"
                ],
                priority=2
            ),
            
            # 배포 관련
            ClassificationRule(
                task_type=TaskType.DEPLOYMENT,
                keywords=["배포", "deploy", "rollback", "rollout", "release"],
                patterns=[
                    r"배포\s*(상태|진행|실패)",
                    r"deploy(ment)?\s*(status|failed|success)",
                    r"roll(back|out)"
                ],
                priority=2
            ),
            
            # 문제해결 관련
            ClassificationRule(
                task_type=TaskType.TROUBLESHOOTING,
                keywords=["문제", "오류", "에러", "실패", "장애", "error", "fail", "issue", 
                         "problem", "crash"],
                patterns=[
                    r"(에러|오류|문제)\s*발생",
                    r"fail(ed|ure|ing)",
                    r"crash(ed|ing)",
                    r"문제\s*(해결|분석)"
                ],
                priority=3
            )
        ]
    
    async def classify_task(self, query: str, context: Dict = None) -> List[TaskType]:
        """쿼리 분류 메인 메서드"""
        # 1. 규칙 기반 분류
        rule_based_types = self._rule_based_classification(query)
        
        # 2. LLM 기반 분류 (백업 및 검증)
        llm_based_types = await self._llm_based_classification(query, context)
        
        # 3. 결과 통합
        final_types = self._merge_classifications(rule_based_types, llm_based_types)
        
        # 4. 기본값 처리
        if not final_types:
            final_types = [TaskType.GENERAL]
            
        return final_types
    
    def _rule_based_classification(self, query: str) -> List[TaskType]:
        """규칙 기반 분류"""
        query_lower = query.lower()
        matches = []
        
        for rule in self.rules:
            score = 0
            
            # 키워드 매칭
            for keyword in rule.keywords:
                if keyword.lower() in query_lower:
                    score += 1
            
            # 패턴 매칭
            for pattern in rule.patterns:
                if re.search(pattern, query_lower):
                    score += 2
            
            if score > 0:
                matches.append((rule.task_type, score * rule.priority))
        
        # 점수 기준 정렬 및 임계값 적용
        matches.sort(key=lambda x: x[1], reverse=True)
        threshold = max(matches[0][1] * 0.6, 1) if matches else 1
        
        return [match[0] for match in matches if match[1] >= threshold]
    
    async def _llm_based_classification(self, query: str, context: Dict = None) -> List[TaskType]:
        """LLM 기반 분류 (더 정확한 의도 파악)"""
        system_prompt = """
        You are a Kubernetes operations assistant. Classify the user's query into one or more of these categories:
        - PERFORMANCE: Performance analysis, bottlenecks, resource usage
        - COST: Cost optimization, resource efficiency, savings
        - SECURITY: Vulnerability scanning, security policies, compliance
        - DEPLOYMENT: Deployment status, rollbacks, releases
        - TROUBLESHOOTING: Error diagnosis, problem solving, debugging
        - SCALING: Auto-scaling, manual scaling, capacity planning
        - MONITORING: Metrics viewing, alerting, dashboards
        - GENERAL: General queries not fitting other categories
        
        Respond with a JSON array of applicable categories.
        """
        
        user_prompt = f"""
        Query: "{query}"
        Context: {context or "None"}
        
        Classify this query and return applicable categories as a JSON array.
        """
        
        try:
            response = await self.llm_client.generate_response(
                system_prompt, user_prompt
            )
            
            # JSON 파싱 및 TaskType 변환
            import json
            categories = json.loads(response)
            return [TaskType(cat.lower()) for cat in categories if cat.lower() in [t.value for t in TaskType]]
            
        except Exception as e:
            self.logger.warning("LLM classification failed", error=str(e))
            return []
    
    def _merge_classifications(self, rule_based: List[TaskType], llm_based: List[TaskType]) -> List[TaskType]:
        """규칙 기반과 LLM 기반 분류 결과 통합"""
        # 두 결과의 교집합 우선 (높은 확신도)
        intersection = list(set(rule_based) & set(llm_based))
        if intersection:
            return intersection
        
        # 교집합이 없으면 규칙 기반 우선 (빠르고 예측 가능)
        if rule_based:
            return rule_based
        
        # 규칙 기반 결과가 없으면 LLM 기반 사용
        return llm_based
```

### 2.4 컨텍스트 추출 시스템

#### **컨텍스트 정보 추출**

```python
# agents/master/src/context_extractor.py
import re
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

@dataclass
class ExtractedContext:
    """추출된 컨텍스트 정보"""
    namespace: Optional[str] = None
    resource_type: Optional[str] = None
    resource_name: Optional[str] = None
    time_range: Optional[str] = None
    severity: Optional[str] = None
    environment: Optional[str] = None
    labels: Dict[str, str] = None
    additional_params: Dict[str, Any] = None

class ContextExtractor:
    """쿼리에서 컨텍스트 정보 추출"""
    
    def __init__(self):
        self.patterns = self._load_extraction_patterns()
    
    def _load_extraction_patterns(self) -> Dict[str, List[str]]:
        """추출 패턴 정의"""
        return {
            'namespace': [
                r'네임스페이스\s+([a-zA-Z0-9-]+)',
                r'namespace\s+([a-zA-Z0-9-]+)',
                r'ns\s+([a-zA-Z0-9-]+)',
                r'([a-zA-Z0-9-]+)\s*네임스페이스',
                r'([a-zA-Z0-9-]+)\s*(환경|env)'
            ],
            
            'resource_type': [
                r'(pod|pods|파드)s?\b',
                r'(deployment|deployments|배포)s?\b',
                r'(service|services|서비스)s?\b',
                r'(node|nodes|노드)s?\b',
                r'(pvc|persistentvolumeclaim)s?\b'
            ],
            
            'resource_name': [
                r'([a-zA-Z0-9-]+)\s*(pod|deployment|service)',
                r'(pod|deployment|service)\s+([a-zA-Z0-9-]+)',
                r'이름이?\s+([a-zA-Z0-9-]+)'
            ],
            
            'time_range': [
                r'최근\s+(\d+)\s*(분|시간|일)',
                r'지난\s+(\d+)\s*(분|시간|일)',
                r'last\s+(\d+)\s*(minutes?|hours?|days?)',
                r'(\d+)[mhd]\b'
            ],
            
            'environment': [
                r'(production|prod|프로덕션|운영)',
                r'(development|dev|개발)',
                r'(staging|stage|스테이징)',
                r'(test|testing|테스트)'
            ]
        }
    
    async def extract_context(self, query: str, existing_context: Dict = None) -> ExtractedContext:
        """컨텍스트 추출 메인 메서드"""
        context = ExtractedContext()
        
        # 기존 컨텍스트 병합
        if existing_context:
            for key, value in existing_context.items():
                if hasattr(context, key):
                    setattr(context, key, value)
        
        # 패턴 기반 추출
        for field, patterns in self.patterns.items():
            extracted = self._extract_field(query, patterns)
            if extracted and not getattr(context, field):
                setattr(context, field, extracted)
        
        # 라벨 추출
        context.labels = self._extract_labels(query)
        
        # 추가 파라미터 추출
        context.additional_params = self._extract_additional_params(query)
        
        return context
    
    def _extract_field(self, query: str, patterns: List[str]) -> Optional[str]:
        """특정 필드 추출"""
        for pattern in patterns:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                # 그룹이 있으면 첫 번째 그룹, 없으면 전체 매치
                return match.group(1) if match.groups() else match.group(0)
        return None
    
    def _extract_labels(self, query: str) -> Dict[str, str]:
        """라벨 추출"""
        labels = {}
        
        # app=nginx 형태
        label_pattern = r'([a-zA-Z][a-zA-Z0-9]*)\s*=\s*([a-zA-Z0-9-]+)'
        matches = re.findall(label_pattern, query)
        
        for key, value in matches:
            labels[key] = value
        
        return labels
    
    def _extract_additional_params(self, query: str) -> Dict[str, Any]:
        """추가 파라미터 추출"""
        params = {}
        
        # 임계값 추출
        threshold_pattern = r'(\d+)%?\s*(이상|초과|over|above)'
        match = re.search(threshold_pattern, query)
        if match:
            params['threshold'] = int(match.group(1))
        
        # 개수 제한
        limit_pattern = r'(\d+)개?\s*(까지|only|limit)'
        match = re.search(limit_pattern, query)
        if match:
            params['limit'] = int(match.group(1))
        
        # 정렬 기준
        if '높은' in query or 'high' in query.lower():
            params['sort_order'] = 'desc'
        elif '낮은' in query or 'low' in query.lower():
            params['sort_order'] = 'asc'
        
        return params
```

### 2.5 에이전트 라우팅 시스템

#### **Agent Router 구현**

```python
# agents/master/src/agent_router.py
import asyncio
from typing import List, Dict, Any
from concurrent.futures import ThreadPoolExecutor

class AgentRouter:
    """에이전트 라우팅 및 작업 분배"""
    
    def __init__(self, orchestrator):
        self.orchestrator = orchestrator
        self.executor = ThreadPoolExecutor(max_workers=3)
        
    async def route_to_agent(self, task_types: List[TaskType], 
                           query: str, context: ExtractedContext) -> List[Dict[str, Any]]:
        """작업을 적절한 에이전트로 라우팅"""
        
        # 에이전트 매핑
        agent_mapping = {
            TaskType.PERFORMANCE: self.orchestrator.ops_agent,
            TaskType.COST: self.orchestrator.ops_agent,
            TaskType.SCALING: self.orchestrator.ops_agent,
            TaskType.SECURITY: self.orchestrator.security_agent,
            TaskType.DEPLOYMENT: self.orchestrator.deployment_agent,
            TaskType.TROUBLESHOOTING: self._get_best_troubleshooting_agent,
            TaskType.MONITORING: self.orchestrator.ops_agent,
        }
        
        # 병렬 처리를 위한 태스크 생성
        tasks = []
        for task_type in task_types:
            agent = agent_mapping.get(task_type)
            if agent:
                if callable(agent):  # 동적 에이전트 선택
                    agent = agent(task_type, context)
                
                if agent:
                    task = self._create_agent_task(agent, task_type, query, context)
                    tasks.append(task)
        
        # 병렬 실행
        if tasks:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # 예외 처리 및 결과 정리
            processed_results = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    self.orchestrator.logger.error(
                        f"Agent task failed: {task_types[i]}", 
                        error=str(result)
                    )
                    processed_results.append({
                        "task_type": task_types[i].value,
                        "status": "error",
                        "error": str(result),
                        "agent": "unknown"
                    })
                else:
                    processed_results.append(result)
            
            return processed_results
        
        return []
    
    async def _create_agent_task(self, agent, task_type: TaskType, 
                               query: str, context: ExtractedContext) -> Dict[str, Any]:
        """개별 에이전트 작업 생성"""
        try:
            # 에이전트별 컨텍스트 변환
            agent_context = self._convert_context_for_agent(context, task_type)
            
            # 에이전트 쿼리 실행
            result = await agent.process(query, agent_context)
            
            return {
                "task_type": task_type.value,
                "status": "success",
                "agent": agent.__class__.__name__,
                "result": result,
                "context": agent_context
            }
            
        except Exception as e:
            return {
                "task_type": task_type.value,
                "status": "error",
                "agent": agent.__class__.__name__,
                "error": str(e),
                "context": context
            }
    
    def _get_best_troubleshooting_agent(self, task_type: TaskType, 
                                      context: ExtractedContext):
        """문제해결을 위한 최적 에이전트 선택"""
        # 컨텍스트 기반 에이전트 선택 로직
        if context.resource_type in ['deployment', 'pod']:
            return self.orchestrator.ops_agent
        elif 'security' in context.additional_params.get('keywords', []):
            return self.orchestrator.security_agent
        else:
            return self.orchestrator.ops_agent
    
    def _convert_context_for_agent(self, context: ExtractedContext, 
                                 task_type: TaskType) -> Dict[str, Any]:
        """에이전트별 컨텍스트 변환"""
        base_context = {
            "namespace": context.namespace,
            "resource_type": context.resource_type,
            "resource_name": context.resource_name,
            "time_range": context.time_range,
            "labels": context.labels or {},
            "task_type": task_type.value
        }
        
        # 태스크 타입별 특화 컨텍스트
        if task_type == TaskType.PERFORMANCE:
            base_context.update({
                "metrics_focus": ["cpu", "memory", "network"],
                "analysis_depth": "detailed"
            })
        elif task_type == TaskType.SECURITY:
            base_context.update({
                "scan_depth": "comprehensive",
                "compliance_framework": "cis"
            })
        elif task_type == TaskType.COST:
            base_context.update({
                "optimization_target": "cost_efficiency",
                "recommendation_level": "aggressive"
            })
        
        # 추가 파라미터 병합
        if context.additional_params:
            base_context.update(context.additional_params)
        
        return base_context
```

### 2.6 결과 통합 시스템

#### **Result Synthesizer 구현**

```python
# agents/master/src/result_synthesizer.py
from typing import List, Dict, Any
from dataclasses import dataclass

@dataclass
class SynthesizedResult:
    """통합된 결과"""
    status: str
    summary: List[str]
    recommendations: List[Dict[str, Any]]
    actions: List[Dict[str, Any]]
    priority: str
    confidence: float
    related_resources: List[str] = None
    warnings: List[str] = None

class ResultSynthesizer:
    """다중 에이전트 결과 통합"""
    
    def synthesize_results(self, agent_results: List[Dict[str, Any]]) -> SynthesizedResult:
        """결과 통합 메인 메서드"""
        if not agent_results:
            return self._create_empty_result()
        
        # 성공한 결과만 필터링
        successful_results = [r for r in agent_results if r.get("status") == "success"]
        failed_results = [r for r in agent_results if r.get("status") != "success"]
        
        if not successful_results:
            return self._create_error_result(failed_results)
        
        # 결과 통합
        summary = self._synthesize_summary(successful_results)
        recommendations = self._synthesize_recommendations(successful_results)
        actions = self._synthesize_actions(successful_results)
        priority = self._determine_priority(successful_results)
        confidence = self._calculate_confidence(successful_results, failed_results)
        warnings = self._generate_warnings(failed_results)
        
        return SynthesizedResult(
            status="success",
            summary=summary,
            recommendations=recommendations,
            actions=actions,
            priority=priority,
            confidence=confidence,
            warnings=warnings
        )
    
    def _synthesize_summary(self, results: List[Dict[str, Any]]) -> List[str]:
        """요약 정보 통합"""
        summaries = []
        
        for result in results:
            agent_name = result.get("agent", "Unknown")
            task_type = result.get("task_type", "general")
            result_data = result.get("result", {})
            
            if isinstance(result_data, dict) and "summary" in result_data:
                summary_text = f"**{task_type.title()} 분석 ({agent_name})**:\n{result_data['summary']}"
                summaries.append(summary_text)
            elif isinstance(result_data, str):
                summary_text = f"**{task_type.title()} ({agent_name})**:\n{result_data[:200]}..."
                summaries.append(summary_text)
        
        return summaries
    
    def _synthesize_recommendations(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """권장사항 통합"""
        all_recommendations = []
        
        for result in results:
            result_data = result.get("result", {})
            task_type = result.get("task_type", "general")
            
            if isinstance(result_data, dict) and "recommendations" in result_data:
                recommendations = result_data["recommendations"]
                if isinstance(recommendations, list):
                    for rec in recommendations:
                        if isinstance(rec, dict):
                            rec["source"] = task_type
                            rec["agent"] = result.get("agent")
                        all_recommendations.append(rec)
        
        # 중복 제거 및 우선순위 정렬
        return self._deduplicate_and_prioritize(all_recommendations)
    
    def _synthesize_actions(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """실행 액션 통합"""
        all_actions = []
        
        for result in results:
            result_data = result.get("result", {})
            task_type = result.get("task_type", "general")
            
            if isinstance(result_data, dict) and "actions" in result_data:
                actions = result_data["actions"]
                if isinstance(actions, list):
                    for action in actions:
                        if isinstance(action, dict):
                            action["source"] = task_type
                            action["agent"] = result.get("agent")
                        all_actions.append(action)
        
        # 의존성 기반 정렬
        return self._sort_actions_by_dependency(all_actions)
    
    def _determine_priority(self, results: List[Dict[str, Any]]) -> str:
        """우선순위 결정"""
        priority_weights = {
            "security": 5,
            "troubleshooting": 4,
            "performance": 3,
            "deployment": 2,
            "cost": 1,
            "monitoring": 1
        }
        
        max_priority = 0
        for result in results:
            task_type = result.get("task_type", "general")
            weight = priority_weights.get(task_type, 1)
            
            # 결과 내용 기반 우선순위 조정
            result_data = result.get("result", {})
            if isinstance(result_data, dict):
                if "critical" in str(result_data).lower():
                    weight += 2
                elif "warning" in str(result_data).lower():
                    weight += 1
            
            max_priority = max(max_priority, weight)
        
        if max_priority >= 4:
            return "critical"
        elif max_priority >= 3:
            return "high"
        elif max_priority >= 2:
            return "medium"
        else:
            return "low"
    
    def _calculate_confidence(self, successful_results: List[Dict], 
                            failed_results: List[Dict]) -> float:
        """신뢰도 계산"""
        total_agents = len(successful_results) + len(failed_results)
        if total_agents == 0:
            return 0.0
        
        success_rate = len(successful_results) / total_agents
        
        # 결과 일관성 검사
        consistency_score = self._check_result_consistency(successful_results)
        
        # 종합 신뢰도
        confidence = (success_rate * 0.7) + (consistency_score * 0.3)
        return min(confidence, 1.0)
    
    def _check_result_consistency(self, results: List[Dict]) -> float:
        """결과 일관성 검사"""
        if len(results) <= 1:
            return 1.0
        
        # 간단한 일관성 검사 (키워드 기반)
        common_keywords = []
        for result in results:
            result_text = str(result.get("result", "")).lower()
            keywords = re.findall(r'\b\w+\b', result_text)
            common_keywords.extend(keywords)
        
        # 공통 키워드 비율
        if not common_keywords:
            return 0.5
        
        keyword_counts = {}
        for keyword in common_keywords:
            keyword_counts[keyword] = keyword_counts.get(keyword, 0) + 1
        
        # 여러 결과에서 공통으로 나타나는 키워드 비율
        common_count = sum(1 for count in keyword_counts.values() if count > 1)
        total_unique = len(keyword_counts)
        
        return common_count / total_unique if total_unique > 0 else 0.5
```

### 2.7 액션 플랜 생성

#### **Action Planner 구현**

```python
# agents/master/src/action_planner.py
from typing import List, Dict, Any
import json

class ActionPlanner:
    """실행 가능한 액션 플랜 생성"""
    
    def create_action_plan(self, synthesized_result: SynthesizedResult) -> str:
        """액션 플랜 생성 메인 메서드"""
        
        # 상태에 따른 응답 생성
        if synthesized_result.status == "error":
            return self._create_error_response(synthesized_result)
        
        # 우선순위에 따른 응답 형태 결정
        if synthesized_result.priority in ["critical", "high"]:
            return self._create_urgent_response(synthesized_result)
        else:
            return self._create_standard_response(synthesized_result)
    
    def _create_urgent_response(self, result: SynthesizedResult) -> str:
        """긴급 상황 응답"""
        response_parts = []
        
        # 🚨 긴급 알림
        response_parts.append("🚨 **긴급 상황 감지**")
        response_parts.append("")
        
        # 현재 상황 요약
        response_parts.append("## 📊 현재 상태 분석")
        for summary in result.summary:
            response_parts.append(f"- {summary}")
        response_parts.append("")
        
        # 즉시 실행 가능한 액션
        if result.actions:
            response_parts.append("## ⚡ 즉시 실행 권장")
            for i, action in enumerate(result.actions[:3], 1):
                response_parts.append(f"### {i}. {action.get('description', '액션')}")
                if 'command' in action:
                    response_parts.append(f"```bash\n{action['command']}\n```")
                if 'explanation' in action:
                    response_parts.append(f"💡 {action['explanation']}")
                response_parts.append("")
        
        # 경고사항
        if result.warnings:
            response_parts.append("## ⚠️ 주의사항")
            for warning in result.warnings:
                response_parts.append(f"- {warning}")
            response_parts.append("")
        
        return "\\n".join(response_parts)
    
    def _create_standard_response(self, result: SynthesizedResult) -> str:
        """표준 응답"""
        response_parts = []
        
        # 헤더
        response_parts.append("## 🔍 분석 결과")
        response_parts.append("")
        
        # 현재 상태
        response_parts.append("### 📊 현재 상태 분석")
        for summary in result.summary:
            response_parts.append(f"- {summary}")
        response_parts.append("")
        
        # 권장 조치
        if result.recommendations:
            response_parts.append("### 💡 권장 조치사항")
            for i, rec in enumerate(result.recommendations, 1):
                response_parts.append(f"{i}. **{rec.get('type', '일반')} 최적화**")
                response_parts.append(f"   - {rec.get('description', '')}")
                if 'impact' in rec:
                    response_parts.append(f"   - 예상 효과: {rec['impact']}")
            response_parts.append("")
        
        # 실행 명령어
        if result.actions:
            response_parts.append("### 🚀 실행 가능한 명령어")
            for i, action in enumerate(result.actions, 1):
                response_parts.append(f"**{i}. {action.get('description', '액션')}**")
                if 'command' in action:
                    response_parts.append(f"```bash\n{action['command']}\n```")
                if 'explanation' in action:
                    response_parts.append(f"{action['explanation']}")
                response_parts.append("")
        
        # 신뢰도 및 추가 정보
        confidence_emoji = "🟢" if result.confidence > 0.8 else "🟡" if result.confidence > 0.6 else "🔴"
        response_parts.append(f"### 📈 분석 신뢰도: {confidence_emoji} {result.confidence:.0%}")
        
        if result.warnings:
            response_parts.append("")
            response_parts.append("### ⚠️ 참고사항")
            for warning in result.warnings:
                response_parts.append(f"- {warning}")
        
        return "\\n".join(response_parts)
    
    def _create_error_response(self, result: SynthesizedResult) -> str:
        """에러 응답"""
        return f"""
## ❌ 분석 중 오류 발생

죄송합니다. 요청을 처리하는 중 문제가 발생했습니다.

### 📋 오류 정보
{chr(10).join(result.warnings or ['일시적인 시스템 오류가 발생했습니다.'])}

### 🔄 권장 조치
1. 잠시 후 다시 시도해보세요
2. 더 구체적인 정보를 포함해서 다시 질문해주세요
3. 문제가 지속되면 시스템 관리자에게 문의하세요

신뢰도: 🔴 {result.confidence:.0%}
"""
```

---

## 다음 단계

마스터 오케스트레이터의 구현을 확인했다면, 다음 문서에서 실제 작업을 수행하는 전문 에이전트들을 살펴보세요.

**[운영 에이전트 →](02-ops-agent.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: AI 엔지니어, 백엔드 개발자, 시스템 아키텍트
- **필수 배경 지식**: Python, 비동기 프로그래밍, AI 에이전트 패턴
- **예상 읽기 시간**: 20분