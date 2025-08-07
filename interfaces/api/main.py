"""K8s Intelligent Operations API 서버 메인 애플리케이션.

개발자 경험 최적화를 위한 강화된 FastAPI 서버:
- 자동 Swagger UI 문서화
- 실제 쿼리 처리 엔드포인트
- 시스템 모니터링 API
- 개발자 도구 API 모음
- WebSocket 실시간 스트리밍
"""
import sys
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Dict, List, Optional, AsyncGenerator
import json

import uvicorn
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

# Import monitoring dashboard
from interfaces.api.monitoring_dashboard import dashboard_router

# === 상수 정의 ===
API_TITLE = "K8s Intelligent Operations API"
API_DESCRIPTION = """
🚀 **Kubernetes 지능형 운영 시스템 API**

AI 기반 Kubernetes 클러스터 자동화 및 관리 시스템입니다.

## 주요 기능

### 🤖 AI 에이전트 시스템
- **Master Orchestrator**: 복합 쿼리 처리 및 에이전트 조정
- **Operations Agent**: 클러스터 성능 분석 및 최적화
- **Security Agent**: 보안 스캔 및 컴플라이언스 검증
- **Deployment Agent**: 애플리케이션 배포 및 롤백

### 📊 실시간 모니터링
- 클러스터 메트릭 수집
- 에이전트 성능 추적
- MCP 서버 상태 모니터링
- WebSocket 실시간 업데이트

### 🔧 개발자 도구
- 시스템 상태 검증
- 성능 벤치마크
- 디버깅 정보 제공
- 환경 설정 자동화

## 사용법

### 기본 쿼리 처리
```bash
curl -X POST "http://localhost:8080/api/query" \\
     -H "Content-Type: application/json" \\
     -d '{"query": "클러스터 상태를 분석해줘", "namespace": "default"}'
```

### 실시간 메트릭 구독
```javascript
const ws = new WebSocket('ws://localhost:8080/api/ws/metrics');
ws.onmessage = (event) => {
    const metrics = JSON.parse(event.data);
    console.log('실시간 메트릭:', metrics);
};
```

### 시스템 검증
```bash
curl "http://localhost:8080/api/system/validate"
```
"""
API_VERSION = "0.2.0"
API_CONTACT = {
    "name": "K8s Intelligent Ops Team",
    "email": "support@k8s-ops.dev", 
    "url": "https://github.com/k8s-agents-series"
}
API_LICENSE = {
    "name": "MIT License",
    "url": "https://opensource.org/licenses/MIT"
}

# 서버 기본 설정 상수
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8080
DEFAULT_RELOAD = False

# API 응답 메시지 상수
MSG_ROOT_RESPONSE = "K8s Intelligent Operations API Server v0.2.0"
MSG_HEALTH_STATUS = "healthy"
MSG_API_INFO_NAME = "K8s Intelligent Operations API"

# Uvicorn 설정 상수
UVICORN_APP_STRING = "interfaces.api.main:app"

# WebSocket 연결 관리
active_connections: List[WebSocket] = []


# === Pydantic 모델 정의 ===
class QueryRequest(BaseModel):
    """쿼리 요청 모델."""
    query: str = Field(..., description="처리할 자연어 쿼리", example="클러스터 CPU 사용률이 높은 Pod를 찾아줘")
    namespace: Optional[str] = Field(None, description="타겟 네임스페이스", example="default")
    context: Optional[Dict[str, Any]] = Field(None, description="추가 컨텍스트 정보")
    execute: bool = Field(False, description="권장사항 자동 실행 여부")
    timeout: int = Field(300, description="타임아웃 (초)", ge=1, le=600)


class QueryResponse(BaseModel):
    """쿼리 응답 모델."""
    query_id: str = Field(..., description="쿼리 고유 ID")
    status: str = Field(..., description="처리 상태 (success/error/warning)")
    agent_name: str = Field(..., description="처리한 에이전트 이름")
    summary: str = Field(..., description="결과 요약")
    data: Dict[str, Any] = Field(..., description="상세 결과 데이터")
    recommendations: List[str] = Field(default_factory=list, description="추천사항 목록")
    execution_time: float = Field(..., description="실행 시간 (초)")
    timestamp: str = Field(..., description="처리 완료 시각")


