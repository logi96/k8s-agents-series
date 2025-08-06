# K8s 지능형 운영 시스템 - MCP 통합 패턴

> **K8s 지능형 운영 시스템** - MCP 통합 패턴과 모범 사례  
> 확장 가능하고 안정적인 MCP 래퍼 개발을 위한 설계 패턴

## 📖 문서 네비게이션

- [kom-sdk 통합](01-kom-sdk-integration.md)
- [Prometheus 통합](02-prometheus-integration.md)
- [Kubescape 통합](03-kubescape-integration.md)
- [Fluentbit 통합](04-fluentbit-integration.md)
- [Kubernetes 통합](05-k8s-client-integration.md)
- **[MCP 패턴](06-mcp-patterns.md)** ← 현재 문서

---

## 6. MCP 통합 패턴과 모범 사례

### 6.1 핵심 설계 패턴

#### **1. 추상화 계층 패턴**
```python
# 모든 MCP 래퍼의 기본 추상 클래스
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import asyncio
import json
import time
import logging

@dataclass
class MCPToolResult:
    """MCP 도구 실행 결과 표준 구조"""
    success: bool
    data: Dict[str, Any]
    execution_time: float
    tool_name: str
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

class BaseMCPWrapper(ABC):
    """모든 MCP 래퍼의 기본 클래스"""
    
    def __init__(self, server_name: str, config: Optional[Dict[str, Any]] = None):
        self.server_name = server_name
        self.config = config or {}
        self.logger = logging.getLogger(f"mcp.{server_name}")
        self.metrics = MCPMetricsCollector(server_name)
        self.circuit_breaker = CircuitBreaker(server_name)
        
        # 공통 설정 초기화
        self._setup_common_config()
        
        # 서버별 초기화
        self._setup_server_specific()
    
    @abstractmethod
    def _setup_server_specific(self):
        """서버별 특화 설정"""
        pass
    
    @abstractmethod
    async def health_check(self) -> MCPToolResult:
        """서버 상태 확인"""
        pass
    
    def _setup_common_config(self):
        """공통 설정 초기화"""
        self.timeout = self.config.get("timeout", 60)
        self.retry_count = self.config.get("retry_count", 3)
        self.retry_delay = self.config.get("retry_delay", 1)
        self.enable_metrics = self.config.get("enable_metrics", True)
        self.enable_caching = self.config.get("enable_caching", True)
        
        if self.enable_caching:
            self.cache = MCPCache(
                ttl=self.config.get("cache_ttl", 300),
                max_size=self.config.get("cache_max_size", 1000)
            )
    
    async def execute_tool_with_resilience(self, 
                                         tool_name: str,
                                         params: Dict[str, Any],
                                         timeout: Optional[int] = None) -> MCPToolResult:
        """회복력 있는 도구 실행"""
        start_time = time.time()
        timeout = timeout or self.timeout
        
        # 서킷 브레이커 확인
        if not self.circuit_breaker.can_execute():
            return MCPToolResult(
                success=False,
                data={},
                execution_time=0,
                tool_name=tool_name,
                error="Circuit breaker is open"
            )
        
        # 캐시 확인
        if self.enable_caching:
            cache_key = self._generate_cache_key(tool_name, params)
            cached_result = self.cache.get(cache_key)
            if cached_result:
                self.logger.debug(f"Cache hit for {tool_name}")
                return cached_result
        
        # 재시도 로직을 가진 실행
        last_error = None
        for attempt in range(self.retry_count):
            try:
                result = await asyncio.wait_for(
                    self._execute_tool_impl(tool_name, params),
                    timeout=timeout
                )
                
                # 성공 시 서킷 브레이커 상태 업데이트
                self.circuit_breaker.record_success()
                
                # 캐시 저장
                if self.enable_caching and result.success:
                    self.cache.set(cache_key, result)
                
                # 메트릭 수집
                if self.enable_metrics:
                    self.metrics.record_execution(
                        tool_name, 
                        result.success, 
                        result.execution_time
                    )
                
                return result
                
            except asyncio.TimeoutError:
                last_error = f"Timeout after {timeout}s"
                self.logger.warning(f"Timeout on attempt {attempt + 1} for {tool_name}")
                
            except Exception as e:
                last_error = str(e)
                self.logger.warning(f"Error on attempt {attempt + 1} for {tool_name}: {e}")
                
                # 재시도 전 대기
                if attempt < self.retry_count - 1:
                    await asyncio.sleep(self.retry_delay * (2 ** attempt))  # 지수 백오프
        
        # 모든 재시도 실패
        execution_time = time.time() - start_time
        self.circuit_breaker.record_failure()
        
        if self.enable_metrics:
            self.metrics.record_execution(tool_name, False, execution_time)
        
        return MCPToolResult(
            success=False,
            data={},
            execution_time=execution_time,
            tool_name=tool_name,
            error=f"Failed after {self.retry_count} attempts: {last_error}"
        )
    
    @abstractmethod
    async def _execute_tool_impl(self, 
                                tool_name: str, 
                                params: Dict[str, Any]) -> MCPToolResult:
        """실제 도구 실행 구현"""
        pass
    
    def _generate_cache_key(self, tool_name: str, params: Dict[str, Any]) -> str:
        """캐시 키 생성"""
        params_str = json.dumps(params, sort_keys=True)
        return f"{self.server_name}:{tool_name}:{hash(params_str)}"
```

