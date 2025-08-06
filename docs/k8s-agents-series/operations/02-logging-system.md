# K8s 지능형 운영 시스템 - 로깅 시스템

> **K8s 지능형 운영 시스템** - 구조화된 로깅 및 로그 분석 시스템  
> structlog 기반 고급 로깅, 컨텍스트 추적, 로그 분석 자동화

## 📖 문서 네비게이션

- [모니터링 설정](01-monitoring-setup.md)
- **[로깅 시스템](02-logging-system.md)** ← 현재 문서
- [알림 시스템](03-alerting-system.md)
- [성능 메트릭](04-performance-metrics.md)
- [운영 절차](05-operational-procedures.md)

---

## 1. 로깅 아키텍처 개요

### 1.1 로깅 스택 구성

```yaml
로깅 시스템 구성:

로그 생성:
  - structlog: 구조화된 로깅 라이브러리
  - 컨텍스트 바인딩: 요청별 추적 정보
  - JSON 형식: 프로덕션 환경 구조화
  - 개발자 친화적: 컬러풀한 콘솔 출력

로그 수집:
  - Fluentbit MCP: 실시간 로그 분석 (v2.1)
  - Kubernetes logs: Pod 로그 통합
  - 자동 패턴 인식: 에러 패턴 탐지
  - 실시간 알림: 심각한 로그 이벤트

로그 저장:
  - Elasticsearch: 로그 검색 및 분석
  - 장기 보관: 압축된 아카이브
  - 인덱싱: 빠른 검색 최적화
  - 백업: 자동화된 백업 전략

로그 분석:
  - Kibana: 시각화 및 대시보드
  - 자동 분석: AI 기반 패턴 탐지
  - 알림 연동: 실시간 이상 징후 감지
  - 트렌드 분석: 장기 로그 패턴 분석
```

### 1.2 로깅 레벨 체계

```yaml
로깅 레벨 정의:

TRACE (개발용):
  - 매우 상세한 디버깅 정보
  - 함수 호출 추적
  - 변수 상태 변화
  - 성능에 민감한 구간

DEBUG:
  - 디버깅 정보
  - 주요 변수 값
  - 조건문 분기 정보
  - 외부 호출 세부사항

INFO:
  - 일반적인 정보성 메시지
  - 요청 처리 시작/완료
  - 설정 로드 정보
  - 비즈니스 로직 진행 상황

WARNING:
  - 잠재적 문제 상황
  - 복구 가능한 에러
  - 성능 저하 징후
  - 설정 문제

ERROR:
  - 처리 실패 상황
  - 예외 발생
  - 외부 서비스 연결 실패
  - 비즈니스 로직 에러

CRITICAL:
  - 시스템 심각한 장애
  - 서비스 중단 상황
  - 데이터 손실 위험
  - 즉시 대응 필요
```

---

## 2. 구조화된 로깅 구현

### 2.1 로깅 시스템 설정

