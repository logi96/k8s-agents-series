# K8s 지능형 운영 시스템 - API 설계

> **K8s 지능형 운영 시스템** - RESTful API 및 MCP 통합 설계  
> 확장 가능하고 안전한 API 아키텍처로 다양한 클라이언트 지원

## 📖 문서 네비게이션

- [CLI 구현](01-cli-implementation.md)
- **[API 설계](02-api-design.md)** ← 현재 문서
- [사용자 경험](03-user-experience.md)

---

## 1. API 아키텍처 개요

### 1.1 API 설계 원칙

```yaml
API 설계 철학:

1. RESTful 설계:
   - 리소스 중심 URL 구조
   - HTTP 메서드의 의미론적 사용
   - 상태 비저장(Stateless) 설계
   - 캐시 가능한 응답

2. 확장성과 유연성:
   - 버전 관리 지원
   - 페이징 및 필터링
   - 비동기 작업 지원
   - 웹훅 및 실시간 업데이트

3. 보안 우선:
   - JWT 기반 인증
   - RBAC 권한 관리
   - API 키 관리
   - 요청 제한 및 모니터링

4. 개발자 친화적:
   - OpenAPI 3.0 명세
   - 상세한 에러 메시지
   - SDK 및 클라이언트 라이브러리
   - 포괄적인 문서화
```

### 1.2 API 계층 구조

```python
# interfaces/api/src/main.py - FastAPI 메인 애플리케이션
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import StreamingResponse
import asyncio
from typing import Optional, List, Dict, Any
from datetime import datetime
import json

# API 메타데이터
app = FastAPI(
    title="K8s Intelligent Operations API",
    description="AI-powered Kubernetes operations and management API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)

# 미들웨어
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 프로덕션에서는 제한 필요
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(GZipMiddleware, minimum_size=1000)

# 보안 설정
security = HTTPBearer()

# 전역 의존성
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """JWT 토큰 검증 및 사용자 정보 추출"""
    token = credentials.credentials
    user = await verify_jwt_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid authentication token")
    return user

async def get_master_agent():
    """마스터 에이전트 인스턴스 획득"""
    from k8s_ops.agents.master import MasterOrchestrator
    return MasterOrchestrator()

# API 라우터 포함
from .routers import (
    queries, analysis, optimization, security, 
    troubleshooting, monitoring, administration
)

app.include_router(queries.router, prefix="/api/v1", tags=["queries"])
app.include_router(analysis.router, prefix="/api/v1", tags=["analysis"])
app.include_router(optimization.router, prefix="/api/v1", tags=["optimization"])
app.include_router(security.router, prefix="/api/v1", tags=["security"])
app.include_router(troubleshooting.router, prefix="/api/v1", tags=["troubleshooting"])
app.include_router(monitoring.router, prefix="/api/v1", tags=["monitoring"])
app.include_router(administration.router, prefix="/api/v1", tags=["admin"])
```

## 2. 핵심 API 엔드포인트

### 2.1 자연어 쿼리 API