#### **2. 서킷 브레이커 패턴**
```python
from enum import Enum
import time
from typing import Optional

class CircuitState(Enum):
    CLOSED = "closed"      # 정상 동작
    OPEN = "open"          # 차단됨
    HALF_OPEN = "half_open"  # 테스트 중

class CircuitBreaker:
    """MCP 서버를 위한 서킷 브레이커"""
    
    def __init__(self, 
                 server_name: str,
                 failure_threshold: int = 5,
                 recovery_timeout: int = 60,
                 half_open_max_calls: int = 3):
        self.server_name = server_name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls
        
        self.failure_count = 0
        self.success_count = 0
        self.last_failure_time: Optional[float] = None
        self.state = CircuitState.CLOSED
        self.half_open_calls = 0
        
        self.logger = logging.getLogger(f"circuit_breaker.{server_name}")
    
    def can_execute(self) -> bool:
        """실행 가능 여부 확인"""
        current_time = time.time()
        
        if self.state == CircuitState.CLOSED:
            return True
        
        elif self.state == CircuitState.OPEN:
            # 복구 타임아웃 확인
            if (self.last_failure_time and 
                current_time - self.last_failure_time >= self.recovery_timeout):
                self.state = CircuitState.HALF_OPEN
                self.half_open_calls = 0
                self.logger.info(f"Circuit breaker transition to HALF_OPEN for {self.server_name}")
                return True
            return False
        
        elif self.state == CircuitState.HALF_OPEN:
            return self.half_open_calls < self.half_open_max_calls
        
        return False
    
    def record_success(self):
        """성공 기록"""
        if self.state == CircuitState.HALF_OPEN:
            self.success_count += 1
            self.half_open_calls += 1
            
            # 충분한 성공으로 CLOSED 상태로 전환
            if self.success_count >= self.half_open_max_calls:
                self.state = CircuitState.CLOSED
                self.failure_count = 0
                self.success_count = 0
                self.logger.info(f"Circuit breaker transition to CLOSED for {self.server_name}")
        
        elif self.state == CircuitState.CLOSED:
            # 정상 상태에서는 실패 카운트 감소
            self.failure_count = max(0, self.failure_count - 1)
    
    def record_failure(self):
        """실패 기록"""
        self.failure_count += 1
        self.last_failure_time = time.time()
        
        if self.state == CircuitState.HALF_OPEN:
            # HALF_OPEN에서 실패하면 다시 OPEN
            self.state = CircuitState.OPEN
            self.success_count = 0
            self.logger.warning(f"Circuit breaker transition to OPEN (from HALF_OPEN) for {self.server_name}")
        
        elif self.state == CircuitState.CLOSED:
            # 임계값 초과 시 OPEN
            if self.failure_count >= self.failure_threshold:
                self.state = CircuitState.OPEN
                self.logger.warning(f"Circuit breaker transition to OPEN for {self.server_name}")
    
    def get_status(self) -> Dict[str, Any]:
        """서킷 브레이커 상태 반환"""
        return {
            "server_name": self.server_name,
            "state": self.state.value,
            "failure_count": self.failure_count,
            "success_count": self.success_count,
            "last_failure_time": self.last_failure_time,
            "failure_threshold": self.failure_threshold,
            "recovery_timeout": self.recovery_timeout
        }
```

