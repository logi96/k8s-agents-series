# TeamB - Security & Compliance PRD

> **Team B 전용 개발 문서**  
> 버전: v1.0 | 작성일: 2025-08-03  
> 담당: SecurityAgent, 취약점 스캔, 정책 관리

---

## 🎯 **TeamB 역할 및 책임**

### 핵심 미션
**쿠버네티스 클러스터의 보안 취약점 스캔, 정책 관리, 컴플라이언스 검증을 담당하여 안전한 운영 환경을 보장합니다.**

### 주요 책임 영역
- **🔒 SecurityAgent**: 취약점 분석, 보안 정책 검증, 컴플라이언스 체크
- **🔍 취약점 스캔**: Kubescape 통합으로 포괄적 보안 스캔 및 다중 프레임워크 컴플라이언스
- **📋 정책 관리**: OPA/Kyverno 통합으로 보안 정책 자동화
- **📊 컴플라이언스**: CIS Benchmark, PCI DSS 등 표준 준수 검증

### TeamA 의존성 관리
⚠️ **TeamA MasterOrchestrator 의존성**
- MasterOrchestrator 완성 후 SecurityAgent 통합 가능
- 독립적 작업: Kubescape/OPA MCP 서버, 보안 분석 로직
- 병렬 가능: 단위 테스트, 보안 알고리즘 구현

---

## 1. 기능 요구사항 (TeamB 전용)

### 1.1 SecurityAgent 상세 명세

> **📖 세부 구현 가이드**: [SecurityAgent 구현 가이드](../../k8s-agents-series/agents/03-security-agent.md) - 취약점 스캔, 정책 검증, 컴플라이언스 상세 구현

#### **1.1.1 취약점 스캔 엔진**
```python
# agents/security_agent/vulnerability_scanner.py
from typing import Dict, List, Any
from enum import Enum

class SeverityLevel(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NEGLIGIBLE = "negligible"

class VulnerabilityScanner:
    """취약점 스캔 핵심 로직"""
    
    async def scan_image_vulnerabilities(
        self, 
        image: str,
        tag: str = "latest",
        severity_filter: SeverityLevel = SeverityLevel.MEDIUM
    ) -> Dict[str, Any]:
        """이미지 취약점 스캔
        
        Returns:
            {
                "image": "nginx:1.21",
                "scan_time": "2025-08-03T10:00:00Z",
                "total_vulnerabilities": 15,
                "by_severity": {
                    "critical": 2,
                    "high": 5,
                    "medium": 8
                },
                "vulnerabilities": [
                    {
                        "cve_id": "CVE-2023-1234",
                        "severity": "high",
                        "package": "openssl",
                        "fixed_version": "1.1.1w",
                        "description": "..."
                    }
                ],
                "recommendations": [...]
            }
        """
        pass
    
    async def scan_cluster_security(
        self,
        namespace: str = None
    ) -> Dict[str, Any]:
        """클러스터 보안 스캔"""
        pass
    
    async def scan_workload_security(
        self,
        workload_type: str,
        name: str,
        namespace: str
    ) -> Dict[str, Any]:
        """워크로드 보안 설정 스캔"""
        pass
```

**지원해야 하는 보안 쿼리 패턴:**
```yaml
# TeamB가 직접 처리하는 쿼리들
security_queries:
  취약점_스캔:
    - "nginx 이미지 취약점 스캔해줘"
    - "프로덕션 환경 고위험 취약점 찾아줘"
    - "CVE-2023-1234 영향받는 이미지 찾아줘"
    - "최근 7일간 발견된 새로운 취약점"
    
  정책_검증:
    - "RBAC 정책 검증해줘"
    - "NetworkPolicy 설정 확인해줘"
    - "Pod Security Standards 준수 여부"
    - "시크릿 관리 상태 점검해줘"
    
  컴플라이언스:
    - "CIS Kubernetes Benchmark 검사"
    - "PCI DSS 요구사항 준수 확인"
    - "SOC 2 컴플라이언스 체크"
    - "보안 감사 리포트 생성해줘"

# Mixed 쿼리 (TeamA와 협업)
mixed_security_queries:
  - "성능과 보안 모두 확인해줘" → TeamA + TeamB
  - "전체 시스템 헬스체크" → TeamA + TeamB + TeamC
  - "보안 문제가 성능에 미치는 영향" → TeamA + TeamB
```