```python
# interfaces/api/src/routers/queries.py
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
import asyncio
from datetime import datetime

router = APIRouter()

class QueryRequest(BaseModel):
    """자연어 쿼리 요청 모델"""
    query: str = Field(..., description="Natural language query", min_length=1, max_length=1000)
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")
    namespace: Optional[str] = Field(None, description="Default namespace")
    timeout: Optional[int] = Field(300, description="Query timeout in seconds", ge=10, le=600)
    streaming: Optional[bool] = Field(False, description="Enable streaming response")
    language: Optional[str] = Field("auto", description="Query language (auto, ko, en)")

class QueryResponse(BaseModel):
    """자연어 쿼리 응답 모델"""
    query_id: str = Field(..., description="Unique query identifier")
    status: str = Field(..., description="Query status (completed, failed, processing)")
    response: str = Field(..., description="AI agent response")
    execution_time: float = Field(..., description="Query execution time in seconds")
    agent_chain: List[str] = Field(..., description="Chain of agents involved")
    metadata: Dict[str, Any] = Field(..., description="Additional metadata")
    timestamp: datetime = Field(..., description="Response timestamp")

@router.post("/query", response_model=QueryResponse)
async def process_natural_language_query(
    request: QueryRequest,
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_user),
    master_agent = Depends(get_master_agent)
):
    """자연어 쿼리 처리"""
    
    query_id = generate_query_id()
    start_time = time.time()
    
    try:
        # 권한 검증
        await verify_query_permissions(current_user, request.query, request.namespace)
        
        # 쿼리 컨텍스트 구성
        context = {
            "user_id": current_user.id,
            "namespace": request.namespace,
            "language": request.language,
            **(request.context or {})
        }
        
        # 스트리밍 응답 처리
        if request.streaming:
            return StreamingResponse(
                stream_query_response(master_agent, request.query, context, query_id),
                media_type="text/event-stream"
            )
        
        # 비동기 쿼리 처리
        response = await asyncio.wait_for(
            master_agent.process(request.query, context),
            timeout=request.timeout
        )
        
        execution_time = time.time() - start_time
        
        # 백그라운드에서 쿼리 로깅
        background_tasks.add_task(
            log_query_execution, 
            query_id, request, response, execution_time, current_user.id
        )
        
        return QueryResponse(
            query_id=query_id,
            status="completed",
            response=response,
            execution_time=execution_time,
            agent_chain=get_agent_execution_chain(),
            metadata={
                "query_length": len(request.query),
                "context_provided": bool(request.context),
                "user_permissions": current_user.permissions
            },
            timestamp=datetime.now()
        )
        
    except asyncio.TimeoutError:
        raise HTTPException(
            status_code=408,
            detail=f"Query timeout after {request.timeout} seconds"
        )
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Query processing failed: {str(e)}"
        )

async def stream_query_response(master_agent, query: str, context: Dict, query_id: str):
    """스트리밍 쿼리 응답 생성"""
    
    yield f"data: {json.dumps({'type': 'start', 'query_id': query_id})}\n\n"
    
    try:
        async for chunk in master_agent.process_streaming(query, context):
            data = {
                'type': 'chunk',
                'query_id': query_id,
                'content': chunk,
                'timestamp': datetime.now().isoformat()
            }
            yield f"data: {json.dumps(data)}\n\n"
        
        yield f"data: {json.dumps({'type': 'end', 'query_id': query_id})}\n\n"
        
    except Exception as e:
        error_data = {
            'type': 'error',
            'query_id': query_id,
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }
        yield f"data: {json.dumps(error_data)}\n\n"

@router.get("/query/{query_id}", response_model=QueryResponse)
async def get_query_result(
    query_id: str,
    current_user = Depends(get_current_user)
):
    """쿼리 결과 조회"""
    
    # 쿼리 결과 데이터베이스에서 조회
    query_result = await get_query_from_db(query_id, current_user.id)
    
    if not query_result:
        raise HTTPException(status_code=404, detail="Query not found")
    
    return query_result

@router.get("/queries", response_model=List[QueryResponse])
async def list_user_queries(
    limit: int = 50,
    offset: int = 0,
    status: Optional[str] = None,
    current_user = Depends(get_current_user)
):
    """사용자 쿼리 목록 조회"""
    
    queries = await get_user_queries(
        user_id=current_user.id,
        limit=limit,
        offset=offset,
        status=status
    )
    
    return queries
```

### 2.2 클러스터 분석 API

