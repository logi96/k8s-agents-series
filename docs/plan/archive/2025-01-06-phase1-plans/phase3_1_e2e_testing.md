# Phase 3.1: End-to-End 테스트 시나리오 실행

## 🎯 목표 및 우선순위

**목표**: 실제 사용자 시나리오 기반 종합적 시스템 테스트 및 자동화된 검증 구현  
**우선순위**: 높음 (사용자 전달 핵심)  
**예상 소요시간**: 4-5시간  
**전제조건**: Phase 1.3, Phase 2.1~2.3 완료 (통합 테스트 + 에러 처리 완성)

---

## 📋 현재 상황 분석

### ✅ 완료된 작업 (Phase 1-2)
- CLI ↔ Agent ↔ MCP 전체 플로우 동작
- ChatSession 통합 테스트 및 응답 시간 측정
- 체계적 에러 분류 및 사용자 친화적 메시지
- Graceful Degradation 및 오프라인 모드

### 🔄 현재 상황
1. **개별 구성요소 검증 완료**
   - 각 Phase별 단위 테스트 통과
   - 기본적인 기능 동작 확인

2. **통합 시스템 검증 필요**
   - 실제 사용자 여정 기반 테스트 부족
   - 다양한 에러 시나리오 종합 검증 필요
   - 동시 사용자 환경 테스트 미완료

3. **자동화된 품질 보증 시스템 부재**
   - 수동 테스트에 의존
   - 회귀 테스트 자동화 없음

---

## 🛠️ 구체적 작업 내용

### 작업 1: 통합 테스트 프레임워크 구축

#### 1.1 E2E 테스트 실행기 설계

> **참조**: `common_interfaces_and_patterns.md` > "테스트 구조 공통 패턴" 섹션

**테스트 실행기 핵심 구조**:
```python
class E2ETestRunner:
    """End-to-End 테스트 실행기"""
    
    def __init__(self):
        self.cli = K8sOpsCLI()
        self.session = ChatSession()
        
    async def run_all_scenarios(self) -> Dict[str, Any]:
        """6가지 핵심 시나리오 실행"""
        scenarios = [
            self.scenario_normal_user_journey,
            self.scenario_error_handling_comprehensive, 
            self.scenario_permission_edge_cases,
            self.scenario_performance_under_load,
            self.scenario_recovery_and_resilience,
            self.scenario_concurrent_multi_user
        ]
        
        # 시나리오 실행 및 결과 수집
        results = {"passed": 0, "failed": 0, "scenarios": []}
        for scenario in scenarios:
            result = await self._execute_scenario_with_timeout(scenario)
            results["scenarios"].append(result)
            results["passed" if result["status"] == "passed" else "failed"] += 1
            
        return results
```

#### 1.2 시나리오 기반 테스트 구조

> **참조**: `common_interfaces_and_patterns.md` > "테스트 구조 공통 패턴" 섹션

**시나리오 실행 로직**:
- 각 시나리오는 독립적으로 실행
- 5분 타임아웃 설정
- 성공/실패 상태 자동 판정
- 실행 시간 및 상세 결과 수집

### 작업 2: 6가지 핵심 시나리오 구현

#### 2.1 시나리오 1: 정상 사용자 여정

**사용자 여정 시나리오**:
```python
async def scenario_normal_user_journey(self) -> Dict[str, Any]:
    """시나리오 1: 정상 사용자 여정"""
    
    # 5단계 사용자 여정 테스트
    test_queries = [
        ("클러스터 상태가 어때?", ["노드", "상태"], 5.0),
        ("네임스페이스 목록을 보여주세요", ["default", "namespace"], 3.0),
        ("default Pod 상태는?", ["pod", "running"], 4.0),
        ("리소스 사용량은?", ["cpu", "memory"], 6.0),
        ("kube-system 서비스는?", ["service", "kube-system"], 4.0)
    ]
    
    # 각 쿼리 실행 및 검증
    results = []
    for query, expected_elements, max_time in test_queries:
        start_time = time.time()
        response = await self.cli.process_query(query)
        response_time = time.time() - start_time
        
        success = (response_time <= max_time and 
                  all(elem.lower() in response.lower() for elem in expected_elements) and
                  "❌" not in response)
        
        results.append({"query": query, "success": success, "time": response_time})
    
    success_rate = sum(1 for r in results if r["success"]) / len(results) * 100
    
    return {
        "name": "normal_user_journey",
        "status": "passed" if success_rate >= 80 else "failed",
        "success_rate": success_rate,
        "details": results
    }
```

#### 2.2 시나리오 2: 포괄적 에러 처리 검증

