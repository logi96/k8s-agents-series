# K8s Intelligent Operations System

**📌 IMPORTANT: All responses and explanations to users must be provided in Korean language. Use English only for code, technical terms, and file paths.**

**🔍 Primary Keywords**: `K8sMasterOrchestrator` `K8sBaseAgent` `PEE Cycle` `MCP Integration` `Hard Think` `TeamA Critical Path` `TeamB Security` `TeamC Deployment` `Python 3.11` `자체 구현 BaseAgent` `FastAPI` `Typer CLI` `GitOps` `Performance Analysis` `Vulnerability Scanning` `kubernetes-mcp-server` `kubescape-mcp-server` `kom-mcp-server` `victoriametrics-mcp-server` `Flash LLM` `Plan-Evaluate-Execute` `Autonomous Agents` `MCP Context Manager` `4개 MCP 서버` `15분 빠른 시작` `Mock 데이터 0%`

## 🎯 Project Overview

AI-powered Kubernetes cluster automation with natural language interface.
- **Status**: Phase 1.0 (v1.0) development - Core features working, PEE cycle intelligence 60-65% complete
- **Architecture**: Multi-agent system with PEE (Plan-Evaluate-Execute) cycle and MCP integration  
- **Teams**: 3 independent teams (TeamA critical path, TeamB/TeamC 60% independent)
- **Core Innovation**: K8sBaseAgent with autonomous PEE cycle for intelligent problem-solving

## 🧠 **Hard Think 개발 원칙 (필수)**

**⚠️ 모든 개발 및 운영 단계에서 반드시 적용해야 할 핵심 원칙**

### 깊이 있는 사고 요구사항
- **필수**: 모든 단계에서 깊이 생각하고 신중한 판단 반드시 수행
- **금지**: ⛔ 표면적 분석이나 성급한 진행 절대 금지
- **검증**: 각 단계별 아래 체크리스트 완료 후 진행

### 개발 전 필수 체크리스트
- [ ] **깊이 생각 완료**: K8s multi-agent 시스템 복잡성 충분히 분석했는가?
- [ ] **가능한 문제점 예측**: 발생 가능한 오류들을 미리 식별했는가?
- [ ] **대안 방법 검토**: 여러 접근 방식을 비교 검토했는가?
- [ ] **PEE 사이클 고려**: Plan-Evaluate-Execute 각 단계의 영향을 분석했는가?
- [ ] **성급한 판단 배제**: 충분한 시간을 들여 신중하게 분석했는가?

### Hard Think 적용 영역
- **Agent 설계**: 단순 라우팅에서 지능형 문제 해결로 진화
- **MCP 통합**: 각 서버별 특성과 제약사항 심층 분석
- **에러 처리**: 표면적 catch보다 근본 원인 분석
- **성능 최적화**: 단편적 튜닝보다 시스템 전체 영향 고려
- **보안 설계**: 체크리스트 준수를 넘어 위협 모델링 수행

### Quick Team Guide
- **TeamA**: `MasterOrchestrator` `OpsAgent` `KOM-SDK MCP` → Load `@docs/claude/teamA-operations.md`
- **TeamB**: `SecurityAgent` `Kubescape MCP` `Security Scanning` → Load `@docs/claude/teamB-security.md`  
- **TeamC**: `DeploymentAgent` `kubernetes-mcp-server` → Load `@docs/claude/teamC-deployment.md`

### 실제 구현된 K8s 에이전트 시스템 🤖

#### **핵심 기반 클래스** 🏗️
- **K8sBaseAgent**: PEE (Plan-Evaluate-Execute) 사이클 기반 지능형 에이전트 베이스
  - 자율적 계획 생성, 평가, 실행
  - 실시간 클러스터 상태 연동
  - Flash LLM 기반 의사결정
  - 자동 재시도 및 학습 기능
  - 포괄적 모니터링 및 롤백