#### **3. 결과 캐싱 패턴**
```python
import asyncio
import time
from typing import Any, Optional, Dict
import hashlib

class MCPCache:
    """MCP 결과 캐싱 시스템"""
    
    def __init__(self, ttl: int = 300, max_size: int = 1000):
        self.ttl = ttl
        self.max_size = max_size
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.access_times: Dict[str, float] = {}
        self.lock = asyncio.Lock()
    
    async def get(self, key: str) -> Optional[MCPToolResult]:
        """캐시에서 결과 조회"""
        async with self.lock:
            if key not in self.cache:
                return None
            
            cache_entry = self.cache[key]
            current_time = time.time()
            
            # TTL 확인
            if current_time - cache_entry["timestamp"] > self.ttl:
                del self.cache[key]
                del self.access_times[key]
                return None
            
            # 액세스 시간 업데이트
            self.access_times[key] = current_time
            
            return cache_entry["result"]
    
    async def set(self, key: str, result: MCPToolResult):
        """캐시에 결과 저장"""
        async with self.lock:
            current_time = time.time()
            
            # 캐시 크기 제한 확인
            if len(self.cache) >= self.max_size:
                await self._evict_oldest()
            
            self.cache[key] = {
                "result": result,
                "timestamp": current_time
            }
            self.access_times[key] = current_time
    
    async def _evict_oldest(self):
        """가장 오래된 항목 제거 (LRU)"""
        if not self.access_times:
            return
        
        oldest_key = min(self.access_times.keys(), 
                        key=lambda k: self.access_times[k])
        
        del self.cache[oldest_key]
        del self.access_times[oldest_key]
    
    async def clear(self):
        """캐시 초기화"""
        async with self.lock:
            self.cache.clear()
            self.access_times.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        """캐시 통계"""
        return {
            "cache_size": len(self.cache),
            "max_size": self.max_size,
            "ttl": self.ttl,
            "hit_rate": getattr(self, "_hit_count", 0) / max(getattr(self, "_total_requests", 1), 1)
        }
```

### 6.2 에러 처리 및 복구 패턴

#### **4. 우아한 성능 저하 패턴**
```python
class GracefulDegradationHandler:
    """MCP 서버 장애 시 우아한 성능 저하"""
    
    def __init__(self):
        self.fallback_strategies = {}
        self.service_health = {}
        self.logger = logging.getLogger("graceful_degradation")
    
    def register_fallback(self, 
                         service_name: str, 
                         fallback_func: callable,
                         conditions: List[str] = None):
        """폴백 전략 등록"""
        self.fallback_strategies[service_name] = {
            "fallback_func": fallback_func,
            "conditions": conditions or ["timeout", "connection_error", "circuit_open"],
            "usage_count": 0,
            "last_used": None
        }
    
    async def execute_with_fallback(self, 
                                  service_name: str,
                                  primary_func: callable,
                                  *args, **kwargs) -> MCPToolResult:
        """폴백을 포함한 실행"""
        
        try:
            # 주요 서비스 실행 시도
            result = await primary_func(*args, **kwargs)
            
            if result.success:
                self._update_service_health(service_name, True)
                return result
            else:
                # 실패 시 폴백 조건 확인
                if self._should_use_fallback(service_name, result.error):
                    return await self._execute_fallback(service_name, *args, **kwargs)
                else:
                    return result
                    
        except Exception as e:
            self.logger.error(f"Primary service {service_name} failed: {e}")
            self._update_service_health(service_name, False)
            
            # 폴백 실행
            if self._should_use_fallback(service_name, str(e)):
                return await self._execute_fallback(service_name, *args, **kwargs)
            else:
                return MCPToolResult(
                    success=False,
                    data={},
                    execution_time=0,
                    tool_name="fallback_handler",
                    error=str(e)
                )
    
    async def _execute_fallback(self, service_name: str, *args, **kwargs) -> MCPToolResult:
        """폴백 전략 실행"""
        if service_name not in self.fallback_strategies:
            return MCPToolResult(
                success=False,
                data={},
                execution_time=0,
                tool_name="fallback_handler",
                error=f"No fallback strategy for {service_name}"
            )
        
        strategy = self.fallback_strategies[service_name]
        
        try:
            start_time = time.time()
            result = await strategy["fallback_func"](*args, **kwargs)
            execution_time = time.time() - start_time
            
            # 사용 통계 업데이트
            strategy["usage_count"] += 1
            strategy["last_used"] = time.time()
            
            self.logger.info(f"Fallback executed for {service_name}")
            
            return MCPToolResult(
                success=True,
                data=result,
                execution_time=execution_time,
                tool_name=f"{service_name}_fallback",
                metadata={"fallback_used": True}
            )
            
        except Exception as e:
            return MCPToolResult(
                success=False,
                data={},
                execution_time=0,
                tool_name=f"{service_name}_fallback",
                error=f"Fallback also failed: {str(e)}"
            )
    
    def _should_use_fallback(self, service_name: str, error: str) -> bool:
        """폴백 사용 여부 결정"""
        if service_name not in self.fallback_strategies:
            return False
        
        conditions = self.fallback_strategies[service_name]["conditions"]
        error_lower = error.lower()
        
        return any(condition in error_lower for condition in conditions)
    
    def _update_service_health(self, service_name: str, is_healthy: bool):
        """서비스 상태 업데이트"""
        if service_name not in self.service_health:
            self.service_health[service_name] = {
                "healthy": True,
                "last_check": time.time(),
                "failure_count": 0,
                "success_count": 0
            }
        
        health = self.service_health[service_name]
        health["last_check"] = time.time()
        
        if is_healthy:
            health["success_count"] += 1
            health["failure_count"] = max(0, health["failure_count"] - 1)
            health["healthy"] = True
        else:
            health["failure_count"] += 1
            if health["failure_count"] >= 3:  # 3번 연속 실패 시 비정상
                health["healthy"] = False
```

