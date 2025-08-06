#!/usr/bin/env python3
"""Infrastructure Management Agent Example.

이 예제는 인프라 관리에 특화된 에이전트 시스템을 구현합니다.
클라우드 리소스 관리, 비용 최적화, 보안 점검, 백업 관리 등
실제 인프라 운영에 필요한 기능들을 포함합니다.

기능:
- 클라우드 리소스 모니터링 및 최적화
- 비용 분석 및 절감 방안 제시
- 보안 취약점 점검 및 개선 권장
- 자동 백업 및 재해 복구 계획
- 인프라 as Code 관리

실행 방법:
    python infrastructure_agent.py

요구사항:
    pip install boto3 azure-mgmt-compute google-cloud-compute  # 클라우드 SDK (선택사항)
"""

import asyncio
import sys
from dataclasses import dataclass
from pathlib import Path

# sample 모듈들 import
sys.path.append(str(Path(__file__).parent.parent))

from core.data_models import (
    AgentResponse,
    InfrastructureRecommendation,
    Priority,
    TaskType,
)
from core.execution_engine import ExecutionEngine
from core.orchestrator import AgentOrchestrator, BaseAgent

# 클라우드 SDK 가용성 확인
try:
    import boto3

    AWS_AVAILABLE = True
except ImportError:
    AWS_AVAILABLE = False

try:
    from azure.mgmt.compute import ComputeManagementClient

    AZURE_AVAILABLE = True
except ImportError:
    AZURE_AVAILABLE = False

try:
    from google.cloud import compute_v1

    GCP_AVAILABLE = True
except ImportError:
    GCP_AVAILABLE = False

if not any([AWS_AVAILABLE, AZURE_AVAILABLE, GCP_AVAILABLE]):
    print("클라우드 SDK 없이 실행됩니다. 모든 기능을 사용하려면 설치하세요:")
    print("pip install boto3 azure-mgmt-compute google-cloud-compute")


@dataclass
class CloudResource:
    """클라우드 리소스 정보."""

    provider: str  # aws, azure, gcp
    resource_type: str  # ec2, vm, compute_instance
    resource_id: str
    name: str
    status: str
    size: str
    cost_per_hour: float
    utilization: dict[str, float]
    tags: dict[str, str]