#### **1.1.2 보안 정책 관리**
```python
# agents/security_agent/policy_manager.py
class SecurityPolicyManager:
    """보안 정책 관리 및 검증"""
    
    async def validate_pod_security_standards(
        self,
        namespace: str = None
    ) -> Dict[str, Any]:
        """Pod Security Standards 검증
        
        Returns:
            {
                "compliant_pods": [...],
                "non_compliant_pods": [
                    {
                        "pod": "unsafe-pod",
                        "namespace": "default",
                        "violations": [
                            {
                                "policy": "restricted",
                                "violation": "privileged container",
                                "severity": "high"
                            }
                        ]
                    }
                ],
                "policy_recommendations": [...]
            }
        """
        pass
    
    async def check_rbac_permissions(
        self,
        subject: str,
        resource: str,
        verb: str
    ) -> Dict[str, Any]:
        """RBAC 권한 검증"""
        pass
    
    async def analyze_network_policies(
        self,
        namespace: str = None
    ) -> Dict[str, Any]:
        """Network Policy 분석"""
        pass
    
    async def audit_secret_management(self) -> Dict[str, Any]:
        """시크릿 관리 감사"""
        pass
```

#### **1.1.3 컴플라이언스 검증**
```python
# agents/security_agent/compliance_checker.py
class ComplianceChecker:
    """컴플라이언스 표준 검증"""
    
    async def check_cis_kubernetes_benchmark(self) -> Dict[str, Any]:
        """CIS Kubernetes Benchmark 검사
        
        Returns:
            {
                "overall_score": 85.2,
                "total_checks": 124,
                "passed": 106,
                "failed": 18,
                "categories": {
                    "master_node_security": {"score": 90.5, "passed": 25, "failed": 3},
                    "worker_node_security": {"score": 88.1, "passed": 31, "failed": 4},
                    "rbac_and_service_accounts": {"score": 75.3, "passed": 18, "failed": 6}
                },
                "failed_checks": [
                    {
                        "check_id": "1.2.7",
                        "description": "Ensure that the --authorization-mode argument is not set to AlwaysAllow",
                        "severity": "high",
                        "remediation": "Set --authorization-mode=RBAC"
                    }
                ]
            }
        """
        pass
    
    async def check_pci_dss_compliance(self) -> Dict[str, Any]:
        """PCI DSS 컴플라이언스 검증"""
        pass
    
    async def generate_security_audit_report(
        self,
        compliance_standards: List[str] = None
    ) -> Dict[str, Any]:
        """보안 감사 리포트 생성"""
        pass
```

### 1.2 MCP 서버 구현 (TeamB 담당)

> **📖 세부 구현 가이드**: 
> - [Kubescape 통합 가이드](../../k8s-agents-series/mcp-integration/03-kubescape-integration.md) - 포괄적 보안 스캔 및 컴플라이언스 도구 통합
> - [MCP 패턴 가이드](../../k8s-agents-series/mcp-integration/06-mcp-patterns.md) - MCP 통합 베스트 프랙티스

#### **1.2.1 Kubescape MCP 서버**
```python
# mcp_wrappers/kubescape_mcp/server.py
class KubescapeMCPServer:
    """Kubescape MCP 서버 (TeamB 구현)"""
    
    async def scan_image(
        self,
        image: str,
        tag: str = "latest",
        format: str = "json"
    ) -> Dict[str, Any]:
        """이미지 취약점 스캔"""
        pass
    
    async def scan_filesystem(
        self,
        path: str,
        security_checks: List[str] = None
    ) -> Dict[str, Any]:
        """파일시스템 보안 스캔"""
        pass
    
    async def scan_config(
        self,
        config_type: str,  # kubernetes, docker, terraform
        config_path: str
    ) -> Dict[str, Any]:
        """설정 파일 보안 스캔"""
        pass
    
    async def get_vulnerability_db_info(self) -> Dict[str, Any]:
        """취약점 DB 정보 조회"""
        pass
    
    async def filter_vulnerabilities(
        self,
        scan_result: Dict,
        severity: str = None,
        cve_ids: List[str] = None
    ) -> Dict[str, Any]:
        """취약점 필터링"""
        pass
```