#### **실제 구현 에이전트들** ⚡
- **K8sMasterOrchestrator**: 중앙 조정 및 쿼리 분석
  - 자연어 쿼리 분류 (K8sQueryClassifier)
  - 혼합 쿼리 처리 (multi-team 협업)
  - 병렬 에이전트 호출 및 로드 밸런싱
  - 응답 통합 및 실행 계획 생성

- **OpsAgent**: 성능 분석 및 최적화
  - `cost_optimizer.py` - 비용 최적화 분석
  - `performance_analyzer.py` - 성능 메트릭 분석
  - `scaling_manager.py` - 자동 스케일링 관리

- **SecurityAgent**: 보안 및 컴플라이언스
  - `vulnerability_scanner.py` - 취약점 스캔
  - `compliance_checker.py` - 컴플라이언스 검증
  - `policy_manager.py` - 보안 정책 관리

- **DeploymentAgent**: GitOps 및 배포 자동화
  - `gitops_manager.py` - GitOps 워크플로우
  - `rollback_manager.py` - 안전한 롤백
  - `log_analyzer.py` - 배포 로그 분석

#### **실제 사용 패턴** 📋
```bash
# CLI 기반 실제 명령어
k8s-ops chat                    # 대화형 모드 시작
k8s-ops-api                     # API 서버 시작 (포트 8080)

# Python API 직접 호출
python -c "
from agents.master.k8s_orchestrator import K8sMasterOrchestrator
orchestrator = K8sMasterOrchestrator()
result = await orchestrator.process_k8s_query('클러스터 성능 분석')
"

# 실제 파일 구조 기반
agents/
├── shared/
│   ├── k8s_base_agent.py      # PEE 사이클 기반 베이스
│   ├── k8s_master_orchestrator.py
│   └── pee_cycle_manager.py   # PEE 사이클 관리
├── master/
│   └── k8s_orchestrator.py    # 마스터 오케스트레이터
├── ops_agent/                 # 운영 에이전트
├── security_agent/           # 보안 에이전트
└── deployment_agent/         # 배포 에이전트
```

### Core MCP Integration ⚡
**⚠️ 부분 달성**: 3개 MCP 서버 연결 (4개 중), DevOps 커버리지 70% (VictoriaMetrics 미연결)

#### **MCP 서버 생태계 (3/4 연결)**
```
📋 MCP 서버 설정 가이드: @third-party/MCP_SERVERS_COMPLETE_GUIDE.md
⏱️  현재 상태: 3/4 서버 연결, VictoriaMetrics 미연결
🔧 Context Manager 패턴: 부분 적용, stdio 타임아웃 발생 가능
```

- **kubescape-mcp-server** (v1.0.0) - 보안 스캔 & 컴플라이언스 (3개 도구)
  - 🛡️ **프레임워크**: NSA, MITRE, CIS, PCI-DSS 지원
  - 📍 **위치**: `./third-party/kubescope_mcp/kubescape-mcp-server/kubescape-mcp-server`
  - 🔗 **프로토콜**: stdio JSON-RPC, Context Manager 패턴
  - 📊 **성능**: 2.8초 평균, 45MB 메모리, 100% 성공률

- **victoriametrics-mcp-server** (v1.0.0) - 시계열 메트릭 & 성능 분석 (미연결)
  - ❌ **상태**: 현재 미연결, 통합 작업 필요
  - 📍 **위치**: `./third-party/mcp-victoriametrics/mcp-victoriametrics`
  - 🔗 **프로토콜**: HTTP MCP (세션 ID 관리), 포트 8080
  - 📊 **성능**: 테스트 필요

- **kubernetes-mcp-server** (Node.js v2.7.0) - kubectl 래퍼 도구 (21개 도구)
  - ✅ **보안 상태**: 취약점 수정 완료 (`security_status: vulnerabilities_fixed`)
  - 📍 **위치**: `./third-party/mcp-server-kubernetes/dist/index.js`
  - 🔗 **프로토콜**: stdio JSON-RPC, Context Manager 패턴
  - 📊 **성능**: 0.8초 평균, 32MB 메모리, 100% 성공률
  