class CloudResourceMonitor(BaseAgent):
    """클라우드 리소스 모니터링 에이전트.

    AWS, Azure, GCP의 리소스 상태를 모니터링하고 최적화 방안을 제시합니다.
    """

    def __init__(self):
        super().__init__(
            "cloud_resource_monitor", [TaskType.MONITORING, TaskType.OPTIMIZATION]
        )
        self.supported_providers = []

        if AWS_AVAILABLE:
            self.supported_providers.append("aws")
        if AZURE_AVAILABLE:
            self.supported_providers.append("azure")
        if GCP_AVAILABLE:
            self.supported_providers.append("gcp")

        # 모의 리소스 데이터
        self.mock_resources = self._generate_mock_resources()

    def _generate_mock_resources(self) -> list[CloudResource]:
        """모의 클라우드 리소스 생성."""
        return [
            CloudResource(
                provider="aws",
                resource_type="ec2",
                resource_id="i-0123456789abcdef0",
                name="web-server-prod",
                status="running",
                size="t3.medium",
                cost_per_hour=0.0416,
                utilization={"cpu": 25.5, "memory": 45.2, "disk": 67.8},
                tags={"Environment": "production", "Team": "backend"},
            ),
            CloudResource(
                provider="aws",
                resource_type="ec2",
                resource_id="i-0987654321fedcba0",
                name="database-server",
                status="running",
                size="m5.large",
                cost_per_hour=0.096,
                utilization={"cpu": 78.3, "memory": 82.1, "disk": 89.5},
                tags={"Environment": "production", "Team": "data"},
            ),
            CloudResource(
                provider="azure",
                resource_type="vm",
                resource_id="/subscriptions/.../vm-web-staging",
                name="vm-web-staging",
                status="running",
                size="Standard_B2s",
                cost_per_hour=0.0416,
                utilization={"cpu": 15.2, "memory": 30.8, "disk": 45.3},
                tags={"Environment": "staging", "Team": "frontend"},
            ),
            CloudResource(
                provider="gcp",
                resource_type="compute_instance",
                resource_id="projects/myproject/zones/us-central1-a/instances/worker-1",
                name="worker-1",
                status="running",
                size="n1-standard-2",
                cost_per_hour=0.095,
                utilization={"cpu": 55.7, "memory": 68.4, "disk": 34.2},
                tags={"Environment": "production", "Team": "ml"},
            ),
        ]

    async def process(self, query: str, context: dict = None) -> AgentResponse:
        """리소스 모니터링 요청 처리."""
        query_lower = query.lower()

        if any(
            keyword in query_lower
            for keyword in ["리소스", "resource", "인스턴스", "instance"]
        ):
            return await self._analyze_resources()
        elif any(
            keyword in query_lower for keyword in ["최적화", "optimize", "절약", "save"]
        ):
            return await self._recommend_optimizations()
        elif any(
            keyword in query_lower
            for keyword in ["사용률", "utilization", "성능", "performance"]
        ):
            return await self._analyze_utilization()
        elif any(
            keyword in query_lower for keyword in ["비용", "cost", "요금", "billing"]
        ):
            return await self._analyze_costs()
        else:
            return await self._comprehensive_infrastructure_check()

    async def _analyze_resources(self) -> AgentResponse:
        """리소스 현황 분석."""
        resource_summary = {
            "total_resources": len(self.mock_resources),
            "by_provider": {},
            "by_status": {},
            "by_environment": {},
        }

        # 제공업체별 집계
        for resource in self.mock_resources:
            provider = resource.provider
            resource_summary["by_provider"][provider] = (
                resource_summary["by_provider"].get(provider, 0) + 1
            )

            status = resource.status
            resource_summary["by_status"][status] = (
                resource_summary["by_status"].get(status, 0) + 1
            )

            env = resource.tags.get("Environment", "unknown")
            resource_summary["by_environment"][env] = (
                resource_summary["by_environment"].get(env, 0) + 1
            )

        # 리소스 상세 정보
        resource_details = []
        for resource in self.mock_resources:
            detail = {
                "name": resource.name,
                "provider": resource.provider,
                "type": resource.resource_type,
                "size": resource.size,
                "status": resource.status,
                "monthly_cost": f"${resource.cost_per_hour * 24 * 30:.2f}",
                "cpu_utilization": f"{resource.utilization['cpu']:.1f}%",
            }
            resource_details.append(detail)

        recommendations = []
        warnings = []

        # 사용률 기반 권장사항
        for resource in self.mock_resources:
            if resource.utilization["cpu"] < 20:
                warnings.append(
                    f"{resource.name}: CPU 사용률이 낮음 ({resource.utilization['cpu']:.1f}%)"
                )
                recommendations.append(f"{resource.name}의 인스턴스 크기 축소 검토")
            elif resource.utilization["cpu"] > 80:
                warnings.append(
                    f"{resource.name}: CPU 사용률이 높음 ({resource.utilization['cpu']:.1f}%)"
                )
                recommendations.append(
                    f"{resource.name}의 인스턴스 크기 확대 또는 스케일 아웃 검토"
                )

        return AgentResponse(
            status="warning" if warnings else "success",
            agent_name=self.name,
            task_type=TaskType.MONITORING,
            summary=f"클라우드 리소스 분석 완료 - 총 {len(self.mock_resources)}개 리소스",
            metrics=resource_summary,
            data={"resource_details": resource_details},
            warnings=warnings,
            recommendations=recommendations,
        )

    async def _recommend_optimizations(self) -> AgentResponse:
        """리소스 최적화 권장사항."""
        optimizations = []
        total_potential_savings = 0

        for resource in self.mock_resources:
            monthly_cost = resource.cost_per_hour * 24 * 30

            # CPU 사용률 기반 최적화
            if resource.utilization["cpu"] < 20:
                # 크기 축소 권장
                potential_savings = monthly_cost * 0.5  # 50% 절약 가정
                total_potential_savings += potential_savings

                optimization = InfrastructureRecommendation(
                    title=f"{resource.name} 인스턴스 크기 축소",
                    description=f"CPU 사용률이 {resource.utilization['cpu']:.1f}%로 낮아 오버프로비저닝됨",
                    resource_type="compute",
                    current_usage=resource.utilization["cpu"],
                    recommended_size=self._get_smaller_size(resource.size),
                    cost_impact={"monthly_savings": potential_savings},
                    category="cost_optimization",
                    priority=Priority.MEDIUM,
                    impact="medium",
                    effort="low",
                    commands=[
                        f"# {resource.provider.upper()} 인스턴스 크기 변경",
                        self._get_resize_command(resource),
                    ],
                )
                optimizations.append(optimization)

            # 스케줄 기반 최적화 (staging 환경)
            if resource.tags.get("Environment") == "staging":
                potential_savings = monthly_cost * 0.6  # 야간/주말 중단으로 60% 절약
                total_potential_savings += potential_savings

                optimization = InfrastructureRecommendation(
                    title=f"{resource.name} 스케줄 기반 중단",
                    description="스테이징 환경의 야간/주말 자동 중단으로 비용 절감",
                    resource_type="compute",
                    current_usage=100.0,  # 항상 실행
                    recommended_size="scheduled",
                    cost_impact={"monthly_savings": potential_savings},
                    category="scheduling",
                    priority=Priority.HIGH,
                    impact="high",
                    effort="low",
                    commands=[
                        "# 스케줄러 설정 (예: AWS Lambda + EventBridge)",
                        f"aws events put-rule --schedule-expression 'cron(0 18 * * MON-FRI)' --name stop-{resource.name}",
                        f"aws events put-rule --schedule-expression 'cron(0 9 * * MON-FRI)' --name start-{resource.name}",
                    ],
                )
                optimizations.append(optimization)

        # Reserved Instance 권장 (프로덕션 환경)
        prod_resources = [
            r for r in self.mock_resources if r.tags.get("Environment") == "production"
        ]
        if prod_resources:
            ri_savings = sum(
                r.cost_per_hour * 24 * 30 * 0.3 for r in prod_resources
            )  # 30% 절약
            total_potential_savings += ri_savings

            optimization = InfrastructureRecommendation(
                title="Reserved Instance 구매",
                description="프로덕션 워크로드에 대한 1년 Reserved Instance 구매",
                resource_type="compute",
                current_usage=100.0,
                recommended_size="reserved",
                cost_impact={"monthly_savings": ri_savings},
                category="cost_optimization",
                priority=Priority.HIGH,
                impact="high",
                effort="low",
            )
            optimizations.append(optimization)

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.OPTIMIZATION,
            summary=f"리소스 최적화 분석 완료 - 월 ${total_potential_savings:.2f} 절약 가능",
            data={"optimizations": [opt.__dict__ for opt in optimizations]},
            metrics={
                "total_potential_savings": total_potential_savings,
                "optimization_count": len(optimizations),
            },
            recommendations=[
                f"총 {len(optimizations)}개 최적화 방안으로 월 ${total_potential_savings:.2f} 절약 가능"
            ],
        )

    async def _analyze_utilization(self) -> AgentResponse:
        """리소스 사용률 분석."""
        utilization_stats = {
            "avg_cpu": sum(r.utilization["cpu"] for r in self.mock_resources)
            / len(self.mock_resources),
            "avg_memory": sum(r.utilization["memory"] for r in self.mock_resources)
            / len(self.mock_resources),
            "avg_disk": sum(r.utilization["disk"] for r in self.mock_resources)
            / len(self.mock_resources),
        }

        # 사용률 분포
        cpu_distribution = {
            "low": len([r for r in self.mock_resources if r.utilization["cpu"] < 30]),
            "medium": len(
                [r for r in self.mock_resources if 30 <= r.utilization["cpu"] <= 70]
            ),
            "high": len([r for r in self.mock_resources if r.utilization["cpu"] > 70]),
        }

        recommendations = []
        if utilization_stats["avg_cpu"] < 30:
            recommendations.append(
                "전체적으로 CPU 사용률이 낮음 - 리소스 최적화 검토 필요"
            )
        if cpu_distribution["high"] > 1:
            recommendations.append(
                "높은 CPU 사용률의 인스턴스가 다수 - 스케일링 검토 필요"
            )

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.ANALYSIS,
            summary="리소스 사용률 분석 완료",
            metrics={
                "utilization_averages": utilization_stats,
                "cpu_distribution": cpu_distribution,
            },
            recommendations=recommendations,
        )

    async def _analyze_costs(self) -> AgentResponse:
        """비용 분석."""
        total_monthly_cost = sum(r.cost_per_hour * 24 * 30 for r in self.mock_resources)

        cost_by_provider = {}
        cost_by_environment = {}

        for resource in self.mock_resources:
            monthly_cost = resource.cost_per_hour * 24 * 30

            # 제공업체별 비용
            provider = resource.provider
            cost_by_provider[provider] = (
                cost_by_provider.get(provider, 0) + monthly_cost
            )

            # 환경별 비용
            env = resource.tags.get("Environment", "unknown")
            cost_by_environment[env] = cost_by_environment.get(env, 0) + monthly_cost

        # 가장 비싼 리소스들
        expensive_resources = sorted(
            self.mock_resources, key=lambda r: r.cost_per_hour, reverse=True
        )[:3]

        recommendations = [
            f"총 월간 비용: ${total_monthly_cost:.2f}",
            f"가장 비싼 리소스: {expensive_resources[0].name} (월 ${expensive_resources[0].cost_per_hour * 24 * 30:.2f})",
        ]

        if cost_by_environment.get("staging", 0) > total_monthly_cost * 0.3:
            recommendations.append("스테이징 환경 비용이 높음 - 스케줄링 최적화 검토")

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.ANALYSIS,
            summary=f"비용 분석 완료 - 월간 총 비용 ${total_monthly_cost:.2f}",
            metrics={
                "total_monthly_cost": total_monthly_cost,
                "cost_by_provider": cost_by_provider,
                "cost_by_environment": cost_by_environment,
            },
            recommendations=recommendations,
        )

    async def _comprehensive_infrastructure_check(self) -> AgentResponse:
        """종합 인프라 점검."""
        # 각 분석의 결과를 통합
        resource_result = await self._analyze_resources()
        optimization_result = await self._recommend_optimizations()
        cost_result = await self._analyze_costs()

        # 결과 통합
        combined_metrics = {
            **resource_result.metrics,
            **optimization_result.metrics,
            **cost_result.metrics,
        }

        combined_recommendations = list(
            set(
                resource_result.recommendations
                + optimization_result.recommendations
                + cost_result.recommendations
            )
        )

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.ANALYSIS,
            summary="종합 인프라 점검 완료",
            metrics=combined_metrics,
            recommendations=combined_recommendations[:5],  # 상위 5개만
        )

    def _get_smaller_size(self, current_size: str) -> str:
        """더 작은 인스턴스 크기 추천."""
        size_mapping = {
            "t3.medium": "t3.small",
            "m5.large": "m5.medium",
            "Standard_B2s": "Standard_B1s",
            "n1-standard-2": "n1-standard-1",
        }
        return size_mapping.get(current_size, "smaller")

    def _get_resize_command(self, resource: CloudResource) -> str:
        """리소스 크기 변경 명령어 생성."""
        if resource.provider == "aws":
            return f"aws ec2 modify-instance-attribute --instance-id {resource.resource_id} --instance-type {self._get_smaller_size(resource.size)}"
        elif resource.provider == "azure":
            return f"az vm resize --resource-group myRG --name {resource.name} --size {self._get_smaller_size(resource.size)}"
        elif resource.provider == "gcp":
            return f"gcloud compute instances set-machine-type {resource.name} --machine-type {self._get_smaller_size(resource.size)}"
        return "# Provider-specific resize command"