```python
# shared/logging.py
import logging
import structlog
from pythonjsonlogger import jsonlogger
import os
import sys
from datetime import datetime
from typing import Any, Dict, Optional
import uuid
from contextvars import ContextVar

# 컨텍스트 변수 정의
request_id_var: ContextVar[str] = ContextVar('request_id', default='')
user_session_var: ContextVar[str] = ContextVar('user_session', default='')
agent_context_var: ContextVar[str] = ContextVar('agent_context', default='')

def setup_logging(name: str, level: str = None) -> structlog.BoundLogger:
    """
    구조화된 로깅 시스템 초기화
    
    Args:
        name: 로거 이름 (보통 모듈명)
        level: 로깅 레벨 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    
    Returns:
        structlog.BoundLogger: 설정된 로거 인스턴스
    """
    
    # 환경 변수에서 로깅 레벨 읽기
    level = level or os.getenv("LOG_LEVEL", "INFO")
    environment = os.getenv("ENV", "development")
    
    # Structlog 프로세서 설정
    processors = [
        # 컨텍스트 변수 자동 머지
        structlog.contextvars.merge_contextvars,
        
        # 기본 필드 추가
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        
        # 호출 위치 정보 추가
        structlog.processors.CallsiteParameterAdder(
            parameters=[
                structlog.processors.CallsiteParameter.FUNC_NAME,
                structlog.processors.CallsiteParameter.LINENO,
                structlog.processors.CallsiteParameter.PATHNAME
            ]
        ),
        
        # 스택 트레이스 처리
        structlog.processors.format_exc_info,
        
        # 사용자 정의 프로세서
        add_severity_level,
        add_request_context,
        filter_sensitive_data,
    ]
    
    if environment == "production":
        # 프로덕션: JSON 형식 출력
        processors.extend([
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(serializer=json_serializer)
        ])
        
        # Python 표준 로거 설정 (JSON 형식)
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(jsonlogger.JsonFormatter(
            "%(timestamp)s %(level)s %(name)s %(message)s %(request_id)s",
            timestamp=True
        ))
        
    else:
        # 개발 환경: 컬러풀한 콘솔 출력
        processors.extend([
            structlog.dev.ConsoleRenderer(
                colors=True,
                exception_formatter=structlog.dev.plain_traceback
            )
        ])
        
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        ))
    
    # 루트 로거 설정
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        handlers=[handler],
        format="%(message)s"
    )
    
    # 외부 라이브러리 로깅 레벨 조정
    logging.getLogger("kubernetes").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("boto3").setLevel(logging.WARNING)
    logging.getLogger("botocore").setLevel(logging.WARNING)
    logging.getLogger("openai").setLevel(logging.WARNING)
    
    # Structlog 설정
    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # 로거 생성
    logger = structlog.get_logger(name)
    
    # 초기화 로그
    logger.info(
        "Logger initialized successfully",
        agent=name,
        level=level,
        environment=environment,
        pid=os.getpid(),
        python_version=sys.version
    )
    
    return logger

def get_logger(name: str) -> structlog.BoundLogger:
    """로거 인스턴스 가져오기"""
    return structlog.get_logger(name)

# 사용자 정의 프로세서들

def add_severity_level(logger, method_name: str, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    """심각도 레벨 추가"""
    level_mapping = {
        "debug": "DEBUG",
        "info": "INFO", 
        "warning": "WARNING",
        "error": "ERROR",
        "critical": "CRITICAL"
    }
    
    event_dict["severity"] = level_mapping.get(method_name, "INFO")
    return event_dict

def add_request_context(logger, method_name: str, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    """요청 컨텍스트 정보 추가"""
    
    # 컨텍스트 변수에서 값 가져오기
    request_id = request_id_var.get('')
    user_session = user_session_var.get('')
    agent_context = agent_context_var.get('')
    
    if request_id:
        event_dict["request_id"] = request_id
    if user_session:
        event_dict["user_session"] = user_session
    if agent_context:
        event_dict["agent_context"] = agent_context
        
    return event_dict

def filter_sensitive_data(logger, method_name: str, event_dict: Dict[str, Any]) -> Dict[str, Any]:
    """민감한 데이터 필터링"""
    
    sensitive_keys = {
        'password', 'token', 'key', 'secret', 'credential',
        'api_key', 'access_token', 'refresh_token', 'jwt'
    }
    
    def _filter_dict(data: Dict[str, Any]) -> Dict[str, Any]:
        filtered = {}
        for key, value in data.items():
            if isinstance(key, str) and any(sensitive in key.lower() for sensitive in sensitive_keys):
                filtered[key] = "[REDACTED]"
            elif isinstance(value, dict):
                filtered[key] = _filter_dict(value)
            elif isinstance(value, str) and len(value) > 50:
                # 긴 문자열 중 토큰 같은 것들 처리
                if any(pattern in value for pattern in ['Bearer ', 'sk-', 'pk-']):
                    filtered[key] = f"{value[:10]}...[REDACTED]"
                else:
                    filtered[key] = value
            else:
                filtered[key] = value
        return filtered
    
    return _filter_dict(event_dict)

def json_serializer(obj: Any, **kwargs) -> str:
    """사용자 정의 JSON 직렬화"""
    import json
    
    def default_handler(obj):
        if hasattr(obj, 'isoformat'):
            return obj.isoformat()
        elif hasattr(obj, '__dict__'):
            return obj.__dict__
        else:
            return str(obj)
    
    return json.dumps(obj, default=default_handler, ensure_ascii=False)
```

### 2.2 컨텍스트 관리