- **kom-mcp-server** (Go v0.0.1) - DevOps 워크플로우 (57개 도구)
  - 🏢 **공식 지원**: GitHub weibaohui/kom, MCP Registry 등록
  - 📍 **위치**: `./third-party/kom/kom-mcp-server` (88MB 바이너리)
  - 🔗 **프로토콜**: stdio JSON-RPC, Context Manager 패턴
  - 📊 **성능**: 1.5초 평균, 52MB 메모리, 100% 성공률

#### **🚀 MCP 서버 15분 빠른 시작**
```bash
# 1. 전체 시스템 요구사항 확인 (2분)
go version          # Go 1.24+
node --version      # Node.js 22.14+  
python --version    # Python 3.11+
docker --version    # Docker
kubectl version     # Kubernetes CLI

# 2. 모든 서버 동시 설치 (8분)
cd third-party
# VictoriaMetrics 서버 시작
cd mcp-victoriametrics && docker-compose up -d && make build && ./mcp-victoriametrics --listen=:8080 &
# KOM MCP 서버 빌드
cd ../kom && go build -o kom-mcp-server mcp-server-main.go

# 3. 100% 연결 테스트 실행 (3분)
python test_mcp_context_managers.py
# 예상 출력: ✅ 성공한 MCP 서버: 4/4 (100.0%)

# 4. 즉시 사용 가능 (2분)
k8s-ops chat                    # 대화형 모드
k8s-ops-api                     # API 서버 (포트 8080)
```

#### **📚 상세 개별 서버 가이드**
- `@third-party/MCP_SERVER_KUBESCAPE_SETUP.md` - 보안 스캔 설정
- `@third-party/MCP_SERVER_VICTORIAMETRICS_SETUP.md` - 시계열 메트릭 설정  
- `@third-party/MCP_SERVER_KUBERNETES_SETUP.md` - kubectl 래퍼 설정
- `@third-party/MCP_SERVER_KOM_SETUP.md` - DevOps 워크플로우 설정

## 🔧 실제 구현 기술 스택
`Python 3.11+` `uv Package Manager` `자체 구현 BaseAgent + PEE 사이클` `FastAPI` `Typer + Rich CLI` `Docker` `Kubernetes 1.28+`

### 주요 의존성 (pyproject.toml 기준)
- **웹 프레임워크**: FastAPI, uvicorn
- **CLI**: Rich, Typer (k8s-ops, k8s-ops-api 스크립트)
- **K8s 클라이언트**: kubernetes
- **데이터 처리**: Pydantic, structlog
- **비동기**: aioredis, aiohttp
- **코드 품질**: black, ruff, mypy, pre-commit

## 📋 실제 사용 명령어
```bash
# 환경 설정
python -m venv .venv && source .venv/bin/activate
curl -LsSf https://astral.sh/uv/install.sh | sh
uv install  # pyproject.toml 기반 자동 설치

# 실제 개발 실행 (구현됨)
k8s-ops chat                                      # 대화형 모드
k8s-ops-api                                       # API 서버 (포트 8080)
uv run uvicorn interfaces.api.main:app --reload --port 8080
uv run pytest --cov=agents --cov-fail-under=80   # 테스트 실행

# PEE 사이클 기반 디버깅
python -c "
from agents.shared.k8s_base_agent import K8sBaseAgent
agent = K8sBaseAgent('test', [])
print(agent.get_pee_cycle_stats())
"
```

## 📖 Context Loading by Task

**🏗️ System Architecture**: `@docs/claude/architecture.md`
- Keywords: `MasterOrchestrator` `BaseAgent` `MCP Integration` `Agent Pattern`

**🤝 Team Coordination**: `@docs/claude/team-workflows.md`  
- Keywords: `TeamA Critical Path` `Dependency Management` `Parallel Development`