class SecurityAuditAgent(BaseAgent):
    """보안 감사 에이전트.

    인프라의 보안 설정을 점검하고 개선 권장사항을 제시합니다.
    """

    def __init__(self):
        super().__init__(
            "security_audit_agent", [TaskType.ANALYSIS, TaskType.MAINTENANCE]
        )
        self.security_checks = [
            "open_ports",
            "ssh_key_rotation",
            "ssl_certificates",
            "iam_permissions",
            "network_acls",
            "encryption_at_rest",
            "backup_encryption",
        ]

    async def process(self, query: str, context: dict = None) -> AgentResponse:
        """보안 감사 요청 처리."""
        query_lower = query.lower()

        if any(
            keyword in query_lower for keyword in ["보안", "security", "감사", "audit"]
        ):
            return await self._perform_security_audit()
        elif any(
            keyword in query_lower
            for keyword in ["취약점", "vulnerability", "위험", "risk"]
        ):
            return await self._check_vulnerabilities()
        elif any(
            keyword in query_lower
            for keyword in ["인증서", "certificate", "ssl", "tls"]
        ):
            return await self._check_certificates()
        elif any(
            keyword in query_lower
            for keyword in ["권한", "permission", "iam", "access"]
        ):
            return await self._audit_permissions()
        else:
            return await self._comprehensive_security_check()

    async def _perform_security_audit(self) -> AgentResponse:
        """보안 감사 수행."""
        audit_results = {}
        security_score = 0
        total_checks = len(self.security_checks)
        issues = []
        recommendations = []

        # 각 보안 항목 점검 (모의 결과)
        check_results = {
            "open_ports": {
                "status": "warning",
                "details": "포트 22, 80, 443, 3306이 열려있음",
            },
            "ssh_key_rotation": {
                "status": "error",
                "details": "SSH 키가 90일 이상 미교체됨",
            },
            "ssl_certificates": {
                "status": "warning",
                "details": "2개 인증서가 30일 내 만료 예정",
            },
            "iam_permissions": {
                "status": "error",
                "details": "과도한 권한을 가진 사용자 3명 발견",
            },
            "network_acls": {
                "status": "success",
                "details": "네트워크 ACL 적절히 구성됨",
            },
            "encryption_at_rest": {
                "status": "warning",
                "details": "일부 EBS 볼륨이 암호화되지 않음",
            },
            "backup_encryption": {
                "status": "success",
                "details": "백업이 적절히 암호화됨",
            },
        }

        for check_name, result in check_results.items():
            audit_results[check_name] = result

            if result["status"] == "success":
                security_score += 1
            elif result["status"] == "warning":
                security_score += 0.5
                issues.append(f"⚠️ {check_name}: {result['details']}")
            else:  # error
                issues.append(f"❌ {check_name}: {result['details']}")

        # 권장사항 생성
        if check_results["ssh_key_rotation"]["status"] == "error":
            recommendations.append("SSH 키 즉시 교체 필요")

        if check_results["ssl_certificates"]["status"] == "warning":
            recommendations.append("SSL 인증서 갱신 계획 수립")

        if check_results["iam_permissions"]["status"] == "error":
            recommendations.append("IAM 권한 최소화 원칙 적용")

        if check_results["encryption_at_rest"]["status"] == "warning":
            recommendations.append("모든 저장 장치 암호화 활성화")

        security_percentage = (security_score / total_checks) * 100

        return AgentResponse(
            status=(
                "error"
                if security_percentage < 60
                else "warning" if security_percentage < 80 else "success"
            ),
            agent_name=self.name,
            task_type=TaskType.ANALYSIS,
            summary=f"보안 감사 완료 - 보안 점수: {security_percentage:.1f}%",
            metrics={
                "security_score": security_percentage,
                "passed_checks": security_score,
                "total_checks": total_checks,
                "audit_details": audit_results,
            },
            warnings=issues,
            recommendations=recommendations,
        )

    async def _check_vulnerabilities(self) -> AgentResponse:
        """취약점 점검."""
        vulnerabilities = [
            {
                "severity": "HIGH",
                "type": "Outdated OS packages",
                "description": "Ubuntu 패키지 12개가 보안 업데이트 필요",
                "affected_systems": ["web-server-prod", "database-server"],
                "fix_command": "apt update && apt upgrade -y",
            },
            {
                "severity": "MEDIUM",
                "type": "Weak password policy",
                "description": "암호 정책이 업계 표준에 미달",
                "affected_systems": ["All systems"],
                "fix_command": "Update /etc/pam.d/common-password",
            },
            {
                "severity": "LOW",
                "type": "Unnecessary services",
                "description": "사용하지 않는 서비스가 실행 중",
                "affected_systems": ["vm-web-staging"],
                "fix_command": "systemctl disable unused-service",
            },
        ]

        high_severity = len([v for v in vulnerabilities if v["severity"] == "HIGH"])
        medium_severity = len([v for v in vulnerabilities if v["severity"] == "MEDIUM"])
        low_severity = len([v for v in vulnerabilities if v["severity"] == "LOW"])

        recommendations = [
            f"즉시 수정 필요: 높은 위험도 취약점 {high_severity}개",
            "정기적인 보안 패치 적용 프로세스 수립",
            "취약점 스캐닝 자동화 도구 도입",
        ]

        return AgentResponse(
            status=(
                "error"
                if high_severity > 0
                else "warning" if medium_severity > 0 else "success"
            ),
            agent_name=self.name,
            task_type=TaskType.ANALYSIS,
            summary=f"취약점 점검 완료 - 총 {len(vulnerabilities)}개 발견",
            metrics={
                "total_vulnerabilities": len(vulnerabilities),
                "high_severity": high_severity,
                "medium_severity": medium_severity,
                "low_severity": low_severity,
            },
            data={"vulnerabilities": vulnerabilities},
            recommendations=recommendations,
        )

    async def _check_certificates(self) -> AgentResponse:
        """SSL/TLS 인증서 점검."""
        certificates = [
            {
                "domain": "api.example.com",
                "issuer": "Let's Encrypt",
                "expires": "2024-03-15",
                "days_until_expiry": 45,
                "status": "warning",
            },
            {
                "domain": "admin.example.com",
                "issuer": "DigiCert",
                "expires": "2024-02-20",
                "days_until_expiry": 20,
                "status": "critical",
            },
            {
                "domain": "www.example.com",
                "issuer": "Let's Encrypt",
                "expires": "2024-06-10",
                "days_until_expiry": 120,
                "status": "good",
            },
        ]

        expiring_soon = [
            cert for cert in certificates if cert["days_until_expiry"] < 30
        ]
        critical_certs = [cert for cert in certificates if cert["status"] == "critical"]

        recommendations = []
        if critical_certs:
            recommendations.append(f"즉시 갱신 필요: {len(critical_certs)}개 인증서")
        if expiring_soon:
            recommendations.append("30일 내 만료 예정 인증서 갱신 계획 수립")
            recommendations.append("자동 인증서 갱신 시스템 구축 검토")

        return AgentResponse(
            status=(
                "error" if critical_certs else "warning" if expiring_soon else "success"
            ),
            agent_name=self.name,
            task_type=TaskType.MAINTENANCE,
            summary=f"인증서 점검 완료 - {len(expiring_soon)}개 갱신 필요",
            metrics={
                "total_certificates": len(certificates),
                "expiring_soon": len(expiring_soon),
                "critical": len(critical_certs),
            },
            data={"certificates": certificates},
            recommendations=recommendations,
        )

    async def _audit_permissions(self) -> AgentResponse:
        """권한 감사."""
        # 모의 IAM 사용자 및 권한 데이터
        users_audit = [
            {
                "username": "admin@company.com",
                "permissions": ["AdministratorAccess"],
                "last_activity": "2024-01-14",
                "risk_level": "high",
                "issue": "과도한 권한",
            },
            {
                "username": "developer@company.com",
                "permissions": ["ReadOnlyAccess", "S3FullAccess"],
                "last_activity": "2024-01-15",
                "risk_level": "medium",
                "issue": "프로덕션 접근 권한",
            },
            {
                "username": "service-account-backup",
                "permissions": ["S3FullAccess", "EBSFullAccess"],
                "last_activity": "2024-01-15",
                "risk_level": "low",
                "issue": "없음",
            },
        ]

        high_risk_users = len([u for u in users_audit if u["risk_level"] == "high"])
        medium_risk_users = len([u for u in users_audit if u["risk_level"] == "medium"])

        recommendations = [
            "최소 권한 원칙(Principle of Least Privilege) 적용",
            "정기적인 권한 검토 및 불필요한 권한 제거",
            "Multi-Factor Authentication (MFA) 의무화",
        ]

        if high_risk_users > 0:
            recommendations.insert(
                0, f"즉시 검토 필요: 고위험 사용자 {high_risk_users}명"
            )

        return AgentResponse(
            status=(
                "error"
                if high_risk_users > 0
                else "warning" if medium_risk_users > 0 else "success"
            ),
            agent_name=self.name,
            task_type=TaskType.ANALYSIS,
            summary=f"권한 감사 완료 - {high_risk_users + medium_risk_users}명 검토 필요",
            metrics={
                "total_users": len(users_audit),
                "high_risk": high_risk_users,
                "medium_risk": medium_risk_users,
            },
            data={"users_audit": users_audit},
            recommendations=recommendations,
        )

    async def _comprehensive_security_check(self) -> AgentResponse:
        """종합 보안 점검."""
        # 각 보안 분야별 점검 결과 통합
        audit_result = await self._perform_security_audit()
        vuln_result = await self._check_vulnerabilities()
        cert_result = await self._check_certificates()
        perm_result = await self._audit_permissions()

        # 전체 보안 점수 계산
        scores = [
            audit_result.metrics.get("security_score", 0),
            100
            - (
                vuln_result.metrics.get("high_severity", 0) * 30
                + vuln_result.metrics.get("medium_severity", 0) * 10
            ),
            100
            - (
                cert_result.metrics.get("critical", 0) * 40
                + cert_result.metrics.get("expiring_soon", 0) * 10
            ),
            100
            - (
                perm_result.metrics.get("high_risk", 0) * 25
                + perm_result.metrics.get("medium_risk", 0) * 10
            ),
        ]

        overall_score = sum(scores) / len(scores)

        # 모든 권장사항 통합
        all_recommendations = (
            audit_result.recommendations
            + vuln_result.recommendations
            + cert_result.recommendations
            + perm_result.recommendations
        )

        # 중복 제거 및 우선순위 정렬
        unique_recommendations = list(set(all_recommendations))[:8]

        return AgentResponse(
            status=(
                "error"
                if overall_score < 60
                else "warning" if overall_score < 80 else "success"
            ),
            agent_name=self.name,
            task_type=TaskType.ANALYSIS,
            summary=f"종합 보안 점검 완료 - 전체 보안 점수: {overall_score:.1f}%",
            metrics={
                "overall_security_score": overall_score,
                "audit_score": audit_result.metrics.get("security_score", 0),
                "vulnerability_issues": vuln_result.metrics.get(
                    "total_vulnerabilities", 0
                ),
                "certificate_issues": cert_result.metrics.get("expiring_soon", 0),
                "permission_issues": perm_result.metrics.get("high_risk", 0)
                + perm_result.metrics.get("medium_risk", 0),
            },
            recommendations=unique_recommendations,
        )