```python
# interfaces/api/src/routers/analysis.py
from fastapi import APIRouter, Query, Depends
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from enum import Enum

router = APIRouter()

class AnalysisType(str, Enum):
    PERFORMANCE = "performance"
    RESOURCES = "resources"
    HEALTH = "health"
    COSTS = "costs"
    ALL = "all"

class AnalysisRequest(BaseModel):
    analysis_type: AnalysisType = Field(..., description="Type of analysis to perform")
    namespace: Optional[str] = Field(None, description="Target namespace")
    resource_type: Optional[str] = Field(None, description="Specific resource type")
    resource_name: Optional[str] = Field(None, description="Specific resource name")
    time_range: str = Field("1h", description="Analysis time range")
    include_recommendations: bool = Field(True, description="Include optimization recommendations")
    detailed: bool = Field(False, description="Include detailed metrics")

class AnalysisResponse(BaseModel):
    analysis_id: str
    analysis_type: AnalysisType
    status: str
    summary: Dict[str, Any]
    metrics: Dict[str, Any]
    recommendations: List[Dict[str, Any]]
    resources_analyzed: int
    execution_time: float
    timestamp: datetime

@router.post("/analyze", response_model=AnalysisResponse)
async def run_cluster_analysis(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_user),
    master_agent = Depends(get_master_agent)
):
    """클러스터 분석 실행"""
    
    analysis_id = generate_analysis_id()
    start_time = time.time()
    
    try:
        # 권한 검증
        await verify_analysis_permissions(current_user, request.namespace)
        
        # 분석 쿼리 구성
        query = build_analysis_query(request)
        
        # 분석 실행
        response = await master_agent.process(query, {
            "user_id": current_user.id,
            "analysis_type": request.analysis_type,
            "detailed": request.detailed
        })
        
        # 결과 파싱
        analysis_results = parse_analysis_response(response, request.analysis_type)
        
        execution_time = time.time() - start_time
        
        # 백그라운드에서 분석 결과 저장
        background_tasks.add_task(
            save_analysis_results,
            analysis_id, request, analysis_results, current_user.id
        )
        
        return AnalysisResponse(
            analysis_id=analysis_id,
            analysis_type=request.analysis_type,
            status="completed",
            summary=analysis_results["summary"],
            metrics=analysis_results["metrics"],
            recommendations=analysis_results.get("recommendations", []),
            resources_analyzed=analysis_results.get("resource_count", 0),
            execution_time=execution_time,
            timestamp=datetime.now()
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {str(e)}"
        )

@router.get("/analyze/{analysis_id}")
async def get_analysis_result(
    analysis_id: str,
    current_user = Depends(get_current_user)
):
    """분석 결과 조회"""
    
    result = await get_analysis_from_db(analysis_id, current_user.id)
    
    if not result:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    return result

@router.get("/analyze")
async def list_analyses(
    analysis_type: Optional[AnalysisType] = None,
    namespace: Optional[str] = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user = Depends(get_current_user)
):
    """분석 목록 조회"""
    
    analyses = await get_user_analyses(
        user_id=current_user.id,
        analysis_type=analysis_type,
        namespace=namespace,
        limit=limit,
        offset=offset
    )
    
    return {
        "analyses": analyses,
        "total": len(analyses),
        "limit": limit,
        "offset": offset
    }

def build_analysis_query(request: AnalysisRequest) -> str:
    """분석 요청을 자연어 쿼리로 변환"""
    
    query_parts = []
    
    if request.analysis_type == AnalysisType.PERFORMANCE:
        query_parts.append("Analyze performance metrics and identify bottlenecks")
    elif request.analysis_type == AnalysisType.RESOURCES:
        query_parts.append("Analyze resource utilization and capacity")
    elif request.analysis_type == AnalysisType.HEALTH:
        query_parts.append("Check overall cluster health and identify issues")
    elif request.analysis_type == AnalysisType.COSTS:
        query_parts.append("Analyze costs and identify optimization opportunities")
    else:  # ALL
        query_parts.append("Perform comprehensive cluster analysis")
    
    if request.namespace:
        query_parts.append(f"in namespace {request.namespace}")
    
    if request.resource_type:
        query_parts.append(f"focusing on {request.resource_type}")
        if request.resource_name:
            query_parts.append(f"named {request.resource_name}")
    
    if request.time_range != "1h":
        query_parts.append(f"over the past {request.time_range}")
    
    if request.include_recommendations:
        query_parts.append("and provide optimization recommendations")
    
    if request.detailed:
        query_parts.append("with detailed metrics and explanations")
    
    return " ".join(query_parts)

def parse_analysis_response(response: str, analysis_type: AnalysisType) -> Dict[str, Any]:
    """분석 응답을 구조화된 데이터로 파싱"""
    
    # 실제 구현에서는 응답 파싱 로직 구현
    return {
        "summary": {
            "overall_status": "healthy",
            "issues_found": 3,
            "recommendations_count": 5
        },
        "metrics": {
            "cpu_utilization": 65.2,
            "memory_utilization": 78.1,
            "pod_count": 45,
            "node_count": 3
        },
        "recommendations": [
            {
                "type": "resource_optimization",
                "priority": "medium",
                "description": "Consider right-sizing over-provisioned pods",
                "estimated_savings": "$150/month"
            }
        ],
        "resource_count": 45
    }
```

### 2.3 최적화 API