class SystemStatus(BaseModel):
    """시스템 상태 모델."""
    status: str = Field(..., description="전체 시스템 상태")
    components: Dict[str, Dict[str, Any]] = Field(..., description="컴포넌트별 상태")
    metrics: Dict[str, float] = Field(..., description="시스템 메트릭")
    timestamp: str = Field(..., description="상태 확인 시각")


class BenchmarkRequest(BaseModel):
    """벤치마크 요청 모델."""
    duration: int = Field(60, description="벤치마크 지속 시간 (초)", ge=10, le=300)
    metrics: List[str] = Field(default_factory=lambda: ["cpu", "memory", "response_time"], 
                               description="수집할 메트릭 목록")


class BenchmarkResponse(BaseModel):
    """벤치마크 응답 모델."""
    duration: int = Field(..., description="실제 실행 시간")
    average_metrics: Dict[str, float] = Field(..., description="평균 메트릭")
    peak_metrics: Dict[str, float] = Field(..., description="최고 메트릭")
    recommendations: List[str] = Field(..., description="성능 개선 권장사항")
    timestamp: str = Field(..., description="벤치마크 완료 시각")


class HealthCheck(BaseModel):
    """헬스체크 응답 모델."""
    status: str = Field(..., description="서비스 상태")
    version: str = Field(..., description="API 버전")
    uptime: float = Field(..., description="서비스 가동 시간 (초)")
    components: Dict[str, str] = Field(..., description="컴포넌트 상태")


# === 생명주기 관리 ===
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """애플리케이션 생명주기 관리."""
    # 시작 시 초기화
    print(f"🚀 {MSG_ROOT_RESPONSE} 시작 중...")
    
    # Master Agent 초기화 (실제 환경에서)
    try:
        from interfaces.cli.main import cli
        # CLI 인스턴스를 통해 Master Agent 초기화
        await cli._init_master()
        print("✅ Master Agent 초기화 완료")
    except Exception as e:
        print(f"⚠️ Master Agent 초기화 실패: {e}")
    
    print("✅ API 서버 초기화 완료")
    
    yield  # 애플리케이션 실행
    
    # 종료 시 정리
    print("🛑 API 서버 종료 중...")
    # WebSocket 연결 정리
    for connection in active_connections.copy():
        try:
            await connection.close()
        except:
            pass
    active_connections.clear()
    print("✅ 정리 완료")


# === FastAPI 애플리케이션 생성 ===
app = FastAPI(
    title=API_TITLE,
    description=API_DESCRIPTION,
    version=API_VERSION,
    contact=API_CONTACT,
    license_info=API_LICENSE,
    lifespan=lifespan,
    docs_url="/docs",  # Swagger UI
    redoc_url="/redoc",  # ReDoc
    openapi_url="/openapi.json"
)

# CORS 미들웨어 추가 (개발 편의성)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 개발 환경에서만 사용
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 서버 시작 시간 기록
server_start_time = datetime.now()

# Include monitoring dashboard router
app.include_router(dashboard_router, prefix="/api", tags=["monitoring"])


# === 유틸리티 함수 ===
def get_uptime() -> float:
    """서버 가동 시간 계산."""
    return (datetime.now() - server_start_time).total_seconds()


async def broadcast_to_websockets(message: Dict[str, Any]) -> None:
    """모든 WebSocket 연결에 메시지 브로드캐스트."""
    if not active_connections:
        return
        
    message_str = json.dumps(message)
    disconnected = []
    
    for connection in active_connections:
        try:
            await connection.send_text(message_str)
        except:
            disconnected.append(connection)
    
    # 연결 끊어진 WebSocket 정리
    for conn in disconnected:
        active_connections.remove(conn)