class BackupRecoveryAgent(BaseAgent):
    """백업 및 재해복구 관리 에이전트.

    자동 백업 설정, 복구 계획 수립, 백업 상태 모니터링을 담당합니다.
    """

    def __init__(self):
        super().__init__(
            "backup_recovery_agent", [TaskType.MAINTENANCE, TaskType.ANALYSIS]
        )
        self.backup_types = ["database", "application", "configuration", "logs"]

    async def process(self, query: str, context: dict = None) -> AgentResponse:
        """백업/복구 요청 처리."""
        query_lower = query.lower()

        if any(keyword in query_lower for keyword in ["백업", "backup"]):
            return await self._analyze_backup_status()
        elif any(keyword in query_lower for keyword in ["복구", "recovery", "restore"]):
            return await self._create_recovery_plan()
        elif any(keyword in query_lower for keyword in ["재해", "disaster", "dr"]):
            return await self._disaster_recovery_plan()
        else:
            return await self._comprehensive_backup_analysis()

    async def _analyze_backup_status(self) -> AgentResponse:
        """백업 상태 분석."""
        # 모의 백업 상태 데이터
        backup_status = {
            "database": {
                "last_backup": "2024-01-15 02:00:00",
                "backup_size": "2.3 GB",
                "status": "success",
                "retention": "30 days",
                "location": "s3://backup-bucket/db/",
            },
            "application": {
                "last_backup": "2024-01-14 23:30:00",
                "backup_size": "1.8 GB",
                "status": "success",
                "retention": "7 days",
                "location": "s3://backup-bucket/app/",
            },
            "configuration": {
                "last_backup": "2024-01-10 01:00:00",
                "backup_size": "15 MB",
                "status": "warning",
                "retention": "90 days",
                "location": "s3://backup-bucket/config/",
            },
            "logs": {
                "last_backup": "Never",
                "backup_size": "N/A",
                "status": "error",
                "retention": "N/A",
                "location": "Not configured",
            },
        }

        issues = []
        recommendations = []

        for backup_type, details in backup_status.items():
            if details["status"] == "error":
                issues.append(f"{backup_type} 백업이 설정되지 않음")
                recommendations.append(f"{backup_type} 자동 백업 설정 필요")
            elif details["status"] == "warning":
                issues.append(f"{backup_type} 백업이 5일 이상 지연됨")
                recommendations.append(f"{backup_type} 백업 스케줄 점검 필요")

        # 백업 성공률 계산
        successful_backups = len(
            [b for b in backup_status.values() if b["status"] == "success"]
        )
        success_rate = (successful_backups / len(backup_status)) * 100

        actions = []
        if backup_status["logs"]["status"] == "error":
            actions.append(
                {
                    "description": "로그 백업 자동화 설정",
                    "command": "aws s3 sync /var/log/ s3://backup-bucket/logs/$(date +%Y%m%d)/",
                    "impact": "medium",
                    "urgency": "medium",
                    "risk": "low",
                }
            )

        return AgentResponse(
            status=(
                "error"
                if success_rate < 75
                else "warning" if success_rate < 100 else "success"
            ),
            agent_name=self.name,
            task_type=TaskType.MAINTENANCE,
            summary=f"백업 상태 분석 완료 - 성공률 {success_rate:.0f}%",
            metrics={
                "backup_success_rate": success_rate,
                "backup_details": backup_status,
                "total_backup_size": "4.1 GB",
            },
            warnings=issues,
            recommendations=recommendations,
            actions=actions,
        )

    async def _create_recovery_plan(self) -> AgentResponse:
        """복구 계획 수립."""
        recovery_scenarios = [
            {
                "scenario": "데이터베이스 장애",
                "rto": "30분",  # Recovery Time Objective
                "rpo": "1시간",  # Recovery Point Objective
                "steps": [
                    "1. 최신 데이터베이스 백업 확인",
                    "2. 새 데이터베이스 인스턴스 생성",
                    "3. 백업에서 데이터 복원",
                    "4. 애플리케이션 연결 문자열 업데이트",
                    "5. 서비스 정상성 확인",
                ],
                "estimated_time": "25분",
            },
            {
                "scenario": "애플리케이션 서버 장애",
                "rto": "15분",
                "rpo": "0분",
                "steps": [
                    "1. 로드 밸런서에서 장애 서버 제외",
                    "2. 새 인스턴스 시작",
                    "3. 최신 애플리케이션 배포",
                    "4. 헬스체크 통과 확인",
                    "5. 로드 밸런서에 서버 추가",
                ],
                "estimated_time": "12분",
            },
            {
                "scenario": "전체 시스템 장애",
                "rto": "2시간",
                "rpo": "4시간",
                "steps": [
                    "1. 재해복구 사이트 활성화",
                    "2. DNS 레코드 업데이트",
                    "3. 데이터베이스 복원",
                    "4. 애플리케이션 서비스 시작",
                    "5. 전체 시스템 검증",
                ],
                "estimated_time": "90분",
            },
        ]

        recovery_checklist = [
            "복구 팀 연락처 최신화",
            "복구 절차 문서 검토",
            "백업 데이터 무결성 확인",
            "네트워크 및 보안 설정 준비",
            "사용자 공지 메시지 준비",
        ]

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.ANALYSIS,
            summary="재해복구 계획 수립 완료 - 3가지 시나리오",
            data={
                "recovery_scenarios": recovery_scenarios,
                "recovery_checklist": recovery_checklist,
            },
            recommendations=[
                "정기적인 복구 훈련 실시 (분기별)",
                "복구 절차 자동화 스크립트 개발",
                "복구 시간 목표 달성을 위한 인프라 개선",
            ],
        )

    async def _disaster_recovery_plan(self) -> AgentResponse:
        """재해복구 계획."""
        dr_assessment = {
            "current_dr_level": "Bronze",  # Bronze, Silver, Gold, Platinum
            "rto_target": "2시간",
            "rpo_target": "4시간",
            "dr_site_status": "Cold standby",
            "data_replication": "Daily backup",
            "testing_frequency": "연 2회",
        }

        improvement_recommendations = [
            {
                "current": "Cold standby",
                "recommended": "Hot standby",
                "benefit": "RTO를 2시간에서 15분으로 단축",
                "cost_impact": "월 $2,000 추가",
                "priority": "high",
            },
            {
                "current": "Daily backup",
                "recommended": "Real-time replication",
                "benefit": "RPO를 4시간에서 1분으로 단축",
                "cost_impact": "월 $1,500 추가",
                "priority": "medium",
            },
            {
                "current": "연 2회 테스트",
                "recommended": "분기별 테스트",
                "benefit": "복구 신뢰성 향상",
                "cost_impact": "인력 비용 증가",
                "priority": "high",
            },
        ]

        dr_checklist = [
            "DR 사이트 인프라 준비상태 확인",
            "네트워크 연결 및 대역폭 검증",
            "보안 설정 및 접근 권한 확인",
            "모니터링 시스템 설정",
            "복구 팀 역할 및 책임 명확화",
        ]

        return AgentResponse(
            status="warning",  # 개선의 여지가 있음
            agent_name=self.name,
            task_type=TaskType.ANALYSIS,
            summary=f"재해복구 계획 검토 완료 - 현재 레벨: {dr_assessment['current_dr_level']}",
            metrics=dr_assessment,
            data={
                "improvement_recommendations": improvement_recommendations,
                "dr_checklist": dr_checklist,
            },
            recommendations=[
                "DR 레벨을 Silver로 업그레이드 검토",
                "복구 훈련 빈도 증가",
                "실시간 데이터 복제 도입 검토",
            ],
        )

    async def _comprehensive_backup_analysis(self) -> AgentResponse:
        """종합 백업 분석."""
        backup_result = await self._analyze_backup_status()
        recovery_result = await self._create_recovery_plan()
        dr_result = await self._disaster_recovery_plan()

        # 종합 평가
        backup_score = backup_result.metrics.get("backup_success_rate", 0)
        dr_scores = {"Bronze": 25, "Silver": 50, "Gold": 75, "Platinum": 100}
        dr_score = dr_scores.get(
            dr_result.metrics.get("current_dr_level", "Bronze"), 25
        )

        overall_score = (backup_score + dr_score) / 2

        combined_recommendations = list(
            set(
                backup_result.recommendations
                + recovery_result.recommendations
                + dr_result.recommendations
            )
        )

        return AgentResponse(
            status=(
                "error"
                if overall_score < 50
                else "warning" if overall_score < 75 else "success"
            ),
            agent_name=self.name,
            task_type=TaskType.ANALYSIS,
            summary=f"종합 백업/복구 분석 완료 - 전체 점수: {overall_score:.0f}%",
            metrics={
                "overall_score": overall_score,
                "backup_score": backup_score,
                "dr_score": dr_score,
                "backup_details": backup_result.metrics.get("backup_details", {}),
                "dr_level": dr_result.metrics.get("current_dr_level", "Bronze"),
            },
            recommendations=combined_recommendations[:6],
        )