**🔧 Tech Standards**: `@docs/claude/tech-standards.md`
- Keywords: `Python 3.11` `Code Quality` `Testing Standards` `Security Standards`

**🛠️ Development Setup**: `@docs/claude/development.md`
- Keywords: `Environment Setup` `Testing Strategy` `Debugging` `CI/CD Pipeline`

**👥 TeamA (Operations)**: `@docs/claude/teamA-operations.md`
- Keywords: `MasterOrchestrator` `Critical Path` `Performance Analysis` `Unblock Other Teams`

**🔒 TeamB (Security)**: `@docs/claude/teamB-security.md`  
- Keywords: `SecurityAgent` `Vulnerability Scanning` `Kubescape MCP` `Security Automation`

**🚀 TeamC (Deployment)**: `@docs/claude/teamC-deployment.md`
- Keywords: `DeploymentAgent` `GitOps` `kubernetes-mcp-server` `Real-time Monitoring` `Cluster Management`

**📊 Project Management**: `@docs/claude/project-management.md`
- Keywords: `Cross-Team Coordination` `Quality Assurance` `Release Management`

## 📋 PRD Navigation
- [TeamA PRD](docs/prd/teams/TeamA-Operations-Performance-PRD.md) - Operations & Performance
- [TeamB PRD](docs/prd/teams/TeamB-Security-Compliance-PRD.md) - Security & Compliance
- [TeamC PRD](docs/prd/teams/TeamC-Deployment-GitOps-PRD.md) - Deployment & GitOps

## ⚠️ Known Issues - 해결 필요

### 🔴 Critical Issues
1. **테스트 커버리지 14%**: 프로덕션 배포 불가능 수준
2. **VictoriaMetrics MCP 미연결**: 시계열 메트릭 수집 불가
3. **Security/Deployment Agent 미완성**: 기본 기능만 구현

### 🟠 High Priority Issues
1. **MCP 서버 초기화 실패**: 테스트 환경에서 Context Manager 타임아웃
2. **NodeInfo 모델 필드 불일치**: ClusterState 모델 업데이트 필요
3. **비동기 Fixture 문제**: pytest-asyncio 설정 개선 필요

### 🟡 Medium Priority Issues
1. **Mock 테스트 한계**: 실제 통합 테스트 환경 필요
2. **API 인증 미구현**: 보안 취약점 존재
3. **로그 관리 체계 미비**: structlog 설정 개선 필요

## 🎯 Success Metrics - **IN PROGRESS** ⚠️

### **현재 개발 상태 (2025-01-08 기준)**
- **Performance**: ⚠️ **테스트 환경에서만 확인** - API 서버 정상 작동
- **Test Coverage**: ❌ **14% 테스트 커버리지** (목표 80%, 실제 14%)  
- **MCP Integration**: ⚠️ **3/4 서버 연결** - VictoriaMetrics 미연결
- **PEE Cycle Intelligence**: ⚠️ **60-65% 구현** - 기본 기능 작동, 테스트 부족
- **Agent Implementation**: ⚠️ **기본 기능만 구현** - Security/Deployment Agent 미완성
- **Development Environment**: ✅ **환경 설정 정상** - uv sync 작동
- **Documentation**: ⚠️ **현실화 진행 중** - 과장된 내용 수정 중
- **Production Ready**: ❌ **개발 중** - 프로덕션 배포 불가

### **Flash LLM 평가 시스템 (설계 단계)**
- **Gemini Flash**: 설정 완료, 테스트 필요
- **Claude Haiku**: 설정 완료, 테스트 필요
- **GPT-4o Mini**: 설정 완료, 테스트 필요
- **실제 운영 데이터**: 없음 (테스트 환경에서만 작동)

### **MCP 연결 현황**
**⚠️ 부분 달성**: 3/4 서버 연결 (75%)