### 6.3 성능 최적화 패턴

#### **5. 배치 처리 패턴**
```python
class MCPBatchProcessor:
    """MCP 도구 배치 처리"""
    
    def __init__(self, max_batch_size: int = 10, batch_timeout: float = 1.0):
        self.max_batch_size = max_batch_size
        self.batch_timeout = batch_timeout
        self.pending_requests = []
        self.batch_lock = asyncio.Lock()
        self.batch_event = asyncio.Event()
        
        # 배치 처리 백그라운드 태스크 시작
        asyncio.create_task(self._batch_processor())
    
    async def add_request(self, 
                         tool_name: str,
                         params: Dict[str, Any],
                         client_callback: callable) -> str:
        """배치에 요청 추가"""
        request_id = f"req_{int(time.time()*1000)}_{len(self.pending_requests)}"
        
        async with self.batch_lock:
            self.pending_requests.append({
                "id": request_id,
                "tool_name": tool_name,
                "params": params,
                "callback": client_callback,
                "timestamp": time.time()
            })
            
            # 배치 크기 도달 시 즉시 처리
            if len(self.pending_requests) >= self.max_batch_size:
                self.batch_event.set()
        
        return request_id
    
    async def _batch_processor(self):
        """배치 처리 백그라운드 작업"""
        while True:
            try:
                # 배치 이벤트 대기 또는 타임아웃
                await asyncio.wait_for(self.batch_event.wait(), timeout=self.batch_timeout)
            except asyncio.TimeoutError:
                pass  # 타임아웃으로 배치 처리
            
            async with self.batch_lock:
                if not self.pending_requests:
                    self.batch_event.clear()
                    continue
                
                # 현재 배치 추출
                current_batch = self.pending_requests[:self.max_batch_size]
                self.pending_requests = self.pending_requests[self.max_batch_size:]
                
                self.batch_event.clear()
            
            # 배치 처리 실행
            if current_batch:
                await self._process_batch(current_batch)
    
    async def _process_batch(self, batch: List[Dict[str, Any]]):
        """배치 처리 실행"""
        # 도구별로 그룹핑
        grouped_requests = {}
        for request in batch:
            tool_name = request["tool_name"]
            if tool_name not in grouped_requests:
                grouped_requests[tool_name] = []
            grouped_requests[tool_name].append(request)
        
        # 각 도구별 병렬 처리
        tasks = []
        for tool_name, requests in grouped_requests.items():
            tasks.append(self._process_tool_batch(tool_name, requests))
        
        await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _process_tool_batch(self, 
                                tool_name: str, 
                                requests: List[Dict[str, Any]]):
        """특정 도구의 배치 처리"""
        
        # 도구별 최적화된 배치 처리
        if tool_name in ["query_metrics", "query_logs"]:
            # 시계열 쿼리들을 하나의 범위 쿼리로 통합
            await self._process_time_series_batch(requests)
        elif tool_name in ["scan_image", "scan_cluster"]:
            # 스캔 작업들을 병렬로 처리
            await self._process_scan_batch(requests)
        else:
            # 기본 병렬 처리
            await self._process_default_batch(requests)
    
    async def _process_time_series_batch(self, requests: List[Dict[str, Any]]):
        """시계열 쿼리 배치 최적화"""
        # 시간 범위 통합
        min_time = min(r["params"].get("start_time", time.time() - 3600) for r in requests)
        max_time = max(r["params"].get("end_time", time.time()) for r in requests)
        
        # 통합 쿼리 생성 및 실행
        unified_params = {
            "start_time": min_time,
            "end_time": max_time,
            "queries": [r["params"]["query"] for r in requests]
        }
        
        # 결과를 개별 요청으로 분할하여 콜백 호출
        # ... 구현 세부사항
```