```python
# interfaces/api/src/routers/optimization.py
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from enum import Enum

router = APIRouter()

class OptimizationType(str, Enum):
    COST = "cost"
    PERFORMANCE = "performance"
    SECURITY = "security"
    RESOURCES = "resources"

class OptimizationRequest(BaseModel):
    optimization_type: OptimizationType
    namespace: Optional[str] = None
    target_savings: Optional[float] = Field(None, description="Target cost savings percentage")
    risk_tolerance: str = Field("medium", description="Risk tolerance: low, medium, high")
    apply_automatically: bool = Field(False, description="Apply safe recommendations automatically")
    dry_run: bool = Field(True, description="Preview changes without applying")

class RecommendationAction(BaseModel):
    id: str
    type: str
    description: str
    impact: str
    risk_level: str
    estimated_savings: Optional[str]
    command: Optional[str]
    requires_approval: bool

class OptimizationResponse(BaseModel):
    optimization_id: str
    optimization_type: OptimizationType
    status: str
    current_state: Dict[str, Any]
    recommendations: List[RecommendationAction]
    potential_savings: Optional[Dict[str, Any]]
    execution_plan: Optional[List[str]]
    applied_actions: Optional[List[str]]
    timestamp: datetime

@router.post("/optimize", response_model=OptimizationResponse)
async def run_optimization_analysis(
    request: OptimizationRequest,
    background_tasks: BackgroundTasks,
    current_user = Depends(get_current_user),
    master_agent = Depends(get_master_agent)
):
    """최적화 분석 및 권장사항 생성"""
    
    optimization_id = generate_optimization_id()
    
    try:
        # 권한 검증
        await verify_optimization_permissions(current_user, request.optimization_type)
        
        # 최적화 쿼리 구성
        query = build_optimization_query(request)
        
        # 최적화 분석 실행
        response = await master_agent.process(query, {
            "user_id": current_user.id,
            "optimization_type": request.optimization_type,
            "risk_tolerance": request.risk_tolerance
        })
        
        # 권장사항 파싱
        recommendations = parse_optimization_recommendations(response)
        
        # 자동 적용 처리
        applied_actions = []
        if request.apply_automatically and not request.dry_run:
            applied_actions = await apply_safe_recommendations(
                recommendations, current_user, master_agent
            )
        
        # 백그라운드에서 최적화 결과 저장
        background_tasks.add_task(
            save_optimization_results,
            optimization_id, request, recommendations, applied_actions, current_user.id
        )
        
        return OptimizationResponse(
            optimization_id=optimization_id,
            optimization_type=request.optimization_type,
            status="completed",
            current_state=extract_current_state(response),
            recommendations=recommendations,
            potential_savings=calculate_potential_savings(recommendations),
            execution_plan=generate_execution_plan(recommendations) if not request.dry_run else None,
            applied_actions=applied_actions if applied_actions else None,
            timestamp=datetime.now()
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Optimization analysis failed: {str(e)}"
        )

@router.post("/optimize/{optimization_id}/apply")
async def apply_optimization_recommendations(
    optimization_id: str,
    recommendation_ids: List[str],
    current_user = Depends(get_current_user),
    master_agent = Depends(get_master_agent)
):
    """특정 최적화 권장사항 적용"""
    
    try:
        # 최적화 결과 조회
        optimization = await get_optimization_from_db(optimization_id, current_user.id)
        if not optimization:
            raise HTTPException(status_code=404, detail="Optimization not found")
        
        # 선택된 권장사항 필터링
        selected_recommendations = [
            rec for rec in optimization.recommendations 
            if rec.id in recommendation_ids
        ]
        
        if not selected_recommendations:
            raise HTTPException(status_code=400, detail="No valid recommendations selected")
        
        # 고위험 권장사항 확인
        high_risk_actions = [rec for rec in selected_recommendations if rec.risk_level == "high"]
        if high_risk_actions and not current_user.can_execute_high_risk_actions:
            raise HTTPException(
                status_code=403,
                detail="High risk actions require elevated permissions"
            )
        
        # 권장사항 적용
        application_results = []
        for recommendation in selected_recommendations:
            try:
                if recommendation.command:
                    apply_query = f"Execute this optimization: {recommendation.command}"
                else:
                    apply_query = f"Apply this {optimization.optimization_type} optimization: {recommendation.description}"
                
                result = await master_agent.process(apply_query, {
                    "user_id": current_user.id,
                    "recommendation_id": recommendation.id
                })
                
                application_results.append({
                    "recommendation_id": recommendation.id,
                    "status": "success",
                    "result": result
                })
                
            except Exception as e:
                application_results.append({
                    "recommendation_id": recommendation.id,
                    "status": "failed",
                    "error": str(e)
                })
        
        # 적용 결과 저장
        await save_application_results(optimization_id, application_results, current_user.id)
        
        return {
            "optimization_id": optimization_id,
            "applied_recommendations": len(application_results),
            "successful_applications": len([r for r in application_results if r["status"] == "success"]),
            "failed_applications": len([r for r in application_results if r["status"] == "failed"]),
            "results": application_results,
            "timestamp": datetime.now()
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to apply recommendations: {str(e)}"
        )

async def apply_safe_recommendations(
    recommendations: List[RecommendationAction],
    current_user,
    master_agent
) -> List[str]:
    """안전한 권장사항 자동 적용"""
    
    safe_recommendations = [
        rec for rec in recommendations 
        if rec.risk_level == "low" and not rec.requires_approval
    ]
    
    applied_actions = []
    
    for recommendation in safe_recommendations:
        try:
            apply_query = f"Apply this safe optimization: {recommendation.description}"
            await master_agent.process(apply_query, {
                "user_id": current_user.id,
                "auto_applied": True
            })
            applied_actions.append(recommendation.id)
        except Exception as e:
            # 안전한 권장사항 적용 실패는 로그만 남기고 계속 진행
            logger.warning(f"Failed to auto-apply recommendation {recommendation.id}: {e}")
    
    return applied_actions
```