async def demo_infrastructure_management():
    """인프라 관리 시스템 데모."""
    print("🏗️ 인프라 관리 시스템 데모")
    print("=" * 50)

    # 시스템 초기화
    orchestrator = AgentOrchestrator()
    ExecutionEngine()

    # 인프라 전문 에이전트들 등록
    orchestrator.register_agent(CloudResourceMonitor())
    orchestrator.register_agent(SecurityAuditAgent())
    orchestrator.register_agent(BackupRecoveryAgent())

    print(f"✅ {len(orchestrator.agents)}개의 인프라 전문 에이전트 등록 완료")

    # 인프라 관리 시나리오들
    scenarios = [
        {
            "title": "리소스 최적화 분석",
            "query": "클라우드 리소스를 최적화해서 비용을 절약할 방법을 분석해줘",
            "description": "AWS, Azure, GCP 리소스 사용률 분석 및 비용 최적화",
        },
        {
            "title": "보안 감사",
            "query": "인프라 보안 상태를 종합적으로 점검해줘",
            "description": "보안 설정, 취약점, 인증서, 권한 종합 감사",
        },
        {
            "title": "백업 및 재해복구 점검",
            "query": "백업 상태와 재해복구 계획을 점검해줘",
            "description": "백업 현황 및 DR 준비상태 분석",
        },
        {
            "title": "종합 인프라 상태",
            "query": "전체 인프라 상태를 종합적으로 점검하고 개선사항을 알려줘",
            "description": "리소스, 보안, 백업을 모두 포함한 종합 점검",
        },
    ]

    for i, scenario in enumerate(scenarios, 1):
        print(f"\n🔍 시나리오 {i}: {scenario['title']}")
        print(f"📝 설명: {scenario['description']}")
        print(f"💬 쿼리: {scenario['query']}")
        print("-" * 40)

        try:
            result = await orchestrator.process(scenario["query"])

            print(f"✅ 상태: {result['status']}")
            print(f"🤖 참여 에이전트: {', '.join(result['involved_agents'])}")

            # 주요 결과 요약
            for agent_resp in result.get("agent_responses", []):
                agent_name = agent_resp.get("agent_name", "unknown")
                summary = agent_resp.get("summary", "No summary")
                metrics = agent_resp.get("metrics", {})

                print(f"\n📊 {agent_name}:")
                print(f"  요약: {summary}")

                # 주요 메트릭만 표시
                if metrics:
                    for key, value in list(metrics.items())[:3]:
                        if isinstance(value, int | float):
                            if "score" in key or "percentage" in key or "rate" in key:
                                print(f"  • {key}: {value:.1f}%")
                            elif "cost" in key:
                                print(f"  • {key}: ${value:.2f}")
                            else:
                                print(f"  • {key}: {value}")
                        elif isinstance(value, str) and len(str(value)) < 50:
                            print(f"  • {key}: {value}")

                # 권장사항 표시
                recommendations = agent_resp.get("recommendations", [])
                if recommendations:
                    print("  💡 주요 권장사항:")
                    for rec in recommendations[:2]:
                        print(f"    - {rec}")

        except Exception as e:
            print(f"❌ 오류 발생: {str(e)}")

        print()

    # 전체 통계
    print("📈 시스템 통계:")
    stats = orchestrator.get_orchestrator_stats()
    print(f"  총 처리 요청: {stats['total_requests']}")
    print(f"  성공률: {stats['success_rate']:.1%}")

    # 에이전트별 통계
    for agent_stat in stats["agent_stats"]:
        name = agent_stat["name"]
        requests = agent_stat["request_count"]
        success_rate = agent_stat["success_rate"]
        print(f"  • {name}: {requests}회 요청 ({success_rate:.1%} 성공)")


