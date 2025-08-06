# K8s 지능형 운영 시스템 - Kubescape MCP 통합

> **K8s 지능형 운영 시스템** - Kubescape MCP 래퍼 구현  
> 포괄적 보안 스캐닝 및 다중 프레임워크 컴플라이언스 도구의 AI 에이전트 통합

## 📖 문서 네비게이션

- [kom-sdk 통합](01-kom-sdk-integration.md)
- [Prometheus 통합](02-prometheus-integration.md)
- **[Kubescape 통합](03-kubescape-integration.md)** ← 현재 문서
- [Fluentbit 통합](04-fluentbit-integration.md)
- [Kubernetes 통합](05-k8s-client-integration.md)
- [MCP 패턴](06-mcp-patterns.md)

---

## 3. Kubescape MCP 통합 개요

### 3.1 Kubescape 포괄적 보안 기능

#### **지원하는 스캔 유형**
```yaml
포괄적 보안 스캔:
  - Kubernetes 클러스터 보안 평가
  - 컨테이너 이미지 취약점 스캔
  - 워크로드 보안 설정 분석
  - 네트워크 정책 검증

다중 프레임워크 컴플라이언스:
  - NSA/CISA Kubernetes Hardening Guide
  - MITRE ATT&CK Framework
  - CIS Kubernetes Benchmark
  - PCI DSS 요구사항
  - SOC 2 컴플라이언스

실시간 위험 평가:
  - CVSS 점수 기반 우선순위
  - 컨텍스트 기반 위험도 평가
  - 자동화된 수정 권장사항
  - 정책 위반 실시간 감지

워크로드 분석:
  - RBAC 권한 분석
  - Pod 보안 표준 검증
  - 시크릿 관리 상태 점검
  - 리소스 할당 보안 검토
```