## 3. 보안 및 인증

### 3.1 JWT 기반 인증 시스템

```python
# interfaces/api/src/auth.py
from fastapi import HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import os

# 보안 설정
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security = HTTPBearer()

class User(BaseModel):
    id: str
    username: str
    email: str
    permissions: List[str]
    namespaces: List[str]
    can_execute_high_risk_actions: bool
    created_at: datetime
    last_login: Optional[datetime]

class TokenData(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int

async def verify_jwt_token(token: str) -> Optional[User]:
    """JWT 토큰 검증"""
    
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        
        if user_id is None:
            return None
        
        # 데이터베이스에서 사용자 정보 조회
        user = await get_user_by_id(user_id)
        
        # 토큰 만료 확인
        exp = payload.get("exp")
        if exp and datetime.utcfromtimestamp(exp) < datetime.utcnow():
            return None
        
        return user
        
    except JWTError:
        return None

async def create_access_token(user: User) -> TokenData:
    """액세스 토큰 생성"""
    
    # 액세스 토큰 데이터
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token_data = {
        "sub": user.id,
        "username": user.username,
        "permissions": user.permissions,
        "exp": datetime.utcnow() + access_token_expires,
        "type": "access"
    }
    
    # 리프레시 토큰 데이터
    refresh_token_expires = timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    refresh_token_data = {
        "sub": user.id,
        "exp": datetime.utcnow() + refresh_token_expires,
        "type": "refresh"
    }
    
    access_token = jwt.encode(access_token_data, SECRET_KEY, algorithm=ALGORITHM)
    refresh_token = jwt.encode(refresh_token_data, SECRET_KEY, algorithm=ALGORITHM)
    
    return TokenData(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )

async def verify_query_permissions(user: User, query: str, namespace: Optional[str]):
    """쿼리 실행 권한 검증"""
    
    # 네임스페이스 접근 권한 확인
    if namespace and namespace not in user.namespaces and "admin" not in user.permissions:
        raise PermissionError(f"Access denied to namespace: {namespace}")
    
    # 위험한 작업 키워드 검사
    dangerous_keywords = ["delete", "remove", "destroy", "scale", "restart"]
    query_lower = query.lower()
    
    if any(keyword in query_lower for keyword in dangerous_keywords):
        if "execute_dangerous_operations" not in user.permissions:
            raise PermissionError("Insufficient permissions for potentially dangerous operations")
    
    # 관리자 전용 작업 확인
    admin_keywords = ["user", "permission", "role", "cluster"]
    if any(keyword in query_lower for keyword in admin_keywords):
        if "admin" not in user.permissions:
            raise PermissionError("Administrator permissions required")

# 권한 검증 데코레이터
def require_permissions(*required_permissions):
    """권한 검증 데코레이터"""
    def decorator(func):
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get("current_user")
            if not current_user:
                raise HTTPException(status_code=401, detail="Authentication required")
            
            user_permissions = set(current_user.permissions)
            required_perms = set(required_permissions)
            
            if not required_perms.issubset(user_permissions):
                missing_perms = required_perms - user_permissions
                raise HTTPException(
                    status_code=403,
                    detail=f"Missing required permissions: {', '.join(missing_perms)}"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator
```

