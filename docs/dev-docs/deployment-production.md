# 배포 및 프로덕션 운영 가이드

## 🚀 AWS-Bedrock-Deployment-Configuration

프로덕션 환경에서 Strands Agents 시스템의 안정적인 배포와 **Production-Monitoring-Observability**를 통한 운영 모니터링 방법을 다룹니다.

### 1. AWS Bedrock 모델 설정

```python
# production_config.py
from strands.models import BedrockModel
import boto3
from botocore.config import Config

def create_production_model():
    """프로덕션용 Bedrock 모델 설정"""
    
    # 프로덕션 boto3 세션 설정
    boto_config = Config(
        retries={"max_attempts": 3, "mode": "adaptive"},
        connect_timeout=10,
        read_timeout=120,
        max_pool_connections=50
    )
    
    session = boto3.Session(
        region_name="us-west-2"  # 서비스 지역
    )
    
    # Bedrock 모델 구성
    bedrock_model = BedrockModel(
        model_id="us.anthropic.claude-sonnet-4-20250514-v1:0",
        boto_session=session,
        boto_client_config=boto_config,
        temperature=0.3,
        max_tokens=4000,
        # 프로덕션용 캐싱 설정
        cache_prompt="default",
        cache_tools="default",
        # 가드레일 설정
        guardrail_id=os.getenv("BEDROCK_GUARDRAIL_ID"),
        guardrail_version="DRAFT"
    )
    
    return bedrock_model

# 환경별 설정
PRODUCTION_CONFIG = {
    "model": create_production_model(),
    "max_concurrent_executions": 50,
    "execution_timeout": 1800,  # 30 minutes
    "retry_attempts": 3,
    "enable_caching": True,
    "log_level": "INFO"
}
```

### 2. 컨테이너 배포 설정

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app

# 시스템 패키지 설치
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Python 의존성 설치
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 애플리케이션 코드 복사
COPY . .

# 포트 노출
EXPOSE 8000

# 헬스체크 설정
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# 프로덕션 서버 실행
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

## 📊 Production-Monitoring-Observability

### 1. OpenTelemetry 통합

```python
from strands.telemetry import StrandsTelemetry
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.exporter.otlp.proto.grpc.metric_exporter import OTLPMetricExporter

def setup_observability():
    """프로덕션 관찰성 설정"""
    
    telemetry = StrandsTelemetry()
    
    # OTLP 익스포터 설정 (Jaeger, AWS X-Ray 등)
    telemetry.setup_otlp_exporter(
        endpoint=os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://jaeger:14250"),
        headers={"service.name": "json-process-automation"}
    )
    
    # 메트릭 익스포터
    telemetry.setup_metrics_exporter(
        OTLPMetricExporter(
            endpoint=os.getenv("OTEL_METRICS_ENDPOINT"),
            headers={"service.name": "json-process-automation"}
        )
    )
    
    return telemetry

# 애플리케이션 시작 시 설정
telemetry = setup_observability()
```

### 2. 프로덕션 로깅

```python
import logging
import json
from datetime import datetime

class ProductionLogger:
    def __init__(self):
        self.logger = logging.getLogger("process_automation")
        self.logger.setLevel(logging.INFO)
        
        # 구조화된 로깅 핸들러
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '{"timestamp": "%(asctime)s", "level": "%(levelname)s", '
            '"service": "json-process-automation", "message": %(message)s}'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
    
    def log_execution_start(self, session_id: str, process_id: str):
        self.logger.info(json.dumps({
            "event": "execution_started",
            "session_id": session_id,
            "process_id": process_id,
            "timestamp": datetime.now().isoformat()
        }))
    
    def log_execution_complete(self, session_id: str, duration: float, steps_count: int):
        self.logger.info(json.dumps({
            "event": "execution_completed",
            "session_id": session_id,
            "duration_seconds": duration,
            "steps_completed": steps_count,
            "timestamp": datetime.now().isoformat()
        }))

# 전역 로거 인스턴스
prod_logger = ProductionLogger()
```

### 3. 시스템 메트릭 수집

```python
from prometheus_client import Counter, Histogram, Gauge, start_http_server

# Prometheus 메트릭 정의
PROCESS_EXECUTIONS_TOTAL = Counter(
    'process_executions_total', 
    'Total number of process executions',
    ['process_id', 'status']
)

EXECUTION_DURATION = Histogram(
    'execution_duration_seconds',
    'Process execution duration in seconds',
    ['process_id']
)

ACTIVE_EXECUTIONS = Gauge(
    'active_executions',
    'Number of currently active executions'
)

AGENT_RESPONSES = Histogram(
    'agent_response_time_seconds',
    'Agent response time in seconds',
    ['agent_type', 'tool_used']
)

class MetricsCollector:
    @staticmethod
    def record_execution_start(process_id: str):
        ACTIVE_EXECUTIONS.inc()
        PROCESS_EXECUTIONS_TOTAL.labels(process_id=process_id, status='started').inc()
    
    @staticmethod
    def record_execution_complete(process_id: str, duration: float, success: bool):
        ACTIVE_EXECUTIONS.dec()
        status = 'success' if success else 'failed'
        PROCESS_EXECUTIONS_TOTAL.labels(process_id=process_id, status=status).inc()
        EXECUTION_DURATION.labels(process_id=process_id).observe(duration)
    
    @staticmethod
    def record_agent_response(agent_type: str, tool_used: str, response_time: float):
        AGENT_RESPONSES.labels(agent_type=agent_type, tool_used=tool_used).observe(response_time)

# 메트릭 서버 시작 (포트 8001)
start_http_server(8001)
```

## ⚙️ 프로덕션 최적화

### 리소스 관리 및 스케일링

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor

class ProductionExecutionManager:
    def __init__(self, max_workers: int = 20):
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self.semaphore = asyncio.Semaphore(max_workers)
        self.metrics = MetricsCollector()
    
    async def execute_with_limits(self, session_id: str, process_id: str, input_data: dict):
        """리소스 제한이 적용된 실행"""
        
        async with self.semaphore:
            start_time = time.time()
            self.metrics.record_execution_start(process_id)
            
            try:
                # 타임아웃 적용된 실행
                result = await asyncio.wait_for(
                    self._execute_process(session_id, process_id, input_data),
                    timeout=PRODUCTION_CONFIG["execution_timeout"]
                )
                
                duration = time.time() - start_time
                self.metrics.record_execution_complete(process_id, duration, True)
                
                return result
                
            except asyncio.TimeoutError:
                self.metrics.record_execution_complete(process_id, 
                    time.time() - start_time, False)
                raise HTTPException(status_code=408, detail="실행 시간 초과")
            
            except Exception as e:
                self.metrics.record_execution_complete(process_id, 
                    time.time() - start_time, False)
                raise

# 애플리케이션에 적용
execution_manager = ProductionExecutionManager()

@app.post("/api/v1/process/{process_id}/execute")
async def execute_process_production(process_id: str, request: ProcessExecuteRequest):
    session_id = str(uuid.uuid4())
    
    return await execution_manager.execute_with_limits(
        session_id, process_id, request.input_data
    )
```

이러한 프로덕션 설정을 통해 안정적이고 확장 가능한 시스템 운영이 가능합니다.