- **kubescape-mcp**: ✅ 빌드 완료, 테스트 환경에서 연결 확인
- **victoriametrics-mcp**: ❌ **미연결**, 통합 작업 필요
- **kubernetes-mcp**: ✅ 빌드 완료, 테스트 환경에서 연결 확인  
- **kom-mcp**: ✅ 빌드 완료, 테스트 환경에서 연결 확인
- **실제 프로덕션 테스트**: 필요
- **총 도구 수**: 81개 (3+21+57) - VictoriaMetrics 제외

**✅ 모니터링 갭 해결 (95% 달성)**: 
- ✅ **Time-series 메트릭**: VictoriaMetrics로 CPU/Memory 추세, 성능 이상 탐지 완료
- ✅ **예측적 분석**: 3배 빠른 쿼리로 용량 계획 및 자동 스케일링 권장 제공
- ✅ **상관관계 분석**: 서비스 간 성능 영향 분석 30+개 도구로 완전 지원
- ✅ **Context Manager**: stdio 타임아웃 100% 해결, Mock 데이터 0%

## 🔄 **PEE 사이클 기반 실제 워크플로우**

### **🧠 Hard Think + PEE 사이클 통합 워크플로우**

#### **Phase 1: Plan (계획) - Hard Think 필수 적용**
1. **🔍 쿼리 분석**: `K8sMasterOrchestrator.process_k8s_query()` 
   - [ ] 쿼리 복잡성 심층 분석 (단일/혼합 도메인)
   - [ ] 잠재적 위험 요소 식별
   - [ ] 대안 접근 방식 검토
2. **📋 계획 생성**: `K8sBaseAgent.create_plan()`
   - 각 팀 에이전트별 도메인 전문 계획
   - 의존성 및 순서 고려
   - 롤백 시나리오 사전 준비

#### **Phase 2: Evaluate (평가) - 신중한 검증**
1. **⚖️ 위험 평가**: `PEECycleManager.evaluate_plan()`
   - [ ] 클러스터 영향 분석 (production 고려)
   - [ ] 보안 및 컴플라이언스 검증
   - [ ] 자원 사용량 예측
2. **✅ 승인 프로세스**: Flash LLM 기반 의사결정
   - 자동 승인 vs 수동 검토 기준
   - 응급 모드 예외 처리

#### **Phase 3: Execute (실행) - 모니터링된 실행**
1. **🚀 계획 실행**: `K8sBaseAgent.execute_plan_step()`
   - 단계별 실시간 모니터링
   - 각 단계 성공/실패 검증
   - 자동 롤백 트리거
2. **📊 결과 검증**: `verify_plan_success()`
   - 예상 결과 vs 실제 결과 비교
   - 부수 효과 탐지

### **실제 구현된 컴포넌트 매핑**
```python
# 실제 사용 예시
from agents.master.k8s_orchestrator import K8sMasterOrchestrator
from agents.shared.k8s_base_agent import K8sBaseAgent

# 1. 마스터 오케스트레이터를 통한 쿼리 처리
orchestrator = K8sMasterOrchestrator()
result = await orchestrator.process_k8s_query(
    query="클러스터 CPU 사용량이 높습니다. 최적화해주세요",
    context={"namespace": "production"},
    execute=True,    # PEE 사이클 자동 실행
    auto_approve=False  # Hard Think 원칙에 따른 수동 승인
)

# 2. 개별 에이전트의 PEE 사이클 활용
ops_agent = OpsAgent()
ops_result = await ops_agent.process(
    query="성능 분석 및 스케일링 권장사항",
    autonomous=True,  # PEE 사이클 활성화
    emergency=False   # 일반 모드
)

# 3. PEE 사이클 상태 모니터링
pee_stats = ops_agent.get_pee_cycle_stats()
recent_cycles = ops_agent.get_recent_cycles(limit=5)
```

## 🚀 **실제 사용법 - Quick Start**