### 3.2 API 키 관리

```python
# interfaces/api/src/api_keys.py
from fastapi import HTTPException, Depends, Header
from pydantic import BaseModel
from typing import Optional, List
import secrets
import hashlib
from datetime import datetime, timedelta

class APIKey(BaseModel):
    id: str
    name: str
    key_prefix: str  # 처음 8자리만
    permissions: List[str]
    namespaces: List[str]
    rate_limit: int  # requests per minute
    expires_at: Optional[datetime]
    created_at: datetime
    last_used: Optional[datetime]
    is_active: bool

async def verify_api_key(x_api_key: str = Header(None)) -> Optional[APIKey]:
    """API 키 검증"""
    
    if not x_api_key:
        return None
    
    # API 키 해시 생성
    key_hash = hashlib.sha256(x_api_key.encode()).hexdigest()
    
    # 데이터베이스에서 API 키 조회
    api_key = await get_api_key_by_hash(key_hash)
    
    if not api_key:
        return None
    
    # 활성 상태 확인
    if not api_key.is_active:
        return None
    
    # 만료 확인
    if api_key.expires_at and api_key.expires_at < datetime.utcnow():
        return None
    
    # 사용 시간 업데이트
    await update_api_key_last_used(api_key.id)
    
    return api_key

async def create_api_key(
    name: str,
    permissions: List[str],
    namespaces: List[str],
    rate_limit: int = 1000,
    expires_days: Optional[int] = None
) -> Dict[str, str]:
    """새 API 키 생성"""
    
    # 32바이트 랜덤 키 생성
    api_key = secrets.token_urlsafe(32)
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    
    # 만료 시간 계산
    expires_at = None
    if expires_days:
        expires_at = datetime.utcnow() + timedelta(days=expires_days)
    
    # 데이터베이스에 저장
    api_key_record = APIKey(
        id=generate_uuid(),
        name=name,
        key_prefix=api_key[:8],
        permissions=permissions,
        namespaces=namespaces,
        rate_limit=rate_limit,
        expires_at=expires_at,
        created_at=datetime.utcnow(),
        last_used=None,
        is_active=True
    )
    
    await save_api_key(key_hash, api_key_record)
    
    return {
        "api_key": api_key,
        "key_id": api_key_record.id,
        "message": "API key created successfully. Store it securely - it won't be shown again."
    }

# API 키 기반 인증 의존성
async def get_api_key_user(api_key: APIKey = Depends(verify_api_key)) -> User:
    """API 키를 User 객체로 변환"""
    
    if not api_key:
        raise HTTPException(status_code=401, detail="Valid API key required")
    
    # API 키 정보를 User 객체로 변환
    return User(
        id=f"api_key:{api_key.id}",
        username=f"api_key_{api_key.name}",
        email="",
        permissions=api_key.permissions,
        namespaces=api_key.namespaces,
        can_execute_high_risk_actions="admin" in api_key.permissions,
        created_at=api_key.created_at,
        last_login=api_key.last_used
    )
```

## 4. 오류 처리 및 응답 표준화

### 4.1 표준 오류 응답