```python
# shared/logging.py (계속)

class LoggingContext:
    """로깅 컨텍스트 관리 클래스"""
    
    def __init__(self, **context_data):
        self.context_data = context_data
        self.tokens = []
        
    def __enter__(self):
        """컨텍스트 진입 시 컨텍스트 변수 설정"""
        
        if 'request_id' in self.context_data:
            token = request_id_var.set(self.context_data['request_id'])
            self.tokens.append(('request_id', token))
            
        if 'user_session' in self.context_data:
            token = user_session_var.set(self.context_data['user_session'])
            self.tokens.append(('user_session', token))
            
        if 'agent_context' in self.context_data:
            token = agent_context_var.set(self.context_data['agent_context'])
            self.tokens.append(('agent_context', token))
            
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        """컨텍스트 종료 시 컨텍스트 변수 복원"""
        for var_name, token in reversed(self.tokens):
            if var_name == 'request_id':
                request_id_var.reset(token)
            elif var_name == 'user_session':
                user_session_var.reset(token)
            elif var_name == 'agent_context':
                agent_context_var.reset(token)

def generate_request_id() -> str:
    """요청 ID 생성"""
    return uuid.uuid4().hex[:8]

def with_request_context(request_id: str = None, user_session: str = None, agent_context: str = None):
    """로깅 컨텍스트 데코레이터"""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            context_data = {}
            
            if request_id:
                context_data['request_id'] = request_id
            elif not request_id_var.get(''):
                context_data['request_id'] = generate_request_id()
                
            if user_session:
                context_data['user_session'] = user_session
            if agent_context:
                context_data['agent_context'] = agent_context
                
            with LoggingContext(**context_data):
                return await func(*args, **kwargs)
                
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            context_data = {}
            
            if request_id:
                context_data['request_id'] = request_id
            elif not request_id_var.get(''):
                context_data['request_id'] = generate_request_id()
                
            if user_session:
                context_data['user_session'] = user_session
            if agent_context:
                context_data['agent_context'] = agent_context
                
            with LoggingContext(**context_data):
                return func(*args, **kwargs)
                
        import asyncio
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
        
    return decorator
```

---

## 3. 에이전트별 로깅 구현

### 3.1 마스터 오케스트레이터 로깅