async def demo_cost_optimization():
    """비용 최적화 데모."""
    print("\n💰 비용 최적화 시나리오")
    print("=" * 30)

    monitor = CloudResourceMonitor()
    ExecutionEngine()

    # 비용 최적화 분석
    optimization_result = await monitor._recommend_optimizations()

    if optimization_result.data and "optimizations" in optimization_result.data:
        print("📋 비용 최적화 권장사항:")

        optimizations = optimization_result.data["optimizations"]
        total_savings = sum(
            opt["cost_impact"]["monthly_savings"]
            for opt in optimizations
            if "cost_impact" in opt
        )

        print(f"💰 총 월간 절약 가능 금액: ${total_savings:.2f}")
        print(f"📊 최적화 항목: {len(optimizations)}개")

        for i, opt in enumerate(optimizations[:3], 1):
            savings = opt.get("cost_impact", {}).get("monthly_savings", 0)
            print(f"\n{i}. {opt['title']}")
            print(f"   절약 금액: ${savings:.2f}/월")
            print(f"   영향도: {opt['impact']}, 노력: {opt['effort']}")

            if opt.get("commands"):
                print(f"   실행 명령: {opt['commands'][0]}")


if __name__ == "__main__":
    # 인프라 관리 데모 실행
    asyncio.run(demo_infrastructure_management())

    # 비용 최적화 데모 실행
    asyncio.run(demo_cost_optimization())