#### **1.2.2 OPA MCP 서버**
```python
# mcp_wrappers/opa_mcp/server.py
class OPAMCPServer:
    """OPA (Open Policy Agent) MCP 서버 (TeamB 구현)"""
    
    async def evaluate_policy(
        self,
        policy_name: str,
        input_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """정책 평가 실행"""
        pass
    
    async def validate_kubernetes_resource(
        self,
        resource_yaml: str,
        policies: List[str] = None
    ) -> Dict[str, Any]:
        """Kubernetes 리소스 정책 검증"""
        pass
    
    async def list_policies(
        self,
        namespace: str = None
    ) -> Dict[str, Any]:
        """정책 목록 조회"""
        pass
    
    async def create_policy(
        self,
        policy_name: str,
        policy_content: str,
        metadata: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """새 정책 생성"""
        pass
    
    async def test_policy(
        self,
        policy_content: str,
        test_cases: List[Dict]
    ) -> Dict[str, Any]:
        """정책 테스트 실행"""
        pass
```

#### **1.2.3 VictoriaMetrics 보안 모니터링 통합**
```python
# agents/security_agent/security_metrics_monitor.py
class SecurityMetricsMonitor:
    """보안 메트릭 모니터링 (VictoriaMetrics 연동)"""
    
    async def monitor_security_events(
        self,
        time_range: str = "1h",
        severity_threshold: str = "medium"
    ) -> Dict[str, Any]:
        """보안 이벤트 실시간 모니터링"""
        pass
    
    async def detect_security_anomalies(
        self,
        baseline_days: int = 7
    ) -> Dict[str, Any]:
        """보안 이상 패턴 탐지 (Z-score 기반)"""
        pass
    
    async def track_vulnerability_trends(
        self,
        cve_severity: str = "high"
    ) -> Dict[str, Any]:
        """취약점 발견 추세 분석"""
        pass
    
    async def monitor_policy_violations(
        self,
        policy_types: List[str] = None
    ) -> Dict[str, Any]:
        """정책 위반 패턴 모니터링"""
        pass
```

**보안 모니터링 통합 이점**:
- **실시간 보안 이벤트**: 취약점 발견/수정 추이를 시계열로 추적
- **이상 패턴 탐지**: 평소와 다른 보안 스캔 결과나 정책 위반 급증 감지
- **컴플라이언스 추적**: CIS/NSA 벤치마크 점수 변화 모니터링
- **자동 알림**: 심각한 취약점 발견 시 즉시 TeamA OpsAgent와 연동

### 1.3 보안 분석 알고리즘

#### **1.3.1 위험도 평가 시스템**
```python
# agents/security_agent/risk_assessor.py
class SecurityRiskAssessor:
    """보안 위험도 평가"""
    
    def calculate_risk_score(
        self,
        vulnerability_data: Dict,
        exposure_context: Dict
    ) -> Dict[str, Any]:
        """종합 위험도 점수 계산
        
        Args:
            vulnerability_data: 취약점 정보
            exposure_context: 노출 컨텍스트 (public/private, network policy 등)
            
        Returns:
            {
                "risk_score": 8.5,  # 0-10 scale
                "risk_level": "high",
                "factors": {
                    "cvss_score": 9.1,
                    "exploitability": 8.2,
                    "exposure_level": 7.8,
                    "asset_criticality": 9.0
                },
                "mitigation_priority": "immediate"
            }
        """
        # CVSS 점수 기반 계산
        cvss_weight = 0.4
        
        # 노출 수준 평가
        exposure_weight = 0.3
        
        # 자산 중요도
        criticality_weight = 0.3
        
        pass
    
    def prioritize_vulnerabilities(
        self,
        vulnerabilities: List[Dict]
    ) -> List[Dict]:
        """취약점 우선순위 정렬"""
        pass
```

**보안 분석 알고리즘 명세:**
```yaml
# 보안 분석 알고리즘 상세
vulnerability_scoring:
  cvss_v3_integration: CVSS 3.1 점수 자동 적용
  contextual_scoring: 환경별 위험도 가중치
  exploit_availability: 실제 익스플로잇 존재 여부
  patch_availability: 패치 가용성 및 적용 난이도
  
risk_factors:
  network_exposure:
    - public_internet: 가중치 x2.0
    - internal_network: 가중치 x1.5  
    - isolated_network: 가중치 x1.0
    
  asset_criticality:
    - payment_systems: 가중치 x3.0
    - user_data_processing: 가중치 x2.5
    - internal_tools: 가중치 x1.0
    
  compliance_impact:
    - pci_dss: 가중치 x2.0
    - gdpr: 가중치 x1.8
    - sox: 가중치 x1.5

policy_violations:
  severity_mapping:
    - privileged_containers: HIGH
    - host_network_access: HIGH  
    - root_filesystem_write: MEDIUM
    - missing_resource_limits: LOW
```