### 6.4 모니터링 및 관찰성 패턴

#### **6. 메트릭 수집 패턴**
```python
import prometheus_client
from prometheus_client import Counter, Histogram, Gauge
import structlog

class MCPMetricsCollector:
    """MCP 서버 메트릭 수집"""
    
    def __init__(self, server_name: str):
        self.server_name = server_name
        self.logger = structlog.get_logger("mcp_metrics")
        
        # Prometheus 메트릭 정의
        self.request_counter = Counter(
            'mcp_requests_total',
            'Total MCP requests',
            ['server', 'tool', 'status']
        )
        
        self.request_duration = Histogram(
            'mcp_request_duration_seconds',
            'MCP request duration',
            ['server', 'tool'],
            buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0, 30.0, 60.0]
        )
        
        self.active_connections = Gauge(
            'mcp_active_connections',
            'Active MCP connections',
            ['server']
        )
        
        self.circuit_breaker_state = Gauge(
            'mcp_circuit_breaker_state',
            'Circuit breaker state (0=closed, 1=half-open, 2=open)',
            ['server']
        )
        
        self.cache_hit_rate = Gauge(
            'mcp_cache_hit_rate',
            'Cache hit rate',
            ['server']
        )
    
    def record_execution(self, 
                        tool_name: str, 
                        success: bool, 
                        duration: float,
                        metadata: Optional[Dict[str, Any]] = None):
        """실행 메트릭 기록"""
        
        status = "success" if success else "error"
        
        # 카운터 증가
        self.request_counter.labels(
            server=self.server_name,
            tool=tool_name,
            status=status
        ).inc()
        
        # 실행 시간 기록
        self.request_duration.labels(
            server=self.server_name,
            tool=tool_name
        ).observe(duration)
        
        # 구조화 로그
        self.logger.info(
            "mcp_tool_execution",
            server=self.server_name,
            tool=tool_name,
            success=success,
            duration=duration,
            metadata=metadata or {}
        )
    
    def update_circuit_breaker_state(self, state: CircuitState):
        """서킷 브레이커 상태 업데이트"""
        state_value = {
            CircuitState.CLOSED: 0,
            CircuitState.HALF_OPEN: 1,
            CircuitState.OPEN: 2
        }[state]
        
        self.circuit_breaker_state.labels(
            server=self.server_name
        ).set(state_value)
    
    def update_cache_metrics(self, hit_rate: float):
        """캐시 메트릭 업데이트"""
        self.cache_hit_rate.labels(
            server=self.server_name
        ).set(hit_rate)
    
    def get_metrics_summary(self) -> Dict[str, Any]:
        """메트릭 요약 반환"""
        return {
            "server": self.server_name,
            "total_requests": self.request_counter._value.sum(),
            "average_duration": self.request_duration._sum.sum() / max(self.request_duration._count.sum(), 1),
            "active_connections": self.active_connections._value.get(),
            "circuit_breaker_state": self.circuit_breaker_state._value.get(),
            "cache_hit_rate": self.cache_hit_rate._value.get()
        }
```

### 6.5 배포 및 운영 패턴

