# FastAPI 기반 API 개발 가이드

## 🚀 FastAPI-Endpoint-Development 개요

JSON 기반 프로세스 시스템을 위한 RESTful API 엔드포인트 구현 방법과 **Process-Execution-Lifecycle-Management**를 통한 프로세스 실행 상태 관리 방법을 다룹니다.

## 📋 핵심 엔드포인트 구조

### 1. 기본 API 구조

```python
from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import Dict, Any, Optional
import uuid
from datetime import datetime

app = FastAPI(
    title="JSON Process Automation API",
    description="Strands Agents 기반 동적 프로세스 실행 시스템",
    version="1.0.0"
)

# 전역 매니저 인스턴스
process_manager = ProcessManager()
state_handler = StateHandler()

class ProcessExecuteRequest(BaseModel):
    input_data: Dict[str, Any]
    execution_mode: Optional[str] = "sequential"  # sequential, parallel, conditional
    priority: Optional[int] = 5
    callback_url: Optional[str] = None

class ProcessStatusResponse(BaseModel):
    session_id: str
    process_id: str
    status: str  # pending, running, completed, failed, paused
    progress: float  # 0.0 ~ 1.0
    current_step: Optional[str]
    started_at: datetime
    updated_at: datetime
    estimated_completion: Optional[datetime]
```

### 2. 프로세스 관리 엔드포인트

```python
@app.get("/api/v1/processes")
async def list_processes():
    """사용 가능한 프로세스 목록 조회"""
    processes = []
    
    for process_id, process in process_manager.processes.items():
        validation = process_manager.validate_process(process_id)
        
        processes.append({
            "id": process_id,
            "name": process.name,
            "description": process.description,
            "version": process.version,
            "steps_count": len(process.steps),
            "estimated_duration": process.get("estimated_duration", "unknown"),
            "is_valid": validation["valid"],
            "complexity": process.get("complexity", "medium")
        })
    
    return {
        "processes": processes,
        "total_count": len(processes),
        "valid_count": sum(1 for p in processes if p["is_valid"])
    }

@app.get("/api/v1/process/{process_id}")
async def get_process_details(process_id: str):
    """특정 프로세스 상세 정보"""
    if process_id not in process_manager.processes:
        raise HTTPException(status_code=404, detail="프로세스를 찾을 수 없습니다")
    
    process_info = process_manager.get_process_info(process_id)
    validation = process_manager.validate_process(process_id)
    
    return {
        **process_info,
        "validation": validation,
        "schema": process_manager.get_process_schema(process_id)
    }
```

### 3. 프로세스 실행 라이프사이클

```python
@app.post("/api/v1/process/{process_id}/execute")
async def execute_process(
    process_id: str, 
    request: ProcessExecuteRequest,
    background_tasks: BackgroundTasks
):
    """프로세스 실행 시작"""
    
    # 프로세스 존재 여부 확인
    if process_id not in process_manager.processes:
        raise HTTPException(status_code=404, detail="프로세스를 찾을 수 없습니다")
    
    # 프로세스 유효성 검증
    validation = process_manager.validate_process(process_id)
    if not validation["valid"]:
        raise HTTPException(
            status_code=400, 
            detail=f"프로세스 검증 실패: {validation['errors']}"
        )
    
    # 세션 생성 및 실행 시작
    session_id = str(uuid.uuid4())
    
    try:
        # 실행 상태 초기화
        execution_state = state_handler.start_execution(session_id, process_id)
        execution_state.execution_mode = request.execution_mode
        execution_state.priority = request.priority
        
        # 백그라운드에서 비동기 실행
        background_tasks.add_task(
            execute_process_background,
            session_id, process_id, request.input_data, request.execution_mode
        )
        
        return {
            "session_id": session_id,
            "process_id": process_id,
            "status": "started",
            "message": "프로세스 실행이 시작되었습니다",
            "estimated_duration": process_manager.get_estimated_duration(process_id)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"실행 시작 실패: {str(e)}")

async def execute_process_background(
    session_id: str, process_id: str, input_data: dict, execution_mode: str
):
    """백그라운드 프로세스 실행"""
    try:
        # 실행 모드에 따른 분기
        if execution_mode == "sequential":
            orchestrator = SequentialOrchestrator(
                process_manager.processes[process_id]
            )
            result = await orchestrator.execute(input_data.get("message", ""))
            
        elif execution_mode == "parallel":
            orchestrator = ParallelOrchestrator(
                process_manager.processes[process_id]
            )
            result = await orchestrator.execute_parallel(input_data.get("message", ""))
            
        else:
            raise ValueError(f"지원하지 않는 실행 모드: {execution_mode}")
        
        # 실행 완료 상태 업데이트
        state_handler.complete_execution(session_id, result)
        
    except Exception as e:
        # 실행 실패 상태 업데이트
        state_handler.fail_execution(session_id, str(e))
```