```python
# agents/master/src/orchestrator.py
from shared.logging import get_logger, LoggingContext, generate_request_id
import uuid
import time

class MasterOrchestrator:
    def __init__(self):
        self.logger = get_logger("master_orchestrator")
        self.session_id = uuid.uuid4().hex[:8]
        
        self.logger.info(
            "MasterOrchestrator initialized",
            session_id=self.session_id,
            component="master_orchestrator"
        )
    
    async def process(self, user_query: str) -> str:
        """쿼리 처리 (컨텍스트 추적 포함)"""
        
        request_id = generate_request_id()
        
        # 로깅 컨텍스트 설정
        with LoggingContext(
            request_id=request_id,
            user_session=self.session_id,
            agent_context="master_orchestrator"
        ):
            # 바인딩된 로거 생성 (추가 컨텍스트)
            bound_logger = self.logger.bind(
                query_length=len(user_query),
                query_preview=user_query[:100] + "..." if len(user_query) > 100 else user_query,
                language=self._detect_language(user_query)
            )
            
            bound_logger.info("Query processing started")
            
            start_time = time.time()
            
            try:
                # 1. 작업 분류
                bound_logger.debug("Starting task classification")
                task_types = await self.classify_task(user_query)
                
                bound_logger.info(
                    "Task classification completed",
                    task_types=[t.value for t in task_types],
                    task_count=len(task_types)
                )
                
                # 2. 에이전트 라우팅
                bound_logger.debug("Starting agent routing")
                results = await self.route_to_agent(task_types, user_query)
                
                bound_logger.info(
                    "Agent routing completed",
                    agent_count=len(results),
                    agents_used=list(results.keys()) if isinstance(results, dict) else "N/A"
                )
                
                # 3. 결과 합성
                bound_logger.debug("Starting result synthesis")
                synthesized = self.synthesize_results(results)
                
                # 4. 액션 플랜 생성
                bound_logger.debug("Creating action plan")
                action_plan = self.create_action_plan(synthesized)
                
                processing_time = time.time() - start_time
                
                bound_logger.info(
                    "Query processing completed successfully",
                    processing_time=f"{processing_time:.3f}s",
                    response_length=len(action_plan),
                    recommendation_count=len(synthesized.get("recommendations", [])),
                    action_count=len(synthesized.get("actions", []))
                )
                
                return action_plan
                
            except Exception as e:
                processing_time = time.time() - start_time
                
                bound_logger.error(
                    "Query processing failed",
                    error=str(e),
                    error_type=type(e).__name__,
                    processing_time=f"{processing_time:.3f}s",
                    traceback=True  # structlog가 자동으로 트레이스백 포함
                )
                
                # 사용자 친화적 에러 메시지 생성
                user_error_msg = self._generate_user_error_message(e)
                bound_logger.info(
                    "User error message generated",
                    user_message=user_error_msg
                )
                
                return user_error_msg
    
    async def classify_task(self, user_query: str) -> list:
        """태스크 분류 (상세 로깅 포함)"""
        
        logger = self.logger.bind(operation="task_classification")
        
        logger.debug("Starting NLP-based classification")
        
        try:
            # NLP 기반 분류
            nlp_results = await self._nlp_classify(user_query)
            logger.debug(
                "NLP classification completed",
                nlp_confidence=nlp_results.get("confidence", 0),
                nlp_categories=nlp_results.get("categories", [])
            )
            
            # 규칙 기반 분류
            logger.debug("Starting rule-based classification")
            rule_results = self._rule_based_classify(user_query)
            logger.debug(
                "Rule-based classification completed",
                rule_matches=len(rule_results),
                matched_patterns=rule_results
            )
            
            # 결과 통합
            final_tasks = self._merge_classification_results(nlp_results, rule_results)
            
            logger.info(
                "Task classification successful",
                final_task_types=[task.value for task in final_tasks],
                classification_method="hybrid"
            )
            
            return final_tasks
            
        except Exception as e:
            logger.error(
                "Task classification failed",
                error=str(e),
                error_type=type(e).__name__,
                query_sample=user_query[:50]
            )
            
            # 폴백: 기본 태스크 타입 반환
            from .types import TaskType
            fallback_task = [TaskType.GENERAL]
            
            logger.warning(
                "Using fallback task classification",
                fallback_tasks=[task.value for task in fallback_task]
            )
            
            return fallback_task
    
    def _detect_language(self, text: str) -> str:
        """언어 감지 (로깅용)"""
        # 간단한 한글 패턴 검사
        import re
        korean_pattern = re.compile(r'[가-힣]')
        
        if korean_pattern.search(text):
            return "korean"
        else:
            return "english"
    
    def _generate_user_error_message(self, error: Exception) -> str:
        """사용자 친화적 에러 메시지 생성"""
        error_type = type(error).__name__
        
        error_messages = {
            "ConnectionError": "MCP 서버 연결에 문제가 있습니다. 잠시 후 다시 시도해주세요.",
            "TimeoutError": "처리 시간이 초과되었습니다. 더 간단한 요청으로 다시 시도해주세요.",
            "ValidationError": "요청 형식에 문제가 있습니다. 다시 확인해주세요.",
            "ValueError": "입력값에 문제가 있습니다. 올바른 형식으로 다시 입력해주세요."
        }
        
        return error_messages.get(error_type, "처리 중 오류가 발생했습니다. 지원팀에 문의해주세요.")
```

### 3.2 운영 에이전트 로깅