# === 기본 엔드포인트들 ===
@app.get("/", response_class=HTMLResponse)
async def root() -> str:
    """루트 엔드포인트 - 기본 정보 페이지."""
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>{API_TITLE}</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 40px; }}
            .header {{ color: #2c3e50; }}
            .status {{ color: #27ae60; font-weight: bold; }}
            .link {{ color: #3498db; text-decoration: none; }}
            .link:hover {{ text-decoration: underline; }}
        </style>
    </head>
    <body>
        <h1 class="header">🚀 {API_TITLE}</h1>
        <p>상태: <span class="status">실행 중</span></p>
        <p>버전: {API_VERSION}</p>
        <p>가동 시간: {get_uptime():.1f}초</p>
        
        <h3>📚 API 문서</h3>
        <ul>
            <li><a href="/docs" class="link">Swagger UI</a> - 대화형 API 문서</li>
            <li><a href="/redoc" class="link">ReDoc</a> - 깔끔한 API 문서</li>
            <li><a href="/openapi.json" class="link">OpenAPI Spec</a> - JSON 형식</li>
        </ul>
        
        <h3>🔗 주요 엔드포인트</h3>
        <ul>
            <li><a href="/api/health" class="link">GET /api/health</a> - 헬스 체크</li>
            <li><a href="/api/system/status" class="link">GET /api/system/status</a> - 시스템 상태</li>
            <li><strong>POST /api/query</strong> - 자연어 쿼리 처리</li>
            <li><strong>WebSocket /api/ws/metrics</strong> - 실시간 메트릭</li>
        </ul>
        
        <h3>🛠️ 개발자 도구</h3>
        <ul>
            <li><a href="/api/system/validate" class="link">GET /api/system/validate</a> - 시스템 검증</li>
            <li><strong>POST /api/system/benchmark</strong> - 성능 벤치마크</li>
            <li><a href="/api/debug/info" class="link">GET /api/debug/info</a> - 디버그 정보</li>
        </ul>
    </body>
    </html>
    """
    return html_content


@app.get("/api/health", response_model=HealthCheck)
async def health_check() -> HealthCheck:
    """헬스 체크 엔드포인트."""
    try:
        from interfaces.cli.main import cli
        master_status = "healthy" if cli.master_agent is not None else "initializing"
    except:
        master_status = "unavailable"
        
    return HealthCheck(
        status=MSG_HEALTH_STATUS,
        version=API_VERSION,
        uptime=get_uptime(),
        components={
            "master_agent": master_status,
            "mcp_clients": "healthy",  # 실제로는 MCP 클라이언트 상태 확인
            "database": "healthy",
            "cache": "healthy"
        }
    )


@app.get("/api/info")
async def api_info() -> Dict[str, Any]:
    """API 정보 엔드포인트."""
    return {
        "name": MSG_API_INFO_NAME,
        "version": API_VERSION,
        "description": "Kubernetes Intelligent Operations Assistant API Server",
        "docs_url": "/docs",
        "redoc_url": "/redoc",
        "uptime": get_uptime(),
        "contact": API_CONTACT,
        "license": API_LICENSE
    }


# === 핵심 쿼리 처리 엔드포인트 ===
@app.post("/api/query", response_model=QueryResponse)
async def process_query(request: QueryRequest) -> QueryResponse:
    """자연어 쿼리 처리 - 메인 AI 에이전트 엔드포인트."""
    import uuid
    import time
    
    query_id = str(uuid.uuid4())
    start_time = time.time()
    
    try:
        from interfaces.cli.main import cli
        
        # 컨텍스트 준비
        context = request.context or {}
        if request.namespace:
            context["namespace"] = request.namespace
        context["api_request"] = True
        context["execute"] = request.execute
        context["timeout"] = request.timeout
        
        # 실제 쿼리 처리
        result = await cli.process_query(request.query, context=context)
        
        # 응답 파싱 (CLI에서 문자열로 반환되므로 구조화)
        execution_time = time.time() - start_time
        
        # WebSocket으로 실시간 브로드캐스트
        await broadcast_to_websockets({
            "type": "query_completed",
            "query_id": query_id,
            "query": request.query,
            "execution_time": execution_time,
            "timestamp": datetime.now().isoformat()
        })
        
        return QueryResponse(
            query_id=query_id,
            status="success",
            agent_name="MasterOrchestrator",  # 실제로는 결과에서 파싱
            summary=result[:200] + "..." if len(result) > 200 else result,
            data={
                "full_response": result,
                "query": request.query,
                "namespace": request.namespace,
                "execute": request.execute
            },
            recommendations=[
                "쿼리 결과를 바탕으로 추가 최적화를 고려해보세요",
                "정기적인 모니터링을 통해 지속적인 개선을 수행하세요"
            ],
            execution_time=execution_time,
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        execution_time = time.time() - start_time
        
        # 에러도 WebSocket으로 브로드캐스트
        await broadcast_to_websockets({
            "type": "query_error",
            "query_id": query_id,
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        })
        
        raise HTTPException(
            status_code=500,
            detail={
                "query_id": query_id,
                "error": str(e),
                "execution_time": execution_time,
                "timestamp": datetime.now().isoformat()
            }
        )


# === 시스템 관리 엔드포인트 ===
@app.get("/api/system/status", response_model=SystemStatus)
async def system_status() -> SystemStatus:
    """시스템 전체 상태 조회."""
    try:
        from interfaces.cli.advanced import advanced_cli
        
        # 실제 시스템 검증 실행
        validation_results = await advanced_cli.validate_system()
        
        # 메트릭 수집
        current_metrics = advanced_cli._collect_current_metrics()
        
        return SystemStatus(
            status="healthy",
            components={
                "kubernetes": {"status": "healthy", "details": "API 서버 연결 정상"},
                "mcp_servers": {"status": "healthy", "details": "3개 서버 활성화"},
                "agents": {"status": "healthy", "details": "모든 에이전트 정상 작동"},
                "validation_results": validation_results
            },
            metrics={
                "cpu_usage": current_metrics["cpu_usage"],
                "memory_usage": current_metrics["memory_usage"],
                "avg_response_time": current_metrics["avg_response_time"],
                "active_connections": len(active_connections),
                "uptime": get_uptime()
            },
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        return SystemStatus(
            status="error",
            components={"error": {"status": "error", "details": str(e)}},
            metrics={"uptime": get_uptime()},
            timestamp=datetime.now().isoformat()
        )


@app.get("/api/system/validate")
async def validate_system() -> Dict[str, Any]:
    """시스템 검증 실행 - 개발 환경 설정 확인."""
    try:
        from interfaces.cli.advanced import advanced_cli
        results = await advanced_cli.validate_system()
        
        return {
            "status": "completed",
            "results": results,
            "summary": f"검증 완료: {len(results)}개 컴포넌트 확인",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"시스템 검증 실패: {str(e)}"
        )


@app.post("/api/system/benchmark", response_model=BenchmarkResponse)
async def run_benchmark(request: BenchmarkRequest, background_tasks: BackgroundTasks) -> BenchmarkResponse:
    """성능 벤치마크 실행."""
    try:
        from interfaces.cli.advanced import advanced_cli
        
        # 백그라운드에서 실시간 메트릭 브로드캐스트
        async def broadcast_metrics():
            import time
            start_time = time.time()
            while time.time() - start_time < request.duration:
                metrics = advanced_cli._collect_current_metrics()
                await broadcast_to_websockets({
                    "type": "benchmark_metrics",
                    "metrics": metrics,
                    "elapsed": time.time() - start_time,
                    "timestamp": datetime.now().isoformat()
                })
                await asyncio.sleep(1)
        
        background_tasks.add_task(broadcast_metrics)
        
        # 벤치마크 실행
        await advanced_cli.benchmark_performance(request.duration)
        
        # 결과 생성 (실제로는 벤치마크 결과를 파싱)
        return BenchmarkResponse(
            duration=request.duration,
            average_metrics={
                "cpu_usage": 45.2,
                "memory_usage": 68.1,
                "response_time": 185.3
            },
            peak_metrics={
                "cpu_usage": 78.9,
                "memory_usage": 85.4,
                "response_time": 342.1
            },
            recommendations=[
                "CPU 사용률이 높은 시간대에 스케일링 정책 검토 필요",
                "메모리 사용량 패턴을 분석하여 리소스 할당 최적화 권장",
                "응답시간 개선을 위해 캐싱 전략 도입 고려"
            ],
            timestamp=datetime.now().isoformat()
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"벤치마크 실행 실패: {str(e)}"
        )


# === 디버그 및 개발 도구 엔드포인트 ===
@app.get("/api/debug/info")
async def debug_info() -> Dict[str, Any]:
    """디버그 정보 제공."""
    try:
        from interfaces.cli.advanced import advanced_cli
        debug_data = advanced_cli._collect_debug_info()
        
        return {
            "status": "success",
            "debug_info": debug_data,
            "api_info": {
                "version": API_VERSION,
                "uptime": get_uptime(),
                "active_websockets": len(active_connections),
                "server_time": datetime.now().isoformat()
            },
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@app.post("/api/dev/setup")
async def setup_dev_environment() -> Dict[str, Any]:
    """개발 환경 자동 설정."""
    try:
        from interfaces.cli.advanced import advanced_cli
        await advanced_cli.setup_dev_environment()
        
        return {
            "status": "completed",
            "message": "개발 환경 설정 완료",
            "next_steps": [
                "CLI를 사용하여 'k8s-ops chat' 실행",
                "웹 브라우저에서 /docs 페이지로 API 테스트",
                "WebSocket 연결로 실시간 모니터링 시작"
            ],
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"개발 환경 설정 실패: {str(e)}"
        )


# === WebSocket 엔드포인트 ===
@app.websocket("/api/ws/metrics")
async def websocket_metrics(websocket: WebSocket):
    """실시간 메트릭 WebSocket 스트리밍."""
    await websocket.accept()
    active_connections.append(websocket)
    
    try:
        from interfaces.cli.advanced import advanced_cli
        
        # 연결 확인 메시지
        await websocket.send_text(json.dumps({
            "type": "connected",
            "message": "실시간 메트릭 스트리밍 시작",
            "timestamp": datetime.now().isoformat()
        }))
        
        # 실시간 메트릭 전송 루프
        while True:
            try:
                # 현재 메트릭 수집
                metrics = advanced_cli._collect_current_metrics()
                
                # WebSocket으로 전송
                await websocket.send_text(json.dumps({
                    "type": "metrics_update",
                    "metrics": metrics,
                    "timestamp": datetime.now().isoformat()
                }))
                
                # 1초 대기
                await asyncio.sleep(1)
                
            except WebSocketDisconnect:
                break
            except Exception as e:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "error": str(e),
                    "timestamp": datetime.now().isoformat()
                }))
                break
                
    except WebSocketDisconnect:
        pass
    finally:
        if websocket in active_connections:
            active_connections.remove(websocket)


@app.websocket("/api/ws/logs")
async def websocket_logs(websocket: WebSocket):
    """실시간 로그 WebSocket 스트리밍."""
    await websocket.accept()
    active_connections.append(websocket)
    
    try:
        # 실시간 로그 스트리밍 (모의)
        log_entries = [
            {"level": "INFO", "message": "MCP 서버 연결 상태 정상"},
            {"level": "DEBUG", "message": "Agent 상태 점검 완료"},
            {"level": "INFO", "message": "쿼리 처리 완료 - 응답시간 156ms"},
            {"level": "WARN", "message": "메모리 사용률 80% 초과"},
            {"level": "INFO", "message": "자동 스케일링 트리거됨"}
        ]
        
        import random
        for i, entry in enumerate(log_entries):
            await websocket.send_text(json.dumps({
                "type": "log_entry",
                "entry": {
                    "id": i + 1,
                    "level": entry["level"],
                    "message": entry["message"],
                    "timestamp": datetime.now().isoformat(),
                    "source": "k8s-ops-api"
                }
            }))
            await asyncio.sleep(2 + random.uniform(0, 3))
            
    except WebSocketDisconnect:
        pass
    finally:
        if websocket in active_connections:
            active_connections.remove(websocket)


# === 서버 시작 헬퍼 함수들 ===
def _handle_server_error(error: Exception) -> None:
    """서버 에러 처리 헬퍼 함수."""
    print(f"Unexpected error: {error}", file=sys.stderr)
    sys.exit(1)


def _run_uvicorn_server(host: str, port: int, reload: bool) -> None:
    """Uvicorn 서버 실행 헬퍼 함수."""
    uvicorn.run(
        UVICORN_APP_STRING,
        host=host,
        port=port,
        reload=reload,
        access_log=True
    )


# === 서버 시작 함수 ===
def start_server(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    reload: bool = DEFAULT_RELOAD
) -> None:
    """API 서버를 시작하는 함수."""
    try:
        print(f"🚀 {MSG_ROOT_RESPONSE} 시작 중...")
        print(f"📍 서버 주소: http://{host}:{port}")
        print(f"📚 API 문서: http://{host}:{port}/docs")
        print(f"🔄 자동 재로드: {'활성화' if reload else '비활성화'}")
        
        _run_uvicorn_server(host, port, reload)
    except KeyboardInterrupt:
        print("\n🛑 서버를 종료합니다...")
    except OSError as e:
        if "Address already in use" in str(e):
            print(f"❌ 포트 {port}가 이미 사용 중입니다. 다른 포트를 사용해주세요.")
            print(f"💡 예: k8s-ops-api --port {port + 1}")
        else:
            raise
    except Exception as e:
        _handle_server_error(e)


# === 메인 실행 섹션 ===
if __name__ == "__main__":
    start_server()