```python
# interfaces/api/src/exceptions.py
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from typing import Dict, Any, Optional
import traceback
import logging

logger = logging.getLogger(__name__)

class APIError(BaseModel):
    """표준 API 오류 응답 모델"""
    error: str
    message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime
    request_id: Optional[str] = None
    support_id: Optional[str] = None

class K8sOpsAPIException(HTTPException):
    """K8s Ops API 전용 예외"""
    
    def __init__(
        self,
        status_code: int,
        error_code: str,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        support_id: Optional[str] = None
    ):
        self.error_code = error_code
        self.details = details
        self.support_id = support_id
        super().__init__(status_code=status_code, detail=message)

@app.exception_handler(K8sOpsAPIException)
async def k8s_ops_exception_handler(request: Request, exc: K8sOpsAPIException):
    """K8s Ops API 예외 처리"""
    
    return JSONResponse(
        status_code=exc.status_code,
        content=APIError(
            error=exc.error_code,
            message=exc.detail,
            details=exc.details,
            timestamp=datetime.now(),
            request_id=getattr(request.state, "request_id", None),
            support_id=exc.support_id
        ).dict()
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """요청 검증 오류 처리"""
    
    return JSONResponse(
        status_code=422,
        content=APIError(
            error="VALIDATION_ERROR",
            message="Request validation failed",
            details={
                "validation_errors": exc.errors(),
                "invalid_fields": [error["loc"][-1] for error in exc.errors()]
            },
            timestamp=datetime.now(),
            request_id=getattr(request.state, "request_id", None)
        ).dict()
    )

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """일반 HTTP 예외 처리"""
    
    error_messages = {
        401: "Authentication required",
        403: "Access forbidden",
        404: "Resource not found",
        429: "Rate limit exceeded",
        500: "Internal server error"
    }
    
    return JSONResponse(
        status_code=exc.status_code,
        content=APIError(
            error=f"HTTP_{exc.status_code}",
            message=error_messages.get(exc.status_code, str(exc.detail)),
            timestamp=datetime.now(),
            request_id=getattr(request.state, "request_id", None)
        ).dict()
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """일반 예외 처리"""
    
    # 예외 로깅
    request_id = getattr(request.state, "request_id", "unknown")
    logger.error(
        f"Unhandled exception in request {request_id}",
        exc_info=True,
        extra={
            "request_id": request_id,
            "url": str(request.url),
            "method": request.method
        }
    )
    
    # 지원 ID 생성
    support_id = generate_support_id()
    
    return JSONResponse(
        status_code=500,
        content=APIError(
            error="INTERNAL_ERROR",
            message="An unexpected error occurred",
            details={
                "error_type": type(exc).__name__,
                "help": "Contact support with the support ID for assistance"
            },
            timestamp=datetime.now(),
            request_id=request_id,
            support_id=support_id
        ).dict()
    )
```

### 4.2 요청/응답 미들웨어

```python
# interfaces/api/src/middleware.py
from fastapi import Request, Response
import time
import uuid
import logging
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)

class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """요청 로깅 미들웨어"""
    
    async def dispatch(self, request: Request, call_next):
        # 요청 ID 생성
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # 요청 시작 시간
        start_time = time.time()
        
        # 요청 정보 로깅
        logger.info(
            f"Request started: {request.method} {request.url}",
            extra={
                "request_id": request_id,
                "method": request.method,
                "url": str(request.url),
                "client_ip": request.client.host,
                "user_agent": request.headers.get("user-agent", "")
            }
        )
        
        # 요청 처리
        response = await call_next(request)
        
        # 처리 시간 계산
        process_time = time.time() - start_time
        
        # 응답 정보 로깅
        logger.info(
            f"Request completed: {response.status_code} in {process_time:.3f}s",
            extra={
                "request_id": request_id,
                "status_code": response.status_code,
                "process_time": process_time
            }
        )
        
        # 응답 헤더에 요청 ID 추가
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = str(process_time)
        
        return response

class RateLimitMiddleware(BaseHTTPMiddleware):
    """API 요청 제한 미들웨어"""
    
    def __init__(self, app, calls: int = 100, period: int = 60):
        super().__init__(app)
        self.calls = calls
        self.period = period
        self.requests = {}
    
    async def dispatch(self, request: Request, call_next):
        # 클라이언트 식별 (IP 또는 API 키)
        client_id = self._get_client_id(request)
        
        # 현재 시간
        now = time.time()
        
        # 클라이언트 요청 기록 정리
        if client_id in self.requests:
            self.requests[client_id] = [
                req_time for req_time in self.requests[client_id]
                if now - req_time < self.period
            ]
        else:
            self.requests[client_id] = []
        
        # 요청 제한 확인
        if len(self.requests[client_id]) >= self.calls:
            return JSONResponse(
                status_code=429,
                content={
                    "error": "RATE_LIMIT_EXCEEDED",
                    "message": f"Rate limit exceeded: {self.calls} requests per {self.period} seconds",
                    "retry_after": self.period
                },
                headers={"Retry-After": str(self.period)}
            )
        
        # 요청 기록 추가
        self.requests[client_id].append(now)
        
        # 요청 처리
        response = await call_next(request)
        
        # 응답 헤더에 요청 제한 정보 추가
        response.headers["X-Rate-Limit-Limit"] = str(self.calls)
        response.headers["X-Rate-Limit-Remaining"] = str(self.calls - len(self.requests[client_id]))
        response.headers["X-Rate-Limit-Reset"] = str(int(now + self.period))
        
        return response
    
    def _get_client_id(self, request: Request) -> str:
        """클라이언트 ID 추출"""
        # API 키가 있으면 API 키 사용
        api_key = request.headers.get("X-API-Key")
        if api_key:
            return f"api_key:{api_key[:8]}"
        
        # JWT 토큰에서 사용자 ID 추출
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header[7:]
            try:
                payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
                return f"user:{payload.get('sub', 'unknown')}"
            except:
                pass
        
        # IP 주소 사용
        return f"ip:{request.client.host}"
```