```python
# agents/ops_agent/src/agent.py
from shared.logging import get_logger, with_request_context
from shared.metrics import track_error_pattern

class OpsAgent:
    def __init__(self, mcp_clients: dict):
        self.logger = get_logger("ops_agent")
        self.mcp_clients = mcp_clients
        
        self.logger.info(
            "OpsAgent initialized",
            mcp_servers=list(mcp_clients.keys()),
            component="ops_agent"
        )
    
    @with_request_context(agent_context="ops_agent")
    async def analyze_resource_usage(self, namespace: str = "default") -> dict:
        """리소스 사용량 분석 (상세 로깅)"""
        
        logger = self.logger.bind(
            operation="resource_analysis",
            namespace=namespace
        )
        
        logger.info("Starting resource usage analysis")
        
        try:
            # 1. Pod 메트릭 수집
            logger.debug("Collecting pod metrics")
            pod_metrics = await self._collect_pod_metrics(namespace)
            
            logger.info(
                "Pod metrics collected",
                pod_count=len(pod_metrics.get("pods", [])),
                namespace=namespace
            )
            
            # 2. 비정상 상태 탐지
            logger.debug("Detecting anomalies")
            anomalies = self._detect_resource_anomalies(pod_metrics)
            
            if anomalies:
                logger.warning(
                    "Resource anomalies detected",
                    anomaly_count=len(anomalies),
                    anomaly_types=[a["type"] for a in anomalies]
                )
                
                # 메트릭으로 에러 패턴 기록
                for anomaly in anomalies:
                    track_error_pattern(
                        pattern_type=anomaly["type"],
                        namespace=namespace,
                        severity=anomaly.get("severity", "medium")
                    )
            else:
                logger.info("No resource anomalies detected")
            
            # 3. 최적화 권장사항 생성
            logger.debug("Generating optimization recommendations")
            recommendations = self._generate_optimization_recommendations(pod_metrics, anomalies)
            
            logger.info(
                "Optimization recommendations generated",
                recommendation_count=len(recommendations)
            )
            
            result = {
                "status": "success",
                "namespace": namespace,
                "metrics": pod_metrics,
                "anomalies": anomalies,
                "recommendations": recommendations,
                "analysis_timestamp": datetime.now().isoformat()
            }
            
            logger.info(
                "Resource analysis completed successfully",
                result_size=len(str(result))
            )
            
            return result
            
        except Exception as e:
            logger.error(
                "Resource analysis failed",
                error=str(e),
                error_type=type(e).__name__,
                namespace=namespace,
                traceback=True
            )
            
            return {
                "status": "error",
                "error": str(e),
                "namespace": namespace,
                "timestamp": datetime.now().isoformat()
            }
    
    async def _collect_pod_metrics(self, namespace: str) -> dict:
        """Pod 메트릭 수집 (MCP 호출 로깅)"""
        
        logger = self.logger.bind(operation="pod_metrics_collection")
        
        try:
            # KOM MCP 서버 호출
            logger.debug("Calling KOM MCP server for pod metrics")
            
            kom_result = await self.mcp_clients["kom"].call_tool(
                "list_pods_with_metrics",
                {"namespace": namespace}
            )
            
            logger.debug(
                "KOM MCP call successful",
                result_size=len(str(kom_result))
            )
            
            # Prometheus MCP 서버 호출 (추가 메트릭)
            logger.debug("Calling Prometheus MCP server for additional metrics")
            
            prom_result = await self.mcp_clients["prometheus"].call_tool(
                "query_pod_metrics",
                {
                    "namespace": namespace,
                    "metrics": ["cpu_usage", "memory_usage", "network_io"]
                }
            )
            
            logger.debug(
                "Prometheus MCP call successful",
                metric_count=len(prom_result.get("data", []))
            )
            
            # 결과 병합
            merged_result = self._merge_pod_metrics(kom_result, prom_result)
            
            logger.info(
                "Pod metrics collection completed",
                total_pods=len(merged_result.get("pods", [])),
                data_sources=["kom", "prometheus"]
            )
            
            return merged_result
            
        except Exception as e:
            logger.error(
                "Pod metrics collection failed",
                error=str(e),
                namespace=namespace,
                attempted_sources=["kom", "prometheus"]
            )
            raise
    
    def _detect_resource_anomalies(self, pod_metrics: dict) -> list:
        """리소스 이상 징후 탐지 (로깅 포함)"""
        
        logger = self.logger.bind(operation="anomaly_detection")
        
        anomalies = []
        pods = pod_metrics.get("pods", [])
        
        logger.debug(f"Analyzing {len(pods)} pods for anomalies")
        
        for pod in pods:
            pod_logger = logger.bind(pod_name=pod["name"])
            
            # CPU 사용률 체크
            cpu_usage = pod.get("cpu_usage_percent", 0)
            if cpu_usage > 90:
                anomaly = {
                    "type": "high_cpu_usage",
                    "pod": pod["name"],
                    "value": cpu_usage,
                    "threshold": 90,
                    "severity": "high"
                }
                anomalies.append(anomaly)
                
                pod_logger.warning(
                    "High CPU usage detected",
                    cpu_usage=cpu_usage,
                    threshold=90
                )
            
            # 메모리 사용률 체크
            memory_usage = pod.get("memory_usage_percent", 0)
            if memory_usage > 85:
                anomaly = {
                    "type": "high_memory_usage",
                    "pod": pod["name"],
                    "value": memory_usage,
                    "threshold": 85,
                    "severity": "high"
                }
                anomalies.append(anomaly)
                
                pod_logger.warning(
                    "High memory usage detected",
                    memory_usage=memory_usage,
                    threshold=85
                )
            
            # 재시작 횟수 체크
            restart_count = pod.get("restart_count", 0)
            if restart_count > 5:
                anomaly = {
                    "type": "frequent_restarts",
                    "pod": pod["name"],
                    "value": restart_count,
                    "threshold": 5,
                    "severity": "critical"
                }
                anomalies.append(anomaly)
                
                pod_logger.error(
                    "Frequent pod restarts detected",
                    restart_count=restart_count,
                    threshold=5
                )
        
        logger.info(
            "Anomaly detection completed",
            total_anomalies=len(anomalies),
            severity_breakdown={
                severity: len([a for a in anomalies if a.get("severity") == severity])
                for severity in ["low", "medium", "high", "critical"]
            }
        )
        
        return anomalies
```