---

## 2. 기술 구현 사항

> **📖 세부 구현 가이드**: 
> - [SecurityAgent 구현](../../k8s-agents-series/agents/03-security-agent.md) - 보안 Agent 상세 구현
> - [Agent 통신](../../k8s-agents-series/agents/05-agent-communication.md) - 팀간 Agent 통신 프로토콜
> - [보안 스캔 시나리오](../../k8s-agents-series/scenarios/03-security-scanning.md) - 실제 보안 스캔 사례

### 2.1 SecurityAgent 아키텍처

#### **2.1.1 SecurityAgent 메인 클래스**
```python
# agents/security_agent/agent.py (TeamB 핵심 구현)
from shared.base_agent import BaseAgent
from shared.metrics import track_query
from typing import Dict, Any, Optional
import structlog

class SecurityAgent(BaseAgent):
    """보안 및 컴플라이언스 Agent (TeamB 구현)"""
    
    def __init__(self, mcp_clients: Dict[str, Any]):
        super().__init__(mcp_clients)
        self.vulnerability_scanner = VulnerabilityScanner(mcp_clients["kubescape"])
        self.policy_manager = SecurityPolicyManager(mcp_clients["opa"])
        self.compliance_checker = ComplianceChecker(mcp_clients)
        self.risk_assessor = SecurityRiskAssessor()
    
    @track_query(agent_name="security", task_type="vulnerability_scan")
    async def process(
        self, 
        query: str, 
        context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """보안 쿼리 처리 메인 로직"""
        request_id = uuid.uuid4().hex[:8]
        start_time = time.time()
        
        try:
            # 쿼리 분류
            query_type = await self._classify_security_query(query)
            
            # 쿼리 유형별 처리
            if query_type == "vulnerability_scan":
                result = await self._handle_vulnerability_scan(query, context)
            elif query_type == "policy_validation":
                result = await self._handle_policy_validation(query, context)
            elif query_type == "compliance_check":
                result = await self._handle_compliance_check(query, context)
            else:
                result = await self._handle_general_security_query(query, context)
            
            # 위험도 평가 추가
            if "vulnerabilities" in result:
                risk_assessment = self.risk_assessor.calculate_risk_score(
                    result, context or {}
                )
                result["risk_assessment"] = risk_assessment
            
            # 표준 응답 형식 준수
            return {
                "status": "success",
                "request_id": request_id,
                "agent_type": "security",
                "query": query[:100],
                "results": {
                    "summary": result.get("summary", "보안 분석 완료"),
                    "data": result,
                    "recommendations": result.get("recommendations", []),
                    "actions": result.get("suggested_actions", [])
                },
                "execution_time": time.time() - start_time,
                "timestamp": datetime.now().isoformat(),
                "metadata": {
                    "query_type": query_type,
                    "scanned_resources": result.get("scanned_count", 0),
                    "risk_level": result.get("risk_assessment", {}).get("risk_level")
                }
            }
            
        except Exception as e:
            self.logger.error("Security analysis failed", 
                            request_id=request_id, error=str(e))
            return {
                "status": "error",
                "request_id": request_id,
                "agent_type": "security",
                "error": {
                    "type": "security_analysis_error",
                    "message": f"보안 분석 중 오류가 발생했습니다: {str(e)}",
                    "details": str(e),
                    "retry_possible": True
                },
                "execution_time": time.time() - start_time,
                "timestamp": datetime.now().isoformat()
            }
```

### 2.2 보안 대시보드 통합

#### **2.2.1 보안 메트릭 수집**
```python
# agents/security_agent/metrics.py (TeamB 구현)
from prometheus_client import Counter, Histogram, Gauge

# 보안 관련 메트릭
vulnerability_counter = Counter(
    'k8s_ops_vulnerabilities_total',
    'Total vulnerabilities found',
    ['severity', 'image', 'namespace']
)

security_scan_duration = Histogram(
    'k8s_ops_security_scan_duration_seconds',
    'Security scan duration',
    ['scan_type', 'target']
)

policy_violations = Counter(
    'k8s_ops_policy_violations_total',
    'Policy violations detected',
    ['policy_type', 'severity', 'namespace']
)

compliance_score = Gauge(
    'k8s_ops_compliance_score',
    'Compliance score by standard',
    ['standard', 'category']
)

@track_security_scan
async def scan_with_metrics(scan_type: str, target: str):
    """메트릭이 포함된 보안 스캔"""
    pass
```