## 5. OpenAPI 문서화

### 5.1 API 문서 설정

```python
# interfaces/api/src/docs.py
from fastapi.openapi.utils import get_openapi
from typing import Dict, Any

def custom_openapi() -> Dict[str, Any]:
    """커스텀 OpenAPI 스키마 생성"""
    
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="K8s Intelligent Operations API",
        version="1.0.0",
        description="""
# K8s Intelligent Operations API

AI-powered Kubernetes operations and management API that provides natural language interface for complex K8s operations.

## Features

- **Natural Language Processing**: Ask questions in Korean or English
- **Intelligent Analysis**: Automated cluster analysis and optimization
- **Security Scanning**: Comprehensive security vulnerability assessment
- **Cost Optimization**: Automated cost analysis and optimization recommendations
- **Troubleshooting**: AI-powered issue diagnosis and resolution

## Authentication

This API supports two authentication methods:

1. **JWT Bearer Token**: For user-based authentication
2. **API Key**: For service-to-service communication

## Rate Limiting

API requests are limited to 100 requests per minute per client by default.

## Error Handling

All errors follow a consistent format with detailed error messages and support IDs.
        """,
        routes=app.routes,
        servers=[
            {"url": "https://api.k8s-ops.example.com", "description": "Production server"},
            {"url": "https://staging-api.k8s-ops.example.com", "description": "Staging server"},
            {"url": "http://localhost:8000", "description": "Development server"},
        ]
    )
    
    # 보안 스키마 추가
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT token obtained from /auth/login"
        },
        "ApiKeyAuth": {
            "type": "apiKey",
            "in": "header",
            "name": "X-API-Key",
            "description": "API key for service authentication"
        }
    }
    
    # 전역 보안 설정
    openapi_schema["security"] = [
        {"BearerAuth": []},
        {"ApiKeyAuth": []}
    ]
    
    # 태그 설명 추가
    openapi_schema["tags"] = [
        {
            "name": "queries",
            "description": "Natural language query processing",
            "externalDocs": {
                "description": "Query Documentation",
                "url": "https://docs.k8s-ops.example.com/queries"
            }
        },
        {
            "name": "analysis", 
            "description": "Cluster analysis and monitoring"
        },
        {
            "name": "optimization",
            "description": "Cost and performance optimization"
        },
        {
            "name": "security",
            "description": "Security scanning and compliance"
        },
        {
            "name": "troubleshooting",
            "description": "Issue diagnosis and resolution"
        },
        {
            "name": "admin",
            "description": "Administrative operations"
        }
    ]
    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.openapi = custom_openapi
```

---

## 다음 단계

API 설계를 완료했다면, 다음으로 사용자 경험 설계를 살펴보세요.

**[사용자 경험 →](03-user-experience.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: API 개발자, 백엔드 엔지니어, 시스템 아키텍트
- **필수 배경 지식**: FastAPI, RESTful API 설계, JWT 인증, OpenAPI
- **예상 읽기 시간**: 18분