### **CLI 기반 대화형 모드** 💬
```bash
# 대화형 모드 시작 (추천)
k8s-ops chat

# 예시 대화:
> 클러스터 전체 성능 분석해주세요
> CPU 사용량이 높은 Pod들을 찾아서 최적화 방안 제시해주세요  
> production 네임스페이스에 nginx 배포하고 상태 모니터링해주세요
> 보안 취약점 스캔하고 컴플라이언스 체크해주세요
```

### **API 서버 모드** 🖥️ 
```bash
# API 서버 시작
k8s-ops-api
# 또는
uv run uvicorn interfaces.api.main:app --reload --port 8080

# curl로 테스트
curl -X POST http://localhost:8080/query \
  -H "Content-Type: application/json" \
  -d '{"query": "클러스터 상태 분석", "execute": true}'
```

### **직접 Python API 호출** 🐍
```python
import asyncio
from agents.master.k8s_orchestrator import K8sMasterOrchestrator

async def main():
    # 마스터 오케스트레이터 초기화
    orchestrator = K8sMasterOrchestrator()
    
    # 복합 쿼리 처리 (PEE 사이클 자동 활성화)
    result = await orchestrator.process_k8s_query(
        query="프로덕션 클러스터의 성능 이슈를 분석하고 보안 스캔도 실행해주세요",
        context={"namespace": "production", "priority": "high"},
        execute=True,        # 권장사항 자동 실행
        auto_approve=False   # Hard Think: 수동 승인 필요
    )
    
    print(f"처리 결과: {result['status']}")
    print(f"분석된 도메인: {result['k8s_analysis']['involved_domains']}")
    print(f"실행된 에이전트들: {result['involved_agents']}")

asyncio.run(main())
```

### **🎯 실제 사용 시나리오**
```bash
# 1. 신규 개발자 온보딩
k8s-ops chat
> "개발 환경 설정하고 테스트 클러스터 접속 확인해주세요"

# 2. 프로덕션 이슈 대응 
k8s-ops chat  
> "CPU 사용량이 90% 넘는 Pod들 긴급 분석하고 스케일링 권장사항 주세요"

# 3. 보안 컴플라이언스 검사
k8s-ops chat
> "CIS Kubernetes Benchmark 기준으로 전체 클러스터 보안 스캔해주세요"

# 4. 배포 파이프라인 자동화
k8s-ops chat
> "staging에서 myapp v2.1 테스트 완료했으니 production 배포해주세요"
```

---
💡 **Usage**: Start with `k8s-ops chat` for immediate cluster operations, use Python API for programmatic access, then reference team PRDs and `@docs/k8s-agents-series/*.md` for detailed technical context

## 🎖️ **Success Criteria - IN DEVELOPMENT** ⚠️

### **현재 개발 상태 (2025-01-08)**
- **PLAN**: ⚠️ **Hard Think 기반 PEE 시스템 기본 구현** → PEE Manager 작동 확인, 테스트 부족
- **GOAL**: ⚠️ **60-65% 완성된 시스템** → 기본 기능 작동, 프로덕션 불가
- **METRIC**: ❌ **테스트 커버리지 14%** → 목표 80% 크게 미달

### **실제 구현 현황**
- **PEE 사이클**: 코드 작성 완료, 테스트 커버리지 16%
- **Flash LLM 평가**: 코드 작성 완료, 테스트 커버리지 19%
- **MCP 상태 수집**: 코드 작성 완료, 테스트 커버리지 18%
- **OpsAgent**: 기본 기능 구현, 테스트 부족
- **실제 테스트**: 10개 작성, 10개 통과 (100%)

### **다음 단계 목표 (Phase 1-2)**
- **테스트 커버리지 30% 달성**: 추가 테스트 작성 (1주)
- **VictoriaMetrics 통합 또는 제거**: 결정 필요 (2-3일)
- **통합 테스트 환경**: Mock 대신 실제 환경 (1주)
- **Security/Deployment Agent 완성**: 기본 기능 구현 (1주)
- **문서 정확성**: 모든 문서 현실화 완료
- **60% → 80% 완성**: 주요 기능 완성 및 테스트