#### **7. 설정 관리 패턴**
```python
import os
import yaml
import json
from pathlib import Path
from typing import Any, Dict, Optional

class MCPConfigManager:
    """MCP 서버 설정 관리"""
    
    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path or os.getenv("MCP_CONFIG_PATH", "/etc/mcp/config.yaml")
        self.config = {}
        self.watchers = []
        
        self._load_config()
        self._setup_env_overrides()
    
    def _load_config(self):
        """설정 파일 로드"""
        config_file = Path(self.config_path)
        
        if config_file.exists():
            with open(config_file, 'r') as f:
                if config_file.suffix.lower() == '.yaml':
                    self.config = yaml.safe_load(f)
                elif config_file.suffix.lower() == '.json':
                    self.config = json.load(f)
        else:
            # 기본 설정
            self.config = self._get_default_config()
    
    def _setup_env_overrides(self):
        """환경 변수 오버라이드 설정"""
        env_mappings = {
            "MCP_TIMEOUT": ["common", "timeout"],
            "MCP_RETRY_COUNT": ["common", "retry_count"],
            "MCP_CACHE_TTL": ["common", "cache_ttl"],
            "MCP_LOG_LEVEL": ["logging", "level"],
            "MCP_METRICS_ENABLED": ["metrics", "enabled"],
        }
        
        for env_var, config_path in env_mappings.items():
            env_value = os.getenv(env_var)
            if env_value:
                self._set_nested_config(config_path, env_value)
    
    def _set_nested_config(self, path: List[str], value: str):
        """중첩된 설정 값 설정"""
        current = self.config
        for key in path[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        
        # 타입 변환
        if value.lower() in ['true', 'false']:
            value = value.lower() == 'true'
        elif value.isdigit():
            value = int(value)
        elif '.' in value and value.replace('.', '').isdigit():
            value = float(value)
        
        current[path[-1]] = value
    
    def get(self, key: str, default: Any = None) -> Any:
        """설정 값 조회"""
        keys = key.split('.')
        current = self.config
        
        for k in keys:
            if isinstance(current, dict) and k in current:
                current = current[k]
            else:
                return default
        
        return current
    
    def get_server_config(self, server_name: str) -> Dict[str, Any]:
        """특정 서버 설정 조회"""
        server_config = self.get(f"servers.{server_name}", {})
        common_config = self.get("common", {})
        
        # 공통 설정과 병합
        merged_config = {**common_config, **server_config}
        return merged_config
    
    def _get_default_config(self) -> Dict[str, Any]:
        """기본 설정 반환"""
        return {
            "common": {
                "timeout": 60,
                "retry_count": 3,
                "retry_delay": 1,
                "enable_metrics": True,
                "enable_caching": True,
                "cache_ttl": 300,
                "cache_max_size": 1000
            },
            "logging": {
                "level": "INFO",
                "format": "structured",
                "output": "stdout"
            },
            "metrics": {
                "enabled": True,
                "port": 9090,
                "path": "/metrics"
            },
            "servers": {
                "kom-sdk": {
                    "timeout": 120,
                    "kubeconfig_path": "/etc/kubeconfig"
                },
                "prometheus": {
                    "url": "http://prometheus:9090",
                    "timeout": 30
                },
                "kubescape": {
                    "cache_dir": "/tmp/kubescape",
                    "timeout": 300
                },
                "fluentbit": {
                    "api_url": "http://fluentbit:2020",
                    "timeout": 60
                },
                "kubernetes": {
                    "kubeconfig_path": "/etc/kubeconfig", 
                    "timeout": 180
                }
            }
        }
```

### 6.6 테스트 패턴