#### **Kubescape MCP 서버 구조**
```python
# mcp_wrappers/kubescape_mcp/src/server.py
from mcp import Server, Tool
from mcp.types import TextContent
import json
import asyncio
import subprocess
import tempfile
import os
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from enum import Enum
import yaml

class ComplianceFramework(Enum):
    """Kubescape 컴플라이언스 프레임워크"""
    NSA_CISA = "nsa-cisa"
    MITRE = "mitre"
    CIS = "cis-kubernetes"
    PCI_DSS = "pci-dss"
    SOC2 = "soc2"

class SeverityLevel(Enum):
    """취약점 심각도"""
    UNKNOWN = "UNKNOWN"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class ScanTarget(Enum):
    """스캔 대상 유형"""
    CLUSTER = "cluster"
    WORKLOAD = "workload"
    IMAGE = "image"
    YAML = "yaml"

@dataclass
class KubescapeScanResult:
    """Kubescape 스캔 결과 구조"""
    scan_type: str
    target: str
    framework: str
    score: float
    vulnerabilities: List[Dict[str, Any]]
    compliance_violations: List[Dict[str, Any]]
    policy_violations: List[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    summary: Dict[str, Any]
    scan_time: float

class KubescapeMCPServer:
    """Kubescape MCP 서버 구현"""
    
    def __init__(self, cache_dir: str = "/tmp/kubescape"):
        self.server = Server("kubescape-mcp")
        self.cache_dir = cache_dir
        self.kubescape_binary = "/usr/local/bin/kubescape"
        
        # 캐시 디렉토리 생성
        os.makedirs(cache_dir, exist_ok=True)
        
        # 모든 도구 등록
        self._register_tools()
    
    def _register_tools(self):
        """Kubescape MCP 도구들 등록"""
        
        @self.server.tool()
        async def scan_security(
            target: str,
            scan_type: str = "cluster",
            frameworks: Optional[List[str]] = None
        ) -> str:
            """포괄적 보안 스캔 실행
            
            Args:
                target: 스캔 대상 (클러스터, 워크로드, 이미지 등)
                scan_type: 스캔 유형 (cluster, workload, image, yaml)
                frameworks: 적용할 컴플라이언스 프레임워크 리스트
            
            Returns:
                JSON 형태의 스캔 결과
            """
            if frameworks is None:
                frameworks = ["nsa-cisa", "mitre", "cis-kubernetes"]
            
            return await self._execute_security_scan(target, scan_type, frameworks)
        
        @self.server.tool()
        async def check_compliance(
            framework: str,
            target: str = "cluster",
            namespace: Optional[str] = None
        ) -> str:
            """특정 프레임워크 컴플라이언스 검사
            
            Args:
                framework: 컴플라이언스 프레임워크 (nsa-cisa, mitre, cis-kubernetes, pci-dss)
                target: 검사 대상
                namespace: 대상 네임스페이스 (선택적)
            
            Returns:
                JSON 형태의 컴플라이언스 검사 결과
            """
            return await self._execute_compliance_check(framework, target, namespace)
        
        @self.server.tool()
        async def scan_vulnerabilities(
            target: str,
            severity_filter: str = "MEDIUM",
            resource_type: Optional[str] = None
        ) -> str:
            """취약점 스캔 실행
            
            Args:
                target: 스캔 대상
                severity_filter: 최소 심각도 레벨 (LOW, MEDIUM, HIGH, CRITICAL)
                resource_type: 리소스 유형 필터 (선택적)
            
            Returns:
                JSON 형태의 취약점 스캔 결과
            """
            return await self._execute_vulnerability_scan(target, severity_filter, resource_type)
        
        @self.server.tool()
        async def analyze_rbac(
            namespace: Optional[str] = None
        ) -> str:
            """RBAC 권한 분석
            
            Args:
                namespace: 분석할 네임스페이스 (선택적)
            
            Returns:
                JSON 형태의 RBAC 분석 결과
            """
            return await self._execute_rbac_analysis(namespace)
        
        @self.server.tool()
        async def validate_policies(
            resource_yaml: str,
            frameworks: Optional[List[str]] = None
        ) -> str:
            """리소스 정책 검증
            
            Args:
                resource_yaml: 검증할 리소스 YAML
                frameworks: 적용할 정책 프레임워크
            
            Returns:
                JSON 형태의 정책 검증 결과
            """
            if frameworks is None:
                frameworks = ["nsa-cisa", "cis-kubernetes"]
            
            return await self._execute_policy_validation(resource_yaml, frameworks)
    
    async def _execute_security_scan(self, target: str, scan_type: str, frameworks: List[str]) -> str:
        """포괄적 보안 스캔 실행"""
        try:
            # Kubescape 명령어 구성
            cmd = [
                self.kubescape_binary,
                "scan",
                "--format", "json",
                "--output", f"{self.cache_dir}/security_scan_{hash(target)}.json"
            ]
            
            # 프레임워크별 스캔 추가
            for framework in frameworks:
                cmd.extend(["--framework", framework])
            
            if scan_type == "cluster":
                cmd.append("--cluster")
            elif scan_type == "workload":
                cmd.extend(["--workload", target])
            elif scan_type == "yaml":
                cmd.append(target)
            
            # 스캔 실행
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                return json.dumps({
                    "error": f"Kubescape 스캔 실패: {stderr.decode()}",
                    "target": target,
                    "scan_type": scan_type
                })
            
            # 결과 파일 읽기
            result_file = f"{self.cache_dir}/security_scan_{hash(target)}.json"
            if os.path.exists(result_file):
                with open(result_file, 'r') as f:
                    scan_result = json.load(f)
                
                # 결과 가공
                processed_result = self._process_scan_result(scan_result, target, scan_type)
                return json.dumps(processed_result, ensure_ascii=False, indent=2)
            
            return json.dumps({
                "error": "스캔 결과 파일을 찾을 수 없습니다",
                "target": target
            })
            
        except Exception as e:
            return json.dumps({
                "error": f"스캔 실행 중 오류 발생: {str(e)}",
                "target": target,
                "scan_type": scan_type
            })
    
    async def _execute_compliance_check(self, framework: str, target: str, namespace: Optional[str]) -> str:
        """컴플라이언스 검사 실행"""
        try:
            cmd = [
                self.kubescape_binary,
                "scan",
                "--framework", framework,
                "--format", "json",
                "--output", f"{self.cache_dir}/compliance_{framework}_{hash(target)}.json"
            ]
            
            if namespace:
                cmd.extend(["--namespace", namespace])
            
            if target != "cluster":
                cmd.append(target)
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                return json.dumps({
                    "error": f"컴플라이언스 검사 실패: {stderr.decode()}",
                    "framework": framework,
                    "target": target
                })
            
            # 결과 처리
            result_file = f"{self.cache_dir}/compliance_{framework}_{hash(target)}.json"
            if os.path.exists(result_file):
                with open(result_file, 'r') as f:
                    compliance_result = json.load(f)
                
                processed_result = self._process_compliance_result(compliance_result, framework)
                return json.dumps(processed_result, ensure_ascii=False, indent=2)
            
            return json.dumps({
                "error": "컴플라이언스 결과 파일을 찾을 수 없습니다",
                "framework": framework
            })
            
        except Exception as e:
            return json.dumps({
                "error": f"컴플라이언스 검사 중 오류 발생: {str(e)}",
                "framework": framework,
                "target": target
            })
    
    def _process_scan_result(self, raw_result: Dict, target: str, scan_type: str) -> Dict:
        """스캔 결과 가공"""
        # Kubescape 결과를 표준 형식으로 변환
        return {
            "scan_type": scan_type,
            "target": target,
            "timestamp": raw_result.get("metadata", {}).get("scanMetadata", {}).get("scanDate"),
            "frameworks": raw_result.get("metadata", {}).get("scanMetadata", {}).get("frameworks", []),
            "summary": {
                "total_resources": raw_result.get("metadata", {}).get("scanMetadata", {}).get("resourcesCount", 0),
                "failed_resources": len([r for r in raw_result.get("results", []) if r.get("score", 100) < 100]),
                "compliance_score": raw_result.get("metadata", {}).get("scanMetadata", {}).get("complianceScore", 0)
            },
            "vulnerabilities": self._extract_vulnerabilities(raw_result),
            "compliance_violations": self._extract_compliance_violations(raw_result),
            "recommendations": self._extract_recommendations(raw_result)
        }
    
    def _process_compliance_result(self, raw_result: Dict, framework: str) -> Dict:
        """컴플라이언스 결과 가공"""
        return {
            "framework": framework,
            "timestamp": raw_result.get("metadata", {}).get("scanMetadata", {}).get("scanDate"),
            "overall_score": raw_result.get("metadata", {}).get("scanMetadata", {}).get("complianceScore", 0),
            "total_controls": len(raw_result.get("results", [])),
            "passed_controls": len([r for r in raw_result.get("results", []) if r.get("score", 0) == 100]),
            "failed_controls": len([r for r in raw_result.get("results", []) if r.get("score", 0) < 100]),
            "violations": self._extract_compliance_violations(raw_result),
            "recommendations": self._extract_recommendations(raw_result),
            "detailed_results": raw_result.get("results", [])
        }
    
    def _extract_vulnerabilities(self, result: Dict) -> List[Dict]:
        """취약점 정보 추출"""
        vulnerabilities = []
        for resource in result.get("results", []):
            for alert in resource.get("resourceAssessmentResults", []):
                if alert.get("alertType") == "vulnerability":
                    vulnerabilities.append({
                        "resource": resource.get("resourceID"),
                        "vulnerability_id": alert.get("alertID"),
                        "severity": alert.get("severity"),
                        "description": alert.get("alertTitle"),
                        "remediation": alert.get("remediation")
                    })
        return vulnerabilities
    
    def _extract_compliance_violations(self, result: Dict) -> List[Dict]:
        """컴플라이언스 위반 추출"""
        violations = []
        for resource in result.get("results", []):
            if resource.get("score", 100) < 100:
                for alert in resource.get("resourceAssessmentResults", []):
                    violations.append({
                        "resource": resource.get("resourceID"),
                        "control_id": alert.get("controlID"),
                        "control_name": alert.get("controlName"),
                        "severity": alert.get("severity"),
                        "description": alert.get("alertTitle"),
                        "remediation": alert.get("remediation")
                    })
        return violations
    
    def _extract_recommendations(self, result: Dict) -> List[Dict]:
        """수정 권장사항 추출"""
        recommendations = []
        for resource in result.get("results", []):
            for alert in resource.get("resourceAssessmentResults", []):
                if alert.get("remediation"):
                    recommendations.append({
                        "resource": resource.get("resourceID"),
                        "issue": alert.get("alertTitle"),
                        "severity": alert.get("severity"),
                        "recommendation": alert.get("remediation"),
                        "priority": "high" if alert.get("severity") in ["HIGH", "CRITICAL"] else "medium"
                    })
        return recommendations

async def main():
    """Kubescape MCP 서버 시작"""
    server = KubescapeMCPServer()
    
    # 서버 실행
    import mcp.server.stdio
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.server.run(
            read_stream,
            write_stream,
            server.server.create_initialization_options()
        )

if __name__ == "__main__":
    asyncio.run(main())
```