#### **2.2.2 보안 알림 규칙**
```yaml
# monitoring/security_alerts.yml (TeamB 정의)
groups:
  - name: security_alerts
    rules:
      - alert: CriticalVulnerabilityDetected
        expr: increase(k8s_ops_vulnerabilities_total{severity="critical"}[5m]) > 0
        for: 0m
        labels:
          severity: critical
        annotations:
          summary: "Critical vulnerability detected"
          description: "{{ $value }} critical vulnerabilities found in the last 5 minutes"
          
      - alert: PolicyViolationSpike
        expr: increase(k8s_ops_policy_violations_total[15m]) > 10
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "High number of policy violations"  
          description: "{{ $value }} policy violations in the last 15 minutes"
          
      - alert: ComplianceScoreDropped
        expr: k8s_ops_compliance_score < 80
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Compliance score below threshold"
          description: "Compliance score for {{ $labels.standard }} dropped to {{ $value }}%"
```

---

## 3. 개발 일정 및 마일스톤

> **📖 세부 구현 가이드**: 
> - [개발 환경 설정](../../k8s-agents-series/development/01-environment-setup.md) - 프로젝트 초기 설정 가이드
> - [테스트 전략](../../k8s-agents-series/development/02-testing-strategy.md) - 보안 테스트 특화 전략
> - [디버깅 가이드](../../k8s-agents-series/development/04-debugging-guide.md) - 보안 관련 문제 해결

### 3.1 Phase 1: 독립 개발 (병렬 진행, 1-2주)

#### **Week 1: MCP 서버 및 보안 로직**
```yaml
Day 1-3: Kubescape MCP 서버 구현
  - [ ] Kubescape MCP 서버 기본 구조
  - [ ] 포괄적 보안 스캔 기능 구현 (NSA, MITRE, CIS)
  - [ ] 취약점 및 컴플라이언스 데이터 파싱 로직
  - [ ] 단위 테스트 작성
  
Day 4-5: OPA MCP 서버 구현  
  - [ ] OPA MCP 서버 기본 구조
  - [ ] 정책 평가 기능 구현
  - [ ] Kubernetes 리소스 검증
  - [ ] 단위 테스트 작성
  
Day 6-7: 보안 분석 로직
  - [ ] VulnerabilityScanner 클래스 구현
  - [ ] 위험도 평가 알고리즘
  - [ ] 기본 보안 메트릭 수집
```

#### **Week 2: SecurityAgent 기본 구현**
```yaml
Day 8-10: SecurityAgent 구조  
  - [ ] SecurityAgent 클래스 구현 (BaseAgent 상속)
  - [ ] 쿼리 분류 로직
  - [ ] MCP 서버 연동 테스트
  
Day 11-12: 정책 관리 기능
  - [ ] SecurityPolicyManager 구현
  - [ ] RBAC 검증 로직
  - [ ] NetworkPolicy 분석
  
Day 13-14: 컴플라이언스 검증
  - [ ] ComplianceChecker 구현
  - [ ] CIS Benchmark 검증
  - [ ] 보안 리포트 생성
```

### 3.2 Phase 2: TeamA 통합 및 고도화 (3주)

#### **Week 3: MasterOrchestrator 통합 대기**
```yaml
# TeamA MasterOrchestrator 완성 대기
독립_작업_지속:
  - [ ] 보안 분석 알고리즘 고도화
  - [ ] 추가 컴플라이언스 표준 지원 (PCI DSS, SOC 2)
  - [ ] 보안 대시보드 구축
  - [ ] 성능 최적화

통합_준비:
  - [ ] MasterOrchestrator 인터페이스 확인
  - [ ] 통합 테스트 케이스 준비
  - [ ] SecurityAgent 등록 코드 준비
```

#### **Week 4: 시스템 통합**
```yaml
Day 22-24: MasterOrchestrator 통합
  - [ ] SecurityAgent를 MasterOrchestrator에 등록
  - [ ] 보안 쿼리 라우팅 테스트
  - [ ] TeamA와 협업 테스트
  
Day 25-28: 최종 통합 및 최적화
  - [ ] Mixed 쿼리 처리 테스트 (TeamA + TeamB)
  - [ ] 전체 시스템 E2E 테스트 참여
  - [ ] 성능 최적화 및 버그 수정
```