---

## 4. 로그 분석 및 패턴 탐지

### 4.1 실시간 로그 분석 (v2.1 신규)

```python
# shared/log_analyzer.py
from shared.logging import get_logger
from shared.metrics import track_error_pattern, log_analysis_counter
import re
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Pattern

class LogAnalyzer:
    """실시간 로그 분석 및 패턴 탐지"""
    
    def __init__(self):
        self.logger = get_logger("log_analyzer")
        
        # 에러 패턴 정의
        self.error_patterns = {
            "oom_killed": re.compile(r"killed.*out of memory|oom.*killed", re.IGNORECASE),
            "crash_loop": re.compile(r"crashloopbackoff|back.*off.*restarting", re.IGNORECASE),
            "image_pull_error": re.compile(r"imagepullbackoff|failed.*pull.*image", re.IGNORECASE),
            "network_timeout": re.compile(r"network.*timeout|connection.*timeout", re.IGNORECASE),
            "dns_resolution": re.compile(r"dns.*resolution.*failed|name.*not.*resolved", re.IGNORECASE),
            "permission_denied": re.compile(r"permission.*denied|access.*denied", re.IGNORECASE),
            "resource_quota": re.compile(r"exceeded.*quota|resource.*quota.*exceeded", re.IGNORECASE),
            "storage_full": re.compile(r"no.*space.*left|storage.*full|disk.*full", re.IGNORECASE)
        }
        
        # 성능 패턴 정의
        self.performance_patterns = {
            "slow_response": re.compile(r"response.*time.*([0-9]+(?:\.[0-9]+)?).*seconds", re.IGNORECASE),
            "high_latency": re.compile(r"latency.*([0-9]+(?:\.[0-9]+)?).*ms", re.IGNORECASE),
            "queue_full": re.compile(r"queue.*full|buffer.*overflow", re.IGNORECASE),
            "rate_limited": re.compile(r"rate.*limit.*exceeded|throttl", re.IGNORECASE)
        }
        
        # 보안 패턴 정의
        self.security_patterns = {
            "unauthorized_access": re.compile(r"unauthorized.*access|401.*unauthorized", re.IGNORECASE),
            "forbidden_request": re.compile(r"forbidden.*request|403.*forbidden", re.IGNORECASE),
            "suspicious_activity": re.compile(r"suspicious.*activity|anomal.*behavior", re.IGNORECASE),
            "brute_force": re.compile(r"multiple.*failed.*login|brute.*force", re.IGNORECASE)
        }
        
        self.pattern_counters = {}
        
        self.logger.info(
            "LogAnalyzer initialized",
            error_patterns=len(self.error_patterns),
            performance_patterns=len(self.performance_patterns),
            security_patterns=len(self.security_patterns)
        )
    
    async def analyze_log_stream(self, log_stream: asyncio.Queue, namespace: str = "default"):
        """로그 스트림 실시간 분석"""
        
        logger = self.logger.bind(
            operation="log_stream_analysis",
            namespace=namespace
        )
        
        logger.info("Starting real-time log stream analysis")
        
        try:
            while True:
                try:
                    # 타임아웃으로 큐에서 로그 항목 가져오기
                    log_entry = await asyncio.wait_for(
                        log_stream.get(),
                        timeout=5.0
                    )
                    
                    # 로그 항목 분석
                    analysis_result = await self._analyze_log_entry(log_entry, namespace)
                    
                    if analysis_result["patterns_found"]:
                        logger.info(
                            "Patterns detected in log entry",
                            patterns=analysis_result["patterns_found"],
                            severity=analysis_result["max_severity"],
                            pod_name=log_entry.get("pod_name", "unknown")
                        )
                    
                    # 메트릭 업데이트
                    log_analysis_counter.labels(
                        analysis_type="real_time",
                        namespace=namespace,
                        status="success"
                    ).inc()
                    
                except asyncio.TimeoutError:
                    # 주기적인 타임아웃은 정상 (로그가 없을 때)
                    continue
                    
                except Exception as e:
                    logger.error(
                        "Error analyzing log entry",
                        error=str(e),
                        namespace=namespace
                    )
                    
                    log_analysis_counter.labels(
                        analysis_type="real_time",
                        namespace=namespace,
                        status="error"
                    ).inc()
                    
        except Exception as e:
            logger.error(
                "Log stream analysis failed",
                error=str(e),
                namespace=namespace
            )
            raise

    async def _analyze_log_entry(self, log_entry: dict, namespace: str) -> dict:
        """개별 로그 항목 분석"""
        
        message = log_entry.get("message", "")
        timestamp = log_entry.get("timestamp", datetime.now())
        pod_name = log_entry.get("pod_name", "unknown")
        
        analysis_result = {
            "timestamp": timestamp,
            "pod_name": pod_name,
            "patterns_found": [],
            "max_severity": "low"
        }
        
        # 에러 패턴 검사
        for pattern_name, pattern_regex in self.error_patterns.items():
            if pattern_regex.search(message):
                analysis_result["patterns_found"].append({
                    "type": "error",
                    "pattern": pattern_name,
                    "severity": "high"
                })
                
                # 메트릭 기록
                track_error_pattern(pattern_name, namespace, "high")
                
                # 패턴 카운터 업데이트
                self._update_pattern_counter(pattern_name, namespace)
                
                analysis_result["max_severity"] = "high"
        
        # 성능 패턴 검사
        for pattern_name, pattern_regex in self.performance_patterns.items():
            match = pattern_regex.search(message)
            if match:
                severity = self._determine_performance_severity(pattern_name, match)
                
                analysis_result["patterns_found"].append({
                    "type": "performance",
                    "pattern": pattern_name,
                    "severity": severity,
                    "value": match.group(1) if match.groups() else None
                })
                
                track_error_pattern(pattern_name, namespace, severity)
                self._update_pattern_counter(pattern_name, namespace)
                
                if severity == "critical" and analysis_result["max_severity"] != "critical":
                    analysis_result["max_severity"] = severity
        
        # 보안 패턴 검사
        for pattern_name, pattern_regex in self.security_patterns.items():
            if pattern_regex.search(message):
                analysis_result["patterns_found"].append({
                    "type": "security",
                    "pattern": pattern_name,
                    "severity": "critical"
                })
                
                track_error_pattern(pattern_name, namespace, "critical")
                self._update_pattern_counter(pattern_name, namespace)
                
                analysis_result["max_severity"] = "critical"
        
        return analysis_result
    
    def _determine_performance_severity(self, pattern_name: str, match: re.Match) -> str:
        """성능 패턴의 심각도 결정"""
        
        if pattern_name == "slow_response" and match.groups():
            try:
                response_time = float(match.group(1))
                if response_time > 30:
                    return "critical"
                elif response_time > 10:
                    return "high"
                elif response_time > 5:
                    return "medium"
                else:
                    return "low"
            except (ValueError, IndexError):
                return "medium"
        
        elif pattern_name == "high_latency" and match.groups():
            try:
                latency = float(match.group(1))
                if latency > 5000:  # 5초 이상
                    return "critical"
                elif latency > 2000:  # 2초 이상
                    return "high"
                elif latency > 1000:  # 1초 이상
                    return "medium"
                else:
                    return "low"
            except (ValueError, IndexError):
                return "medium"
        
        # 기본 심각도
        return "medium"
    
    def _update_pattern_counter(self, pattern_name: str, namespace: str):
        """패턴 발생 횟수 카운터 업데이트"""
        
        key = f"{namespace}:{pattern_name}"
        if key not in self.pattern_counters:
            self.pattern_counters[key] = {
                "count": 0,
                "first_seen": datetime.now(),
                "last_seen": datetime.now()
            }
        
        self.pattern_counters[key]["count"] += 1
        self.pattern_counters[key]["last_seen"] = datetime.now()
    
    def get_pattern_summary(self, namespace: str = None, time_window: int = 3600) -> dict:
        """패턴 발생 요약 정보"""
        
        cutoff_time = datetime.now() - timedelta(seconds=time_window)
        summary = {
            "time_window_seconds": time_window,
            "patterns": {},
            "total_patterns": 0
        }
        
        for key, data in self.pattern_counters.items():
            ns, pattern = key.split(":", 1)
            
            # 네임스페이스 필터링
            if namespace and ns != namespace:
                continue
            
            # 시간 윈도우 필터링
            if data["last_seen"] < cutoff_time:
                continue
            
            if ns not in summary["patterns"]:
                summary["patterns"][ns] = {}
            
            summary["patterns"][ns][pattern] = {
                "count": data["count"],
                "first_seen": data["first_seen"].isoformat(),
                "last_seen": data["last_seen"].isoformat()
            }
            
            summary["total_patterns"] += data["count"]
        
        return summary

# 전역 로그 분석기 인스턴스
log_analyzer = LogAnalyzer()
```