### 3.2 Kubescape MCP 클라이언트 통합

#### **SecurityAgent와 Kubescape MCP 연동**
```python
# agents/security_agent/kubescape_client.py
from typing import Dict, Any, List, Optional
import json
import asyncio
from shared.mcp_client import MCPClient
from shared.exceptions import MCPError

class KubescapeMCPClient:
    """Kubescape MCP 클라이언트"""
    
    def __init__(self, mcp_client: MCPClient):
        self.mcp_client = mcp_client
    
    async def scan_security(
        self,
        target: str = "cluster",
        frameworks: List[str] = None
    ) -> Dict[str, Any]:
        """포괄적 보안 스캔"""
        if frameworks is None:
            frameworks = ["nsa-cisa", "mitre", "cis-kubernetes"]
        
        try:
            result = await self.mcp_client.call_tool(
                "scan_security",
                {
                    "target": target,
                    "scan_type": "cluster",
                    "frameworks": frameworks
                }
            )
            
            if isinstance(result, str):
                return json.loads(result)
            return result
            
        except Exception as e:
            raise MCPError(f"Kubescape 보안 스캔 실패: {str(e)}")
    
    async def check_compliance(
        self,
        framework: str,
        namespace: str = None
    ) -> Dict[str, Any]:
        """컴플라이언스 검사"""
        try:
            params = {
                "framework": framework,
                "target": "cluster"
            }
            
            if namespace:
                params["namespace"] = namespace
            
            result = await self.mcp_client.call_tool("check_compliance", params)
            
            if isinstance(result, str):
                return json.loads(result)
            return result
            
        except Exception as e:
            raise MCPError(f"Kubescape 컴플라이언스 검사 실패: {str(e)}")
    
    async def scan_vulnerabilities(
        self,
        target: str,
        severity_filter: str = "MEDIUM"
    ) -> Dict[str, Any]:
        """취약점 스캔"""
        try:
            result = await self.mcp_client.call_tool(
                "scan_vulnerabilities",
                {
                    "target": target,
                    "severity_filter": severity_filter
                }
            )
            
            if isinstance(result, str):
                return json.loads(result)
            return result
            
        except Exception as e:
            raise MCPError(f"Kubescape 취약점 스캔 실패: {str(e)}")
```