---

## 4. 품질 기준 및 테스트

### 4.1 TeamB 테스트 전략

#### **4.1.1 단위 테스트 (목표: 85% 커버리지)**
```python
# tests/unit/test_security_agent.py
import pytest
from unittest.mock import Mock, AsyncMock
from agents.security_agent.agent import SecurityAgent

class TestSecurityAgent:
    """SecurityAgent 단위 테스트"""
    
    @pytest.fixture
    def mock_mcp_clients(self):
        return {
            "kubescape": Mock(call_tool=AsyncMock()),
            "opa": Mock(call_tool=AsyncMock())
        }
    
    @pytest.fixture
    def security_agent(self, mock_mcp_clients):
        return SecurityAgent(mock_mcp_clients)
    
    @pytest.mark.asyncio
    async def test_vulnerability_scan_success(self, security_agent, mock_mcp_clients):
        """취약점 스캔 성공 케이스"""
        # Arrange
        query = "nginx 이미지 취약점 스캔해줘"
        mock_mcp_clients["kubescape"].call_tool.return_value = {
            "status": "success",
            "data": {
                "vulnerabilities": [
                    {"cve_id": "CVE-2023-1234", "severity": "high"}
                ]
            }
        }
        
        # Act
        result = await security_agent.process(query)
        
        # Assert
        assert result["status"] == "success"
        assert result["agent_type"] == "security"
        assert "vulnerabilities" in result["results"]["data"]
        mock_mcp_clients["kubescape"].call_tool.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_policy_validation(self, security_agent, mock_mcp_clients):
        """정책 검증 테스트"""
        query = "RBAC 정책 검증해줘"
        
        mock_mcp_clients["opa"].call_tool.return_value = {
            "status": "success",
            "data": {"policy_violations": []}
        }
        
        result = await security_agent.process(query)
        
        assert result["status"] == "success"
        assert "policy" in result["results"]["data"]
```

#### **4.1.2 보안 특화 테스트**
```python
# tests/unit/test_vulnerability_scanner.py
class TestVulnerabilityScanner:
    """취약점 스캐너 특화 테스트"""
    
    @pytest.mark.asyncio
    async def test_risk_score_calculation(self, vulnerability_scanner):
        """위험도 점수 계산 테스트"""
        vulnerability_data = {
            "cve_id": "CVE-2023-1234",
            "cvss_score": 9.1,
            "severity": "critical"
        }
        exposure_context = {
            "network_exposure": "public_internet",
            "asset_criticality": "payment_systems"
        }
        
        risk_score = vulnerability_scanner.risk_assessor.calculate_risk_score(
            vulnerability_data, exposure_context
        )
        
        assert risk_score["risk_score"] > 8.0
        assert risk_score["risk_level"] == "critical"
        assert risk_score["mitigation_priority"] == "immediate"
    
    @pytest.mark.asyncio
    async def test_false_positive_filtering(self, vulnerability_scanner):
        """False Positive 필터링 테스트"""
        scan_results = [
            {"cve_id": "CVE-2023-1234", "severity": "high", "exploitable": True},
            {"cve_id": "CVE-2020-5678", "severity": "medium", "exploitable": False}
        ]
        
        filtered = await vulnerability_scanner.filter_false_positives(scan_results)
        
        # 실제 위험이 있는 취약점만 남아야 함
        assert len(filtered) == 1
        assert filtered[0]["exploitable"] is True
```

#### **4.1.3 통합 테스트**
```python
# tests/integration/test_security_mcp_integration.py
@pytest.mark.integration
class TestSecurityMCPIntegration:
    """보안 MCP 서버 통합 테스트"""
    
    @pytest.mark.asyncio
    async def test_kubescape_security_scan(self):
        """Kubescape 포괄적 보안 스캔 통합 테스트"""
        client = MCPClient("localhost:50055", "kubescape")
        
        result = await client.call_tool("scan_security", {
            "image": "nginx",
            "tag": "1.21",
            "severity_filter": "high"
        })
        
        assert result["status"] == "success"
        assert "vulnerabilities" in result["data"]
        assert isinstance(result["data"]["vulnerabilities"], list)
    
    @pytest.mark.asyncio  
    async def test_opa_policy_evaluation(self):
        """OPA 정책 평가 통합 테스트"""
        client = MCPClient("localhost:50056", "opa")
        
        result = await client.call_tool("evaluate_policy", {
            "policy_name": "pod_security_standards",
            "input_data": {
                "pod": {
                    "metadata": {"name": "test-pod"},
                    "spec": {"securityContext": {"runAsRoot": True}}
                }
            }
        })
        
        assert result["status"] == "success"
        assert "violations" in result["data"]
```