**에러 처리 테스트**:
```python
async def scenario_error_handling_comprehensive(self) -> Dict[str, Any]:
    """시나리오 2: 에러 처리 검증"""
    
    # 5가지 주요 에러 유형 테스트
    error_tests = [
        ("MCP 서버 중단", "노드 목록", ["연결", "🔌"], ["Docker", "재시작"]),
        ("타임아웃", "복잡한 리소스 분석", ["시간 초과", "⏱️"], ["간단한", "다시"]),
        ("권한 부족", "secrets 보기", ["권한", "🔒"], ["관리자", "요청"]),
        ("리소스 없음", "invalid-namespace Pod", ["찾을 수 없음", "🔍"], ["확인", "철자"]),
        ("잘못된 쿼리", "asdf1234!@#$", ["이해", "도움말"], ["help", "명령어"])
    ]
    
    results = []
    for test_name, query, error_indicators, recovery_guidance in error_tests:
        response = await self.cli.process_query(query)
        
        error_detected = any(indicator in response.lower() for indicator in error_indicators)
        guidance_provided = any(guide in response.lower() for guide in recovery_guidance)
        visual_formatting = any(icon in response for icon in ["🔌", "⏱️", "🔒", "🔍", "❌"])
        
        success = error_detected and guidance_provided and visual_formatting
        results.append({"test": test_name, "success": success})
    
    score = sum(1 for r in results if r["success"]) / len(results) * 100
    
    return {
        "name": "error_handling_comprehensive",
        "status": "passed" if score >= 80 else "failed",
        "error_handling_score": score,
        "details": results
    }
```

#### 2.3 시나리오 3: 권한 경계 케이스

**권한 처리 테스트**:
```python
async def scenario_permission_edge_cases(self) -> Dict[str, Any]:
    """시나리오 3: 권한 경계 케이스"""
    
    # 4개 주요 리소스 권한 테스트
    permission_tests = [
        ("노드", "노드 목록", "get nodes"),
        ("전체 Pod", "모든 Pod 보기", "get pods -A"),
        ("Secrets", "kube-system secrets", "get secrets -n kube-system"),
        ("클러스터 역할", "클러스터 역할 보기", "get clusterroles")
    ]
    
    results = []
    for resource_name, query, permission_check in permission_tests:
        # 권한 사전 확인
        has_permission = await self._check_user_permission(permission_check)
        
        # 쿼리 실행
        response = await self.cli.process_query(query)
        
        if has_permission:
            # 권한 있음: 성공 응답 기대
            success = "✅" in response and "❌" not in response
        else:
            # 권한 없음: 적절한 에러 처리 기대
            success = any(keyword in response.lower() for keyword in ["권한", "🔒", "permission"])
        
        results.append({
            "resource": resource_name,
            "has_permission": has_permission,
            "success": success
        })
    
    score = sum(1 for r in results if r["success"]) / len(results) * 100
    
    return {
        "name": "permission_edge_cases",
        "status": "passed" if score >= 75 else "failed",
        "permission_handling_score": score,
        "details": results
    }
```

### 작업 3: 테스트 자동화 및 보고서 생성

#### 3.1 자동화된 테스트 실행 스크립트

**실행 스크립트 구조**:
```python
class E2ETestAutomation:
    """자동화된 E2E 테스트 실행기"""
    
    def __init__(self):
        self.runner = E2ETestRunner()
        self.report_generator = E2EReportGenerator()
    
    async def run_automated_test_suite(self, scenario: str = "all") -> Dict[str, Any]:
        """전체 테스트 스위트 자동 실행"""
        # 환경 검증 → 테스트 실행 → 보고서 생성
        env_status = await self._verify_environment()
        if not env_status["ready"]:
            return {"error": "Environment not ready", "issues": env_status["issues"]}
        
        results = await self.runner.run_all_scenarios()
        report_path = await self.report_generator.generate_html_report(results)
        
        return {"results": results, "report": report_path}
```

#### 3.2 보고서 생성 시스템

**HTML 보고서 생성**:
```python
class E2EReportGenerator:
    """E2E 테스트 보고서 생성기"""
    
    def generate_html_report(self, results: Dict[str, Any]) -> str:
        """HTML 형식의 상세 보고서 생성"""
        
        # 템플릿 기반 보고서 생성
        template_data = {
            "execution_timestamp": results["execution_timestamp"],
            "passed": results["passed"],
            "failed": results["failed"],
            "success_rate": results["success_rate"],
            "scenarios": self._format_scenario_details(results["scenarios"]),
            "system_health": self._format_system_status(results["system_health"]),
            "environment_info": self._format_environment_info(results["environment"])
        }
        
        return self._render_html_template(template_data)
```

---

## 🧪 테스트 시나리오 실행 가이드

### 전체 E2E 테스트 실행

**기본 실행**:
```bash
# 전체 시나리오 실행
uv run python scripts/run_e2e_tests.py

# 특정 시나리오만 실행  
uv run python scripts/run_e2e_tests.py --scenario=normal

# HTML 보고서 생성
uv run python scripts/run_e2e_tests.py --report-format=html
```