---

## 5. 로그 집계 및 검색

### 5.1 로그 검색 API

```python
# shared/log_search.py
from shared.logging import get_logger
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import json

class LogSearchAPI:
    """로그 검색 및 집계 API"""
    
    def __init__(self):
        self.logger = get_logger("log_search")
        
    async def search_logs(
        self,
        query: str,
        namespace: str = None,
        start_time: datetime = None,
        end_time: datetime = None,
        level: str = None,
        limit: int = 100
    ) -> Dict:
        """
        로그 검색
        
        Args:
            query: 검색 쿼리
            namespace: 네임스페이스 필터
            start_time: 시작 시간
            end_time: 종료 시간
            level: 로그 레벨 필터
            limit: 결과 제한
        """
        
        logger = self.logger.bind(
            operation="log_search",
            query=query[:50],
            namespace=namespace,
            level=level
        )
        
        # 기본 시간 범위 설정 (최근 24시간)
        if not end_time:
            end_time = datetime.now()
        if not start_time:
            start_time = end_time - timedelta(hours=24)
        
        logger.info(
            "Starting log search",
            time_range=f"{start_time} - {end_time}",
            limit=limit
        )
        
        try:
            # 실제 구현에서는 Elasticsearch나 다른 로그 스토어에 쿼리
            # 여기서는 예시 구조
            search_results = await self._execute_search(
                query, namespace, start_time, end_time, level, limit
            )
            
            logger.info(
                "Log search completed",
                result_count=len(search_results.get("logs", [])),
                took_ms=search_results.get("took_ms", 0)
            )
            
            return search_results
            
        except Exception as e:
            logger.error(
                "Log search failed",
                error=str(e),
                query=query
            )
            raise
    
    async def get_log_statistics(
        self,
        namespace: str = None,
        time_window: int = 3600
    ) -> Dict:
        """로그 통계 정보"""
        
        logger = self.logger.bind(
            operation="log_statistics",
            namespace=namespace,
            time_window=time_window
        )
        
        try:
            end_time = datetime.now()
            start_time = end_time - timedelta(seconds=time_window)
            
            stats = await self._calculate_log_statistics(
                namespace, start_time, end_time
            )
            
            logger.info(
                "Log statistics calculated",
                total_logs=stats.get("total_count", 0),
                error_count=stats.get("error_count", 0),
                time_window=time_window
            )
            
            return stats
            
        except Exception as e:
            logger.error(
                "Log statistics calculation failed",
                error=str(e),
                namespace=namespace
            )
            raise
    
    async def _execute_search(
        self, query: str, namespace: str, start_time: datetime,
        end_time: datetime, level: str, limit: int
    ) -> Dict:
        """검색 실행 (구현 예시)"""
        
        # 실제 구현에서는 Elasticsearch 쿼리
        return {
            "logs": [],  # 검색 결과 로그들
            "total_count": 0,
            "took_ms": 50,
            "query": query,
            "filters": {
                "namespace": namespace,
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat(),
                "level": level
            }
        }
    
    async def _calculate_log_statistics(
        self, namespace: str, start_time: datetime, end_time: datetime
    ) -> Dict:
        """로그 통계 계산 (구현 예시)"""
        
        return {
            "total_count": 0,
            "level_breakdown": {
                "debug": 0,
                "info": 0,
                "warning": 0,
                "error": 0,
                "critical": 0
            },
            "namespace_breakdown": {},
            "top_error_patterns": [],
            "time_range": {
                "start": start_time.isoformat(),
                "end": end_time.isoformat()
            }
        }
```

---

## 다음 단계

로깅 시스템을 완료했다면, 다음으로 알림 시스템을 살펴보세요.

**[알림 시스템 →](03-alerting-system.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: 개발자, DevOps 엔지니어, 로깅 전문가
- **필수 배경 지식**: structlog, Python 로깅, 로그 분석
- **예상 읽기 시간**: 25분