### 4.2 보안 성능 기준

#### **4.2.1 스캔 성능 목표**
```yaml
# TeamB 성능 기준
vulnerability_scanning:
  이미지_스캔: 30초 이하 (일반적 크기)
  클러스터_스캔: 5분 이하 (100개 Pod 기준)
  정책_검증: 10초 이하
  
compliance_checking:
  CIS_benchmark: 3분 이하
  전체_컴플라이언스: 10분 이하
  
resource_usage:
  CPU_사용률: 평균 10%, 최대 50%
  메모리_사용량: 최대 600MB
  디스크_사용량: 취약점 DB 캐시 2GB 이하
```

---

## 5. TeamA 종속성 관리

### 5.1 독립 작업 vs 대기 작업

#### **5.1.1 즉시 시작 가능 (독립 작업)**
```yaml
parallel_development:
  MCP_서버_구현: 
    - Kubescape MCP 서버 완전 독립 개발
    - OPA MCP 서버 완전 독립 개발
    - MCP 통신 테스트
    
  보안_로직_구현:
    - 취약점 분석 알고리즘
    - 위험도 평가 시스템  
    - 컴플라이언스 체크 로직
    - 단위 테스트 작성
    
  인프라_구축:
    - 보안 메트릭 수집
    - 보안 대시보드
    - 알림 규칙 설정
```

#### **5.1.2 TeamA 완성 후 가능 (대기 작업)**
```yaml
blocked_until_teamA:
  MasterOrchestrator_통합:
    - SecurityAgent 등록
    - 보안 쿼리 라우팅 테스트
    - Mixed 쿼리 협업 테스트
    
  전체_시스템_통합:
    - E2E 테스트 참여
    - CLI/API 통합 테스트
    - 성능 통합 테스트
```

### 5.2 TeamA 상태 모니터링

#### **5.2.1 종속성 체크 스크립트**
```bash
# scripts/check_teamA_dependencies.sh (TeamB 실행)
#!/bin/bash

echo "🔍 TeamA 종속성 상태 체크 중..."

# TeamA PRD에서 상태 확인
TEAMA_STATUS=$(grep -A 1 "MasterOrchestrator 상태" ../docs/prd/teams/TeamA-Operations-Performance-PRD.md || echo "❌ 미완성")

if [[ "$TEAMA_STATUS" == *"✅ 완료"* ]]; then
    echo "🎉 TeamA MasterOrchestrator 완성! SecurityAgent 통합을 시작할 수 있습니다."
    echo "다음 작업을 진행하세요:"
    echo "  1. SecurityAgent를 MasterOrchestrator에 등록"
    echo "  2. 보안 쿼리 라우팅 테스트"
    echo "  3. 통합 테스트 실행"
else
    echo "⏳ TeamA MasterOrchestrator 대기 중..."
    echo "독립 작업을 계속 진행하세요:"
    echo "  - Kubescape/OPA MCP 서버 구현"
    echo "  - 보안 분석 로직 구현"
    echo "  - 단위 테스트 작성"
fi
```

### 5.3 통합 준비

#### **5.3.1 MasterOrchestrator 등록 준비**
```python
# agents/security_agent/integration.py (TeamB 준비)
async def register_with_master_orchestrator(master_orchestrator):
    """MasterOrchestrator에 SecurityAgent 등록"""
    
    # SecurityAgent 인스턴스 생성
    mcp_clients = {
        "kubescape": MCPClient("localhost:50055", "kubescape"),
        "opa": MCPClient("localhost:50056", "opa")
    }
    security_agent = SecurityAgent(mcp_clients)
    
    # MasterOrchestrator에 등록
    master_orchestrator.register_agent("security", security_agent)
    
    print("✅ SecurityAgent가 MasterOrchestrator에 등록되었습니다.")
    
    # 등록 테스트
    test_result = await master_orchestrator.process_query("nginx 이미지 취약점 스캔해줘")
    assert test_result["agent_type"] == "security"
    
    print("✅ 보안 쿼리 라우팅 테스트 통과")
```

