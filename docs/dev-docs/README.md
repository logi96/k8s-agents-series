# JSON 기반 동적 프로세스 강제화 시스템 개발 가이드

## 🎯 프로젝트 개요

**JSON-Process-Automation-System**은 Strands Agents SDK를 활용하여 JSON 파일 기반으로 프로세스를 동적으로 생성하고 실행하는 시스템입니다. 이 **Strands-Agents-Development-Guide**는 시스템을 효율적으로 개발하기 위한 핵심 가이드를 제공합니다.

### 핵심 특징
- **JSON 기반 프로세스 정의**: 코드 변경 없이 프로세스 수정 가능
- **Strands Agents SDK 활용**: 강력한 AI 에이전트 오케스트레이션
- **FastAPI 기반 REST API**: 확장 가능한 웹 서비스 아키텍처
- **실시간 상태 관리**: 프로세스 실행 추적 및 모니터링

## 🏗️ 시스템 아키텍처

```
┌─────────────────────────────────────────────────────┐
│                   API Layer (FastAPI)                │
├─────────────────────────────────────────────────────┤
│              Process Manager (핵심 컴포넌트)           │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────┐ │
│  │   Process   │  │    Graph     │  │   State    │ │
│  │  Registry   │  │   Builder    │  │  Manager   │ │
│  └─────────────┘  └──────────────┘  └────────────┘ │
├─────────────────────────────────────────────────────┤
│               Strands Agents SDK                     │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────┐ │
│  │    Agent    │  │ GraphBuilder │  │   Tools    │ │
│  └─────────────┘  └──────────────┘  └────────────┘ │
└─────────────────────────────────────────────────────┘
```

## 📋 개발 환경 설정

### 1. 기본 환경 준비

```bash
# Python 3.10+ 가상환경 생성
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate.bat  # Windows

# 필수 패키지 설치
pip install strands-agents strands-agents-tools
pip install fastapi uvicorn
pip install watchdog pydantic
```

### 2. AWS 자격 증명 설정

```bash
# 환경 변수 설정
export AWS_ACCESS_KEY_ID=your-access-key
export AWS_SECRET_ACCESS_KEY=your-secret-key
export AWS_DEFAULT_REGION=us-west-2

# 또는 AWS CLI 사용
aws configure
```

### 3. 프로젝트 구조

```
project/
├── app/
│   ├── api/endpoints.py          # FastAPI 엔드포인트
│   ├── core/
│   │   ├── process_manager.py    # 프로세스 관리 핵심
│   │   ├── graph_converter.py    # JSON → Graph 변환
│   │   └── state_handler.py      # 상태 관리
│   └── utils/file_watcher.py     # 파일 변경 감지
├── processes/                    # JSON 프로세스 정의
├── schemas/                      # JSON 스키마 검증
└── main.py                       # 애플리케이션 진입점
```

## 📚 문서 가이드

이 개발 문서는 다음과 같이 구성되어 있습니다:

### 🏗️ [Core Architecture](core-architecture.md)
**Keywords**: `process-manager-implementation`, `graph-converter-design-patterns`
- ProcessManager 핵심 설계 및 구현
- JSON → Graph 변환 로직 상세 설명
- 상태 관리 및 워크플로우 패턴

### 🤖 [Agent Integration](agent-integration.md)
**Keywords**: `strands-sdk-integration-patterns`, `multi-agent-orchestration-techniques`
- Strands Agent 초기화 및 구성 방법
- 도구 통합 및 멀티 에이전트 패턴
- 베스트 프랙티스 및 성능 최적화

### 🚀 [API Development](api-development.md)
**Keywords**: `fastapi-endpoint-development`, `process-execution-lifecycle-management`
- FastAPI 엔드포인트 구현 가이드
- 프로세스 실행 및 상태 추적 API
- 에러 핸들링 및 검증 로직

### 🔧 [Deployment & Production](deployment-production.md)
**Keywords**: `aws-bedrock-deployment-configuration`, `production-monitoring-observability`
- AWS Bedrock 설정 및 배포 가이드
- 프로덕션 환경 모니터링
- 성능 최적화 및 스케일링

## 🚀 Quick Start

### 1. 기본 프로세스 정의

`processes/001_hello_world.json` 파일 생성:

```json
{
  "id": "001",
  "name": "hello_world",
  "description": "간단한 인사 프로세스",
  "version": "1.0",
  "steps": [
    {
      "id": "greeting",
      "name": "인사하기",
      "prompt": "사용자에게 친근하게 인사하세요.",
      "tools": []
    }
  ],
  "flow": [
    {"from": "start", "to": "greeting"},
    {"from": "greeting", "to": "end"}
  ]
}
```

### 2. 애플리케이션 실행

```bash
# 개발 서버 시작
python main.py

# API 테스트
curl -X POST "http://localhost:8000/api/v1/process/001/execute" \
  -H "Content-Type: application/json" \
  -d '{"input_data": {"message": "안녕하세요!"}}'
```

## 🔍 주요 개념

### JSON 프로세스 정의
- **Steps**: 개별 작업 단위, 각각이 하나의 Agent로 변환
- **Flow**: 단계 간 실행 순서 정의
- **Tools**: 각 단계에서 사용할 도구 목록
- **Dependencies**: 단계 간 의존성 관리

### Strands Agent 통합
- **Agent**: 특정 작업을 수행하는 AI 에이전트
- **Tools**: 에이전트가 사용할 수 있는 기능들
- **GraphBuilder**: 멀티 에이전트 워크플로우 구성
- **StateManager**: 실행 상태 추적 및 관리

## 📖 다음 단계

1. **[Core Architecture](core-architecture.md)**에서 시스템 핵심 구조 이해
2. **[Agent Integration](agent-integration.md)**에서 Strands SDK 활용법 학습
3. **[API Development](api-development.md)**에서 REST API 구현
4. **[Deployment](deployment-production.md)**에서 프로덕션 배포

## 🤝 기여하기

이 프로젝트는 지속적으로 발전하고 있습니다. 개발 과정에서:
- 새로운 프로세스 패턴 발견 시 JSON 예제 추가
- 성능 최적화 방안 발견 시 문서 업데이트
- 버그 발견 시 이슈 리포트 및 수정 방안 제시

---

**개발 시작을 위한 체크리스트**:
- [ ] 개발 환경 설정 완료
- [ ] AWS 자격 증명 구성
- [ ] 첫 번째 JSON 프로세스 정의
- [ ] 로컬 서버 실행 테스트
- [ ] Core Architecture 문서 읽기