**pytest 통합**:
```bash
# pytest로 E2E 테스트 실행
uv run pytest tests/integration/test_cli_e2e.py -v

# 커버리지 측정
uv run pytest tests/integration/ --cov=interfaces --cov=agents --cov-report=html
```

### CI/CD 파이프라인 통합

**GitHub Actions 워크플로우**:
- Python 3.11 환경 설정
- Kind 클러스터 생성 및 K8s 환경 준비  
- 의존성 설치 및 동기화
- E2E 테스트 실행 및 결과 수집
- 테스트 보고서 아티팩트 업로드

---

## ✅ 성공 기준

### 필수 성공 기준
- [ ] **6가지 시나리오 모두 통과**: 정상 사용자 여정, 에러 처리, 권한, 성능, 복구, 동시 사용
- [ ] **전체 성공률 ≥ 85%**: 모든 시나리오의 평균 성공률
- [ ] **자동화된 실행**: 스크립트 한 번 실행으로 전체 테스트 완료
- [ ] **상세 보고서 생성**: HTML/JSON 형식의 종합 보고서

### 추가 성공 기준
- [ ] **시스템 상태 검증**: 테스트 전후 시스템 상태 자동 확인
- [ ] **회귀 테스트 방지**: 이전 성공 결과와 비교하여 품질 저하 감지
- [ ] **CI/CD 통합**: GitHub Actions 등 자동 빌드 시스템과 연동
- [ ] **사용자 경험 점수**: 실제 사용 패턴 기반 UX 점수 측정

---

## 🔧 기술적 요구사항

### 테스트 환경 설정
- Docker 20.10+, kubectl 1.24+, Kind v0.20+
- 로컬 테스트 클러스터: `kind create cluster --name k8s-test`

### 의존성 및 패키지
- pytest-asyncio>=0.21.0 (비동기 테스트)
- pytest-timeout>=2.1.0 (타임아웃 관리)
- pytest-html>=3.1.0 (HTML 보고서)
- pytest-cov>=4.1.0 (커버리지 측정)

### 성능 및 안정성
- 테스트 격리: 각 테스트 전후 환경 정리
- 리소스 누수 방지: 임시 리소스 자동 삭제
- 병렬 실행: 시나리오별 독립 실행

---

## 🚨 위험 요소 및 대응

### 주요 위험 요소
1. **테스트 환경 불안정성**
   - 로컬 K8s 클러스터 상태 불일치
   - Docker Desktop 재시작으로 인한 클러스터 리셋

2. **네트워크 의존성**
   - 외부 서비스 호출로 인한 테스트 불안정
   - 인터넷 연결 문제로 인한 실패

3. **테스트 실행 시간 과다**
   - 6가지 시나리오 실행 시 과도한 시간 소요
   - CI/CD 파이프라인에서 타임아웃 발생

### 대응 방안
- 테스트 전 환경 상태 자동 검증 및 복구
- Mock 서비스 활용으로 외부 의존성 최소화
- 시나리오별 병렬 실행으로 전체 시간 단축
- 단계별 타임아웃 설정 및 조기 실패 감지

---

## 📊 완료 후 다음 단계

Phase 3.1 완료 후:
- **Phase 3.2**: 성능 검증에서 E2E 테스트 결과 활용
- **Phase 3.3**: 사용자 경험 검증에서 실제 사용 패턴 분석
- **지속적 개선**: 테스트 결과 기반 시스템 최적화

**기대 효과**:
- 시스템 안정성 95% → 99% 향상
- 배포 전 품질 보증 자동화
- 사용자 이슈 90% 사전 감지

---

## 📝 작업 완료 체크리스트

### E2E 테스트 프레임워크
- [ ] `tests/integration/test_cli_e2e.py` 구현 (E2ETestRunner)
- [ ] 6가지 핵심 시나리오 구현 (각 시나리오 50-100라인)
- [ ] 테스트 환경 검증 및 정리 시스템 구현
- [ ] 시나리오별 성공 기준 및 검증 로직 구현

### 자동화 및 보고서
- [ ] `scripts/run_e2e_tests.py` 실행 스크립트 구현
- [ ] HTML/JSON 보고서 생성 시스템 구현
- [ ] CI/CD 파이프라인 통합 설정
- [ ] pytest 통합 및 커버리지 측정

### 테스트 시나리오 검증
- [ ] 6가지 시나리오 모두 개별 실행 성공
- [ ] 전체 시나리오 통합 실행 성공 (20분 이내)
- [ ] 실패 시나리오에 대한 명확한 오류 보고
- [ ] 테스트 환경 자동 복구 및 정리 확인

### 품질 보증
- [ ] 코드 품질 검증 (ruff 0에러/mypy 0에러)
- [ ] 테스트 코드 자체의 안정성 검증
- [ ] 다양한 환경에서의 테스트 (로컬, CI/CD)
- [ ] 보고서 가독성 및 유용성 검증

**완료 예상일**: 이 계획 기준 4-5시간 내 완료 가능