#### **8. 통합 테스트 패턴**
```python
import pytest
import asyncio
from unittest.mock import AsyncMock, patch
import json

class MCPIntegrationTestBase:
    """MCP 통합 테스트 기본 클래스"""
    
    @pytest.fixture
    def mock_config(self):
        """테스트용 설정"""
        return {
            "timeout": 30,
            "retry_count": 2,
            "enable_metrics": False,
            "enable_caching": False
        }
    
    @pytest.fixture
    async def mcp_server(self, mock_config):
        """테스트용 MCP 서버"""
        server = self.create_server_instance(mock_config)
        await server.setup()
        yield server
        await server.cleanup()
    
    def create_server_instance(self, config):
        """서버 인스턴스 생성 (서브클래스에서 구현)"""
        raise NotImplementedError
    
    @pytest.mark.asyncio
    async def test_health_check(self, mcp_server):
        """기본 헬스체크 테스트"""
        result = await mcp_server.health_check()
        assert result.success
        assert result.tool_name == "health_check"
    
    @pytest.mark.asyncio
    async def test_tool_execution_with_timeout(self, mcp_server):
        """타임아웃 테스트"""
        with patch.object(mcp_server, '_execute_tool_impl') as mock_execute:
            # 타임아웃 시뮬레이션
            mock_execute.side_effect = asyncio.TimeoutError()
            
            result = await mcp_server.execute_tool_with_resilience(
                "test_tool", {}, timeout=1
            )
            
            assert not result.success
            assert "timeout" in result.error.lower()
    
    @pytest.mark.asyncio
    async def test_retry_mechanism(self, mcp_server):
        """재시도 메커니즘 테스트"""
        with patch.object(mcp_server, '_execute_tool_impl') as mock_execute:
            # 처음 두 번은 실패, 세 번째는 성공
            mock_execute.side_effect = [
                Exception("First failure"),
                Exception("Second failure"),
                MCPToolResult(
                    success=True,
                    data={"result": "success"},
                    execution_time=0.1,
                    tool_name="test_tool"
                )
            ]
            
            result = await mcp_server.execute_tool_with_resilience(
                "test_tool", {}
            )
            
            assert result.success
            assert mock_execute.call_count == 3

# 구체적인 서버 테스트 예제
class TestPrometheusIntegration(MCPIntegrationTestBase):
    """Prometheus MCP 통합 테스트"""
    
    def create_server_instance(self, config):
        return PrometheusMCPServer("http://localhost:9090")
    
    @pytest.mark.asyncio
    async def test_query_metrics(self, mcp_server):
        """메트릭 쿼리 테스트"""
        with patch('aiohttp.ClientSession.get') as mock_get:
            mock_response = AsyncMock()
            mock_response.status = 200
            mock_response.json.return_value = {
                "status": "success",
                "data": {
                    "result": [
                        {
                            "metric": {"__name__": "cpu_usage"},
                            "value": [1234567890, "0.5"]
                        }
                    ]
                }
            }
            mock_get.return_value.__aenter__.return_value = mock_response
            
            result = await mcp_server.query_metrics(
                query="cpu_usage",
                format_for_ai=True
            )
            
            assert result[0].type == "text"
            data = json.loads(result[0].text)
            assert data["query"] == "cpu_usage"
            assert len(data["metrics"]) == 1

# 성능 테스트 패턴
class MCPPerformanceTest:
    """MCP 성능 테스트"""
    
    @pytest.mark.asyncio
    async def test_concurrent_requests(self, mcp_server):
        """동시 요청 처리 테스트"""
        concurrent_requests = 50
        
        async def make_request():
            return await mcp_server.execute_tool_with_resilience(
                "test_tool", {"param": "value"}
            )
        
        tasks = [make_request() for _ in range(concurrent_requests)]
        results = await asyncio.gather(*tasks)
        
        successful_results = [r for r in results if r.success]
        assert len(successful_results) >= concurrent_requests * 0.9  # 90% 성공률
    
    @pytest.mark.asyncio
    async def test_memory_usage(self, mcp_server):
        """메모리 사용량 테스트"""
        import psutil
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss
        
        # 대량 요청 처리
        for i in range(1000):
            await mcp_server.execute_tool_with_resilience(
                "test_tool", {"iteration": i}
            )
            
            if i % 100 == 0:
                gc.collect()  # 가비지 컬렉션 강제 실행
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # 메모리 증가량이 100MB 미만이어야 함
        assert memory_increase < 100 * 1024 * 1024
```

---

## 다음 단계

MCP 통합 패턴을 완료했다면, 다음으로 실제 운영 시나리오 구현을 살펴보세요.

**[시나리오 구현 →](../scenarios/01-performance-analysis.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: MCP 개발자, 시스템 아키텍트, 플랫폼 엔지니어
- **필수 배경 지식**: MCP Protocol, 분산 시스템 패턴, Python 비동기 프로그래밍
- **예상 읽기 시간**: 35분