### 4. 실행 상태 모니터링

```python
@app.get("/api/v1/execution/{session_id}/status")
async def get_execution_status(session_id: str):
    """실행 상태 조회"""
    execution_state = state_handler.get_execution_state(session_id)
    
    if not execution_state:
        raise HTTPException(status_code=404, detail="세션을 찾을 수 없습니다")
    
    return ProcessStatusResponse(
        session_id=execution_state.session_id,
        process_id=execution_state.process_id,
        status=execution_state.status,
        progress=execution_state.calculate_progress(),
        current_step=execution_state.current_step,
        started_at=execution_state.started_at,
        updated_at=execution_state.updated_at,
        estimated_completion=execution_state.estimate_completion()
    )

@app.get("/api/v1/execution/{session_id}/logs")
async def get_execution_logs(session_id: str, limit: int = 100):
    """실행 로그 조회"""
    logs = state_handler.get_execution_logs(session_id, limit)
    
    if not logs:
        raise HTTPException(status_code=404, detail="로그를 찾을 수 없습니다")
    
    return {
        "session_id": session_id,
        "logs": logs,
        "total_count": len(logs)
    }

@app.post("/api/v1/execution/{session_id}/control")
async def control_execution(session_id: str, action: str):
    """실행 제어 (pause, resume, cancel)"""
    
    if action not in ["pause", "resume", "cancel"]:
        raise HTTPException(status_code=400, detail="지원하지 않는 액션입니다")
    
    try:
        if action == "pause":
            result = state_handler.pause_execution(session_id)
        elif action == "resume":
            result = state_handler.resume_execution(session_id)
        elif action == "cancel":
            result = state_handler.cancel_execution(session_id)
        
        return {
            "session_id": session_id,
            "action": action,
            "status": result["status"],
            "message": result["message"]
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

## 🔄 Process-Execution-Lifecycle-Management 구현

### 실행 상태 클래스

```python
from enum import Enum
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

class ExecutionStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class ExecutionState:
    def __init__(self, session_id: str, process_id: str):
        self.session_id = session_id
        self.process_id = process_id
        self.status = ExecutionStatus.PENDING
        self.started_at = datetime.now()
        self.updated_at = datetime.now()
        self.completed_at: Optional[datetime] = None
        
        # 진행 상태 추적
        self.total_steps = 0
        self.completed_steps = 0
        self.current_step: Optional[str] = None
        self.step_history: List[Dict] = []
        
        # 실행 메타데이터
        self.execution_mode = "sequential"
        self.priority = 5
        self.error_message: Optional[str] = None
        
    def calculate_progress(self) -> float:
        """진행률 계산 (0.0 ~ 1.0)"""
        if self.total_steps == 0:
            return 0.0
        return min(self.completed_steps / self.total_steps, 1.0)
    
    def estimate_completion(self) -> Optional[datetime]:
        """예상 완료 시간 계산"""
        if self.status in [ExecutionStatus.COMPLETED, ExecutionStatus.FAILED, ExecutionStatus.CANCELLED]:
            return self.completed_at
        
        if self.completed_steps == 0:
            return None
            
        # 현재까지의 평균 단계 실행 시간을 기반으로 예상
        elapsed = datetime.now() - self.started_at
        avg_step_time = elapsed / self.completed_steps
        remaining_steps = self.total_steps - self.completed_steps
        
        return datetime.now() + (avg_step_time * remaining_steps)
    
    def add_step_completion(self, step_id: str, result: Any, execution_time: float):
        """단계 완료 기록"""
        self.step_history.append({
            "step_id": step_id,
            "completed_at": datetime.now(),
            "execution_time": execution_time,
            "result_summary": str(result)[:200]  # 결과 요약
        })
        
        self.completed_steps += 1
        self.current_step = step_id
        self.updated_at = datetime.now()
```

### 고급 에러 핸들링

```python
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """HTTP 예외 처리"""
    return {
        "error": {
            "type": "http_error",
            "status_code": exc.status_code,
            "message": exc.detail,
            "timestamp": datetime.now().isoformat()
        }
    }

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """일반 예외 처리"""
    import traceback
    
    return {
        "error": {
            "type": "internal_error",
            "message": "내부 서버 오류입니다",
            "trace_id": str(uuid.uuid4()),
            "timestamp": datetime.now().isoformat()
        }
    }

# 헬스체크 엔드포인트
@app.get("/health")
async def health_check():
    """서비스 상태 확인"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "active_processes": len(state_handler.active_executions)
    }
```

이러한 API 구조를 통해 프로세스 실행의 전체 라이프사이클을 효과적으로 관리하고 모니터링할 수 있습니다.