---

## 📋 **TeamB 체크리스트**

### **Week 1 완료 기준 (독립 작업)**
- [ ] Kubescape MCP 서버 구현 및 테스트
- [ ] OPA MCP 서버 구현 및 테스트  
- [ ] 기본 취약점 스캔 로직 구현
- [ ] 위험도 평가 알고리즘 구현
- [ ] 단위 테스트 80% 이상 커버리지

### **Week 2 완료 기준 (독립 작업)**
- [ ] SecurityAgent 기본 구조 완성
- [ ] 정책 관리 및 컴플라이언스 검증 로직
- [ ] 보안 메트릭 수집 구현
- [ ] 독립적 기능 테스트 완료

### **Week 3-4 완료 기준 (통합 작업)**
- [ ] MasterOrchestrator와 통합 완료
- [ ] 보안 쿼리 라우팅 테스트 통과
- [ ] TeamA와 Mixed 쿼리 협업 테스트
- [ ] 전체 시스템 E2E 테스트 참여
- [ ] 보안 대시보드 및 알림 구축

### **최종 완료 기준**
- [ ] 모든 보안 성능 기준 충족
- [ ] 보안 취약점 스캔 정확도 95% 이상
- [ ] False Positive 비율 5% 이하
- [ ] 주요 컴플라이언스 표준 지원 (CIS, PCI DSS)
- [ ] 보안 운영 대시보드 완성

---

## 📚 **TeamB 참조 문서**

### **공통 문서 (필수 숙지)**
- [시스템 아키텍처](../common/01-system-architecture.md) - TeamB 역할 및 통합점
- [기술 스택 표준](../common/02-tech-stack-standards.md) - 개발 표준 및 도구
- [공통 인터페이스](../common/03-common-interfaces.md) - BaseAgent 상속 및 표준 응답
- [통합점 명세](../common/04-integration-points.md) - TeamA 종속성 관리
- [배포 인프라](../common/05-deployment-infrastructure.md) - 보안 모니터링 통합
- [품질 기준](../common/06-testing-quality-standards.md) - 테스트 및 품질 관리

### **📖 세부 구현 가이드 (TeamB 우선순위)**

#### **Week 1-2 우선 참조 (독립 작업)**
- [SecurityAgent 구현](../../k8s-agents-series/agents/03-security-agent.md) - 핵심 보안 Agent 구현
- [Kubescape 통합](../../k8s-agents-series/mcp-integration/03-kubescape-integration.md) - 포괄적 보안 스캔 및 컴플라이언스 도구 통합
- [보안 스캔 시나리오](../../k8s-agents-series/scenarios/03-security-scanning.md) - 실제 보안 스캔 사례
- [개발 환경 설정](../../k8s-agents-series/development/01-environment-setup.md) - 프로젝트 초기 설정

#### **Week 3-4 참조 (TeamA 통합 후)**
- [Agent 통신](../../k8s-agents-series/agents/05-agent-communication.md) - 팀간 Agent 통신
- [다중 Agent 협업](../../k8s-agents-series/scenarios/05-multi-agent-coordination.md) - 팀간 협업 패턴
- [알림 시스템](../../k8s-agents-series/operations/03-alerting-system.md) - 보안 알림 구현
- [테스트 전략](../../k8s-agents-series/development/02-testing-strategy.md) - 보안 테스트 전략

#### **고급 참조 (운영 준비)**
- [MCP 패턴](../../k8s-agents-series/mcp-integration/06-mcp-patterns.md) - 통합 베스트 프랙티스
- [디버깅 가이드](../../k8s-agents-series/development/04-debugging-guide.md) - 보안 관련 문제 해결
- [운영 절차](../../k8s-agents-series/operations/05-operational-procedures.md) - 보안 운영 절차

### **TeamB 성공 기준**
- **PLAN**: MCP 서버 구현 → SecurityAgent 개발 → TeamA 통합 → 전체 테스트
- **GOAL**: 95% 정확도 보안 스캔 + 5% 이하 False Positive + 주요 컴플라이언스 지원
- **METRIC**: 85% 커버리지 + 30초 이미지 스캔 + 100% 통합 성공률

---

**문서 상태**: v1.0 | **최종 수정**: 2025-08-03 | **담당**: TeamB Lead