### 3.3 Kubescape 활용 시나리오

#### **시나리오 1: 포괄적 클러스터 보안 검사**
```python
# SecurityAgent에서 Kubescape 활용 예시
async def comprehensive_security_scan(self, namespace: str = None) -> Dict[str, Any]:
    """포괄적 보안 검사"""
    
    # 1. 다중 프레임워크 컴플라이언스 검사
    frameworks = ["nsa-cisa", "mitre", "cis-kubernetes", "pci-dss"]
    compliance_results = {}
    
    for framework in frameworks:
        result = await self.kubescape_client.check_compliance(framework, namespace)
        compliance_results[framework] = result
    
    # 2. 포괄적 보안 스캔
    security_scan = await self.kubescape_client.scan_security(
        target="cluster",
        frameworks=frameworks
    )
    
    # 3. RBAC 분석
    rbac_analysis = await self.kubescape_client.mcp_client.call_tool(
        "analyze_rbac",
        {"namespace": namespace} if namespace else {}
    )
    
    # 4. 결과 통합 및 우선순위 설정
    return {
        "timestamp": security_scan.get("timestamp"),
        "overall_security_score": security_scan.get("summary", {}).get("compliance_score", 0),
        "compliance_status": {
            framework: result.get("overall_score", 0) 
            for framework, result in compliance_results.items()
        },
        "critical_vulnerabilities": [
            v for v in security_scan.get("vulnerabilities", [])
            if v.get("severity") == "CRITICAL"
        ],
        "high_priority_violations": [
            v for v in security_scan.get("compliance_violations", [])
            if v.get("severity") == "HIGH"
        ],
        "rbac_issues": json.loads(rbac_analysis) if isinstance(rbac_analysis, str) else rbac_analysis,
        "recommendations": security_scan.get("recommendations", [])[:10],  # 상위 10개
        "summary": {
            "total_frameworks_checked": len(frameworks),
            "frameworks_passed": len([f for f, r in compliance_results.items() if r.get("overall_score", 0) >= 80]),
            "critical_issues": len([v for v in security_scan.get("vulnerabilities", []) if v.get("severity") == "CRITICAL"]),
            "immediate_actions_required": len([r for r in security_scan.get("recommendations", []) if r.get("priority") == "high"])
        }
    }
```

---

## 📋 **Kubescape MCP 통합 체크리스트**

### **개발 단계**
- [ ] Kubescape MCP 서버 기본 구조 구현
- [ ] 포괄적 보안 스캔 도구 등록 (scan_security)
- [ ] 다중 프레임워크 컴플라이언스 검사 (check_compliance)  
- [ ] 취약점 스캔 기능 (scan_vulnerabilities)
- [ ] RBAC 분석 도구 (analyze_rbac)
- [ ] 정책 검증 도구 (validate_policies)

### **통합 단계**
- [ ] SecurityAgent와 KubescapeMCPClient 연동
- [ ] 표준 응답 형식 맞춤 구현
- [ ] 에러 처리 및 재시도 로직
- [ ] 캐싱 및 성능 최적화

### **테스트 단계**
- [ ] 단위 테스트: 각 도구별 기능 검증
- [ ] 통합 테스트: SecurityAgent 연동 검증
- [ ] 성능 테스트: 대용량 클러스터 스캔
- [ ] E2E 테스트: 전체 보안 워크플로우

### **운영 단계**
- [ ] 프로덕션 배포 및 모니터링
- [ ] 보안 스캔 결과 대시보드 통합
- [ ] 알림 및 자동 대응 시스템 연동
- [ ] 정기적 컴플라이언스 리포트 생성

---

**문서 상태**: v1.0 | **최종 수정**: 2025-08-05 | **구현 진행률**: MCP 서버 구조 설계 완료