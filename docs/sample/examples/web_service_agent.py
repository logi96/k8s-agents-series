#!/usr/bin/env python3
"""Web Service Management Agent Example.

이 예제는 웹 서비스 관리에 특화된 에이전트 시스템을 구현합니다.
실제 웹 서비스 환경에서 사용할 수 있는 모니터링, 성능 최적화,
배포 관리 기능을 포함합니다.

기능:
- 실시간 성능 모니터링
- 자동 스케일링 계획
- 배포 파이프라인 관리
- CDN 및 캐시 최적화
- 보안 점검

실행 방법:
    python web_service_agent.py

요구사항:
    pip install aiohttp psutil  # HTTP 클라이언트 및 시스템 모니터링
"""

import asyncio
import sys
import time
from pathlib import Path

# sample 모듈들 import
sys.path.append(str(Path(__file__).parent.parent))

from core.data_models import (
    AgentResponse,
    Priority,
    Recommendation,
    TaskType,
)
from core.execution_engine import ExecutionEngine
from core.orchestrator import AgentOrchestrator, BaseAgent

try:
    import aiohttp
    import psutil

    MONITORING_AVAILABLE = True
except ImportError:
    MONITORING_AVAILABLE = False
    print("선택적 의존성 없이 실행됩니다. 모든 기능을 사용하려면 설치하세요:")
    print("pip install aiohttp psutil")


class WebPerformanceMonitor(BaseAgent):
    """웹 성능 모니터링 에이전트.

    웹 사이트의 응답 시간, 가용성, 리소스 사용량을 모니터링합니다.
    """

    def __init__(self):
        super().__init__(
            "web_performance_monitor", [TaskType.MONITORING, TaskType.ANALYSIS]
        )
        self.monitored_urls = [
            "http://localhost:80",
            "http://localhost:8080",
            "http://localhost:3000",
        ]
        self.performance_history = []

    async def process(self, query: str, context: dict = None) -> AgentResponse:
        """성능 모니터링 요청 처리."""
        query_lower = query.lower()

        if any(
            keyword in query_lower
            for keyword in ["성능", "performance", "속도", "응답시간"]
        ):
            return await self._check_performance()
        elif any(
            keyword in query_lower
            for keyword in ["가용성", "availability", "상태", "health"]
        ):
            return await self._check_availability()
        elif any(
            keyword in query_lower
            for keyword in ["분석", "analysis", "리포트", "report"]
        ):
            return await self._generate_performance_report()
        else:
            return await self._comprehensive_check()

    async def _check_performance(self) -> AgentResponse:
        """성능 메트릭 수집."""
        performance_data = {}
        warnings = []
        recommendations = []

        if MONITORING_AVAILABLE:
            # 실제 URL 테스트
            async with aiohttp.ClientSession() as session:
                for url in self.monitored_urls:
                    try:
                        start_time = time.time()
                        async with session.get(url, timeout=10) as response:
                            response_time = (time.time() - start_time) * 1000
                            performance_data[url] = {
                                "response_time": f"{response_time:.0f}ms",
                                "status_code": response.status,
                                "content_length": len(await response.text()),
                            }

                            # 응답 시간 분석
                            if response_time > 2000:  # 2초 이상
                                warnings.append(
                                    f"{url}: 응답 시간이 매우 느림 ({response_time:.0f}ms)"
                                )
                                recommendations.append(f"{url}의 성능 최적화 필요")
                            elif response_time > 1000:  # 1초 이상
                                warnings.append(
                                    f"{url}: 응답 시간이 느림 ({response_time:.0f}ms)"
                                )

                    except TimeoutError:
                        performance_data[url] = {"error": "Timeout"}
                        warnings.append(f"{url}: 타임아웃 발생")
                    except Exception as e:
                        performance_data[url] = {"error": str(e)}
        else:
            # 모의 데이터
            for url in self.monitored_urls:
                performance_data[url] = {
                    "response_time": "150ms",
                    "status_code": 200,
                    "content_length": 4096,
                }

        # 시스템 리소스 확인
        if MONITORING_AVAILABLE:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()

            performance_data["system"] = {
                "cpu_usage": f"{cpu_percent}%",
                "memory_usage": f"{memory.percent}%",
                "memory_available": f"{memory.available // 1024 // 1024}MB",
            }

            if cpu_percent > 80:
                warnings.append("CPU 사용률이 높습니다")
                recommendations.append("서버 스케일 아웃 검토 필요")

            if memory.percent > 85:
                warnings.append("메모리 사용률이 높습니다")
                recommendations.append("메모리 최적화 또는 증설 필요")

        status = "warning" if warnings else "success"

        return AgentResponse(
            status=status,
            agent_name=self.name,
            task_type=TaskType.MONITORING,
            summary=f"웹 성능 모니터링 완료 - {len(self.monitored_urls)}개 URL 확인",
            metrics=performance_data,
            warnings=warnings,
            recommendations=recommendations,
        )

    async def _check_availability(self) -> AgentResponse:
        """서비스 가용성 확인."""
        availability_data = {}
        down_services = []

        if MONITORING_AVAILABLE:
            async with aiohttp.ClientSession() as session:
                for url in self.monitored_urls:
                    try:
                        async with session.get(url, timeout=5) as response:
                            availability_data[url] = {
                                "status": "UP",
                                "status_code": response.status,
                                "response_headers": dict(response.headers),
                            }

                            if response.status >= 400:
                                down_services.append(url)

                    except Exception as e:
                        availability_data[url] = {"status": "DOWN", "error": str(e)}
                        down_services.append(url)

        uptime_percentage = (
            (len(self.monitored_urls) - len(down_services)) / len(self.monitored_urls)
        ) * 100

        recommendations = []
        if down_services:
            recommendations.extend(
                [
                    f"다운된 서비스 복구 필요: {', '.join(down_services)}",
                    "헬스체크 주기 단축 검토",
                    "자동 재시작 스크립트 구성",
                ]
            )

        return AgentResponse(
            status="error" if down_services else "success",
            agent_name=self.name,
            task_type=TaskType.MONITORING,
            summary=f"서비스 가용성 확인 완료 - {uptime_percentage:.1f}% 가용",
            metrics={
                "uptime_percentage": f"{uptime_percentage:.1f}%",
                "total_services": len(self.monitored_urls),
                "down_services": len(down_services),
                "availability_data": availability_data,
            },
            warnings=[f"서비스 {len(down_services)}개 다운"] if down_services else [],
            recommendations=recommendations,
        )

    async def _generate_performance_report(self) -> AgentResponse:
        """성능 분석 리포트 생성."""
        # 24시간 동안의 가상 데이터 생성
        report_data = {
            "period": "last_24_hours",
            "average_response_time": "185ms",
            "peak_response_time": "2.3s",
            "minimum_response_time": "45ms",
            "total_requests": 8432,
            "error_rate": "0.3%",
            "uptime": "99.7%",
        }

        insights = [
            "평균 응답 시간이 목표치(200ms) 내에 있음",
            "피크 시간대(14:00-16:00)에 응답 시간 증가",
            "에러율이 낮은 수준 유지",
            "전체적으로 안정적인 성능 보여줌",
        ]

        recommendations = [
            "CDN 캐싱 정책 최적화로 피크 시간 성능 개선",
            "데이터베이스 쿼리 최적화 검토",
            "정적 리소스 압축 및 최적화",
            "로드 밸런서 설정 점검",
        ]

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.ANALYSIS,
            summary="24시간 성능 분석 리포트 생성 완료",
            metrics=report_data,
            data={"insights": insights},
            recommendations=recommendations,
        )

    async def _comprehensive_check(self) -> AgentResponse:
        """종합 웹 서비스 상태 점검."""
        # 성능과 가용성을 모두 확인
        perf_result = await self._check_performance()
        avail_result = await self._check_availability()

        # 결과 통합
        all_metrics = {**perf_result.metrics, **avail_result.metrics}
        all_warnings = perf_result.warnings + avail_result.warnings
        all_recommendations = list(
            set(perf_result.recommendations + avail_result.recommendations)
        )

        overall_status = (
            "error"
            if "error" in [perf_result.status, avail_result.status]
            else (
                "warning"
                if "warning" in [perf_result.status, avail_result.status]
                else "success"
            )
        )

        return AgentResponse(
            status=overall_status,
            agent_name=self.name,
            task_type=TaskType.MONITORING,
            summary="웹 서비스 종합 상태 점검 완료",
            metrics=all_metrics,
            warnings=all_warnings,
            recommendations=all_recommendations,
        )


class WebScalingAgent(BaseAgent):
    """웹 서비스 스케일링 관리 에이전트.

    트래픽 패턴 분석 및 자동 스케일링 계획을 수립합니다.
    """

    def __init__(self):
        super().__init__(
            "web_scaling_agent", [TaskType.OPTIMIZATION, TaskType.DEPLOYMENT]
        )
        self.current_instances = 2
        self.max_instances = 10
        self.target_cpu_utilization = 70

    async def process(self, query: str, context: dict = None) -> AgentResponse:
        """스케일링 요청 처리."""
        query_lower = query.lower()

        if any(
            keyword in query_lower for keyword in ["스케일", "scale", "확장", "축소"]
        ):
            if "아웃" in query_lower or "out" in query_lower or "확장" in query_lower:
                return await self._plan_scale_out()
            elif "인" in query_lower or "in" in query_lower or "축소" in query_lower:
                return await self._plan_scale_in()
            else:
                return await self._analyze_scaling_needs()
        elif any(
            keyword in query_lower for keyword in ["트래픽", "traffic", "부하", "load"]
        ):
            return await self._analyze_traffic_patterns()
        else:
            return await self._get_current_scaling_status()

    async def _analyze_scaling_needs(self) -> AgentResponse:
        """스케일링 필요성 분석."""
        # 현재 메트릭 분석 (모의 데이터)
        current_metrics = {
            "current_instances": self.current_instances,
            "cpu_utilization": 85,  # 높은 사용률
            "memory_utilization": 78,
            "request_rate": "450 req/sec",
            "response_time": "280ms",
            "error_rate": "0.5%",
        }

        recommendations = []
        actions = []

        # CPU 사용률 기준 스케일링 판단
        if current_metrics["cpu_utilization"] > self.target_cpu_utilization:
            scale_factor = (
                current_metrics["cpu_utilization"] / self.target_cpu_utilization
            )
            recommended_instances = min(
                int(self.current_instances * scale_factor), self.max_instances
            )

            recommendations.append(
                f"CPU 사용률이 목표치({self.target_cpu_utilization}%)를 초과함"
            )
            recommendations.append(
                f"인스턴스를 {self.current_instances}개에서 {recommended_instances}개로 확장 권장"
            )

            actions.append(
                {
                    "description": f"웹 서버 인스턴스 스케일 아웃 ({self.current_instances} → {recommended_instances})",
                    "command": f"docker-compose up --scale web={recommended_instances}",
                    "impact": "high",
                    "urgency": "high",
                    "risk": "low",
                }
            )

        elif current_metrics["cpu_utilization"] < 30:  # 과도하게 낮은 사용률
            recommended_instances = max(int(self.current_instances * 0.7), 1)

            recommendations.append("CPU 사용률이 낮아 리소스 낭비 발생")
            recommendations.append(
                f"인스턴스를 {self.current_instances}개에서 {recommended_instances}개로 축소 권장"
            )

            actions.append(
                {
                    "description": f"웹 서버 인스턴스 스케일 인 ({self.current_instances} → {recommended_instances})",
                    "command": f"docker-compose up --scale web={recommended_instances}",
                    "impact": "medium",
                    "urgency": "low",
                    "risk": "medium",
                }
            )

        # 응답 시간 기준 추가 판단
        if (
            current_metrics["response_time"].replace("ms", "")
            and int(current_metrics["response_time"].replace("ms", "")) > 500
        ):
            recommendations.append("응답 시간이 목표치(500ms)를 초과함")
            actions.append(
                {
                    "description": "로드 밸런서 설정 최적화",
                    "command": "nginx -s reload",
                    "impact": "medium",
                    "urgency": "medium",
                    "risk": "low",
                }
            )

        status = "warning" if actions else "success"

        return AgentResponse(
            status=status,
            agent_name=self.name,
            task_type=TaskType.OPTIMIZATION,
            summary="스케일링 필요성 분석 완료",
            metrics=current_metrics,
            recommendations=recommendations,
            actions=actions,
        )

    async def _plan_scale_out(self) -> AgentResponse:
        """스케일 아웃 계획 수립."""
        new_instance_count = min(self.current_instances + 2, self.max_instances)

        scale_out_actions = [
            {
                "description": "Docker 컨테이너 스케일 아웃",
                "command": f"docker-compose up --scale web={new_instance_count} -d",
                "impact": "high",
                "urgency": "medium",
                "risk": "low",
            },
            {
                "description": "로드 밸런서 설정 업데이트",
                "command": "nginx -s reload",
                "impact": "medium",
                "urgency": "medium",
                "risk": "low",
            },
            {
                "description": "헬스체크 확인",
                "command": "curl -f http://localhost/health || exit 1",
                "impact": "low",
                "urgency": "high",
                "risk": "low",
            },
        ]

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.DEPLOYMENT,
            summary=f"스케일 아웃 계획 수립 ({self.current_instances} → {new_instance_count})",
            actions=scale_out_actions,
            recommendations=[
                f"인스턴스 수가 {self.current_instances}에서 {new_instance_count}로 증가됩니다",
                "스케일 아웃 후 성능 모니터링 필요",
                "비용 증가 검토 필요",
            ],
        )

    async def _plan_scale_in(self) -> AgentResponse:
        """스케일 인 계획 수립."""
        new_instance_count = max(self.current_instances - 1, 1)

        scale_in_actions = [
            {
                "description": "트래픽 드레이닝 대기",
                "command": "sleep 30",
                "impact": "low",
                "urgency": "low",
                "risk": "low",
            },
            {
                "description": "Docker 컨테이너 스케일 인",
                "command": f"docker-compose up --scale web={new_instance_count} -d",
                "impact": "medium",
                "urgency": "low",
                "risk": "medium",
            },
            {
                "description": "서비스 상태 확인",
                "command": "curl -f http://localhost/health || exit 1",
                "impact": "high",
                "urgency": "high",
                "risk": "low",
            },
        ]

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.OPTIMIZATION,
            summary=f"스케일 인 계획 수립 ({self.current_instances} → {new_instance_count})",
            actions=scale_in_actions,
            warnings=["인스턴스 감소로 인한 성능 저하 가능성"],
            recommendations=[
                "스케일 인 후 성능 모니터링 강화",
                "트래픽 증가 시 즉시 스케일 아웃 준비",
                "비용 절감 효과 측정",
            ],
        )

    async def _analyze_traffic_patterns(self) -> AgentResponse:
        """트래픽 패턴 분석."""
        # 24시간 트래픽 패턴 (모의 데이터)
        traffic_patterns = {
            "peak_hours": ["14:00-16:00", "20:00-22:00"],
            "low_hours": ["02:00-06:00"],
            "weekend_pattern": "평일 대비 30% 감소",
            "monthly_growth": "5.2%",
            "seasonal_trends": "연말 20% 증가 예상",
        }

        hourly_requests = {
            "00:00": 120,
            "06:00": 89,
            "12:00": 340,
            "18:00": 450,
            "23:00": 200,
        }

        recommendations = [
            "피크 시간대 자동 스케일링 정책 수립",
            "새벽 시간대 인스턴스 축소로 비용 절감",
            "연말 트래픽 증가에 대비한 용량 계획",
            "CDN 활용으로 트래픽 분산 효과 향상",
        ]

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.ANALYSIS,
            summary="트래픽 패턴 분석 완료",
            metrics=traffic_patterns,
            data={"hourly_requests": hourly_requests},
            recommendations=recommendations,
        )

    async def _get_current_scaling_status(self) -> AgentResponse:
        """현재 스케일링 상태 조회."""
        status_data = {
            "current_instances": self.current_instances,
            "max_instances": self.max_instances,
            "target_cpu_utilization": f"{self.target_cpu_utilization}%",
            "scaling_policy": "Auto-scaling enabled",
            "last_scaling_event": "2시간 전 (Scale out: 2 → 3)",
        }

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.MONITORING,
            summary="현재 스케일링 상태 조회 완료",
            metrics=status_data,
        )


class WebDeploymentAgent(BaseAgent):
    """웹 서비스 배포 관리 에이전트.

    CI/CD 파이프라인 관리, 무중단 배포, 롤백 등을 담당합니다.
    """

    def __init__(self):
        super().__init__(
            "web_deployment_agent", [TaskType.DEPLOYMENT, TaskType.MAINTENANCE]
        )
        self.deployment_environments = ["development", "staging", "production"]
        self.current_version = "v1.2.3"

    async def process(self, query: str, context: dict = None) -> AgentResponse:
        """배포 관련 요청 처리."""
        query_lower = query.lower()

        if any(
            keyword in query_lower
            for keyword in ["배포", "deploy", "릴리스", "release"]
        ):
            return await self._plan_deployment()
        elif any(
            keyword in query_lower for keyword in ["롤백", "rollback", "복구", "revert"]
        ):
            return await self._plan_rollback()
        elif any(
            keyword in query_lower for keyword in ["파이프라인", "pipeline", "ci", "cd"]
        ):
            return await self._check_pipeline_status()
        else:
            return await self._get_deployment_status()

    async def _plan_deployment(self) -> AgentResponse:
        """배포 계획 수립."""
        new_version = "v1.2.4"  # 다음 버전

        deployment_actions = [
            {
                "description": "코드 빌드 및 테스트",
                "command": "npm run build && npm run test",
                "impact": "low",
                "urgency": "high",
                "risk": "low",
            },
            {
                "description": "Docker 이미지 빌드",
                "command": f"docker build -t myapp:{new_version} .",
                "impact": "medium",
                "urgency": "high",
                "risk": "low",
            },
            {
                "description": "스테이징 환경 배포",
                "command": "docker-compose -f docker-compose.staging.yml up -d",
                "impact": "medium",
                "urgency": "medium",
                "risk": "low",
            },
            {
                "description": "스테이징 테스트 실행",
                "command": "npm run test:e2e",
                "impact": "high",
                "urgency": "high",
                "risk": "low",
            },
            {
                "description": "프로덕션 Blue-Green 배포",
                "command": f"kubectl set image deployment/web web=myapp:{new_version}",
                "impact": "high",
                "urgency": "medium",
                "risk": "medium",
            },
            {
                "description": "헬스체크 및 트래픽 전환",
                "command": "kubectl rollout status deployment/web",
                "impact": "high",
                "urgency": "high",
                "risk": "low",
            },
        ]

        deployment_checklist = [
            "데이터베이스 마이그레이션 스크립트 확인",
            "환경 변수 설정 검토",
            "로드밸런서 설정 업데이트",
            "모니터링 알림 준비",
            "롤백 계획 수립",
        ]

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.DEPLOYMENT,
            summary=f"무중단 배포 계획 수립 ({self.current_version} → {new_version})",
            actions=deployment_actions,
            data={"deployment_checklist": deployment_checklist},
            recommendations=[
                "배포 전 데이터베이스 백업 수행",
                "배포 중 실시간 모니터링 필수",
                "문제 발생 시 즉시 롤백 준비",
            ],
        )

    async def _plan_rollback(self) -> AgentResponse:
        """롤백 계획 수립."""
        previous_version = "v1.2.2"

        rollback_actions = [
            {
                "description": "트래픽 차단",
                "command": "kubectl scale deployment/web --replicas=0",
                "impact": "high",
                "urgency": "high",
                "risk": "high",
            },
            {
                "description": f"이전 버전으로 롤백 ({previous_version})",
                "command": f"kubectl set image deployment/web web=myapp:{previous_version}",
                "impact": "high",
                "urgency": "high",
                "risk": "medium",
            },
            {
                "description": "서비스 재시작",
                "command": "kubectl scale deployment/web --replicas=3",
                "impact": "high",
                "urgency": "high",
                "risk": "low",
            },
            {
                "description": "헬스체크 확인",
                "command": "kubectl rollout status deployment/web",
                "impact": "high",
                "urgency": "high",
                "risk": "low",
            },
            {
                "description": "데이터베이스 롤백 (필요시)",
                "command": "mysql -u root -p < /backup/db_backup_pre_deploy.sql",
                "impact": "high",
                "urgency": "medium",
                "risk": "high",
            },
        ]

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.MAINTENANCE,
            summary=f"긴급 롤백 계획 수립 ({self.current_version} → {previous_version})",
            actions=rollback_actions,
            warnings=["롤백 시 일시적인 서비스 중단 발생"],
            recommendations=[
                "롤백 후 즉시 문제 원인 분석",
                "데이터 손실 여부 확인",
                "사용자 공지 및 사과 메시지 준비",
            ],
        )

    async def _check_pipeline_status(self) -> AgentResponse:
        """CI/CD 파이프라인 상태 확인."""
        pipeline_status = {
            "last_build": {
                "status": "SUCCESS",
                "version": self.current_version,
                "duration": "8m 32s",
                "timestamp": "2024-01-15 14:30:00",
            },
            "current_pipeline": {
                "stage": "Testing",
                "progress": "65%",
                "estimated_completion": "3분 후",
            },
            "environments": {
                "development": {"version": "v1.2.4-dev", "status": "Healthy"},
                "staging": {"version": "v1.2.3", "status": "Healthy"},
                "production": {"version": "v1.2.3", "status": "Healthy"},
            },
        }

        recommendations = []
        if pipeline_status["current_pipeline"]["stage"] == "Testing":
            recommendations.append("테스트 완료 후 스테이징 환경 배포 가능")

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.MONITORING,
            summary="CI/CD 파이프라인 상태 확인 완료",
            metrics=pipeline_status,
            recommendations=recommendations,
        )

    async def _get_deployment_status(self) -> AgentResponse:
        """현재 배포 상태 조회."""
        deployment_info = {
            "current_version": self.current_version,
            "deployment_method": "Blue-Green",
            "last_deployment": "3일 전",
            "deployment_frequency": "주 2회",
            "success_rate": "98.5%",
            "average_deployment_time": "12분",
        }

        return AgentResponse(
            status="success",
            agent_name=self.name,
            task_type=TaskType.MONITORING,
            summary="배포 상태 조회 완료",
            metrics=deployment_info,
        )


async def demo_web_service_management():
    """웹 서비스 관리 데모."""
    print("🌐 웹 서비스 관리 시스템 데모")
    print("=" * 50)

    # 시스템 초기화
    orchestrator = AgentOrchestrator()
    ExecutionEngine()

    # 전문 에이전트들 등록
    orchestrator.register_agent(WebPerformanceMonitor())
    orchestrator.register_agent(WebScalingAgent())
    orchestrator.register_agent(WebDeploymentAgent())

    print(f"✅ {len(orchestrator.agents)}개의 웹 서비스 전문 에이전트 등록 완료")

    # 웹 서비스 관리 시나리오들
    scenarios = [
        {
            "title": "성능 모니터링",
            "query": "웹사이트 성능을 확인해줘",
            "description": "실시간 성능 메트릭 수집 및 분석",
        },
        {
            "title": "스케일링 분석",
            "query": "현재 트래픽 상황을 보고 스케일링이 필요한지 분석해줘",
            "description": "트래픽 패턴 분석 및 자동 스케일링 계획",
        },
        {
            "title": "배포 계획",
            "query": "새 버전을 무중단으로 배포하는 계획을 세워줘",
            "description": "Blue-Green 배포 전략 수립",
        },
        {
            "title": "종합 상태 점검",
            "query": "웹 서비스 전체 상태를 종합적으로 점검해줘",
            "description": "성능, 가용성, 배포 상태 종합 점검",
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

            # 주요 메트릭 출력
            for agent_resp in result.get("agent_responses", []):
                agent_name = agent_resp.get("agent_name", "unknown")
                metrics = agent_resp.get("metrics", {})
                warnings = agent_resp.get("warnings", [])
                recommendations = agent_resp.get("recommendations", [])

                print(f"\n📊 {agent_name} 결과:")

                # 중요 메트릭만 표시
                if metrics:
                    for key, value in list(metrics.items())[:3]:
                        if isinstance(value, dict):
                            print(f"  • {key}: [복합 데이터]")
                        else:
                            print(f"  • {key}: {value}")

                if warnings:
                    print(f"  ⚠️ 경고: {len(warnings)}개")
                    for warning in warnings[:2]:
                        print(f"    - {warning}")

                if recommendations:
                    print(f"  💡 권장사항: {len(recommendations)}개")
                    for rec in recommendations[:2]:
                        print(f"    - {rec}")

        except Exception as e:
            print(f"❌ 오류 발생: {str(e)}")

        print()

    # 시스템 통계
    print("📈 시스템 사용 통계:")
    stats = orchestrator.get_orchestrator_stats()
    print(f"  총 처리 요청: {stats['total_requests']}")
    print(f"  성공률: {stats['success_rate']:.1%}")

    for agent_stat in stats["agent_stats"]:
        name = agent_stat["name"]
        requests = agent_stat["request_count"]
        success_rate = agent_stat["success_rate"]
        agent_stat.get("capabilities", [])
        print(f"  • {name}: {requests}회 ({success_rate:.1%} 성공)")


async def demo_deployment_pipeline():
    """배포 파이프라인 데모."""
    print("\n🚀 배포 파이프라인 시뮬레이션")
    print("=" * 40)

    deployment_agent = WebDeploymentAgent()
    execution_engine = ExecutionEngine()

    # 배포 계획 생성
    deploy_result = await deployment_agent.process("새 버전을 프로덕션에 배포해줘")

    if deploy_result.actions:
        print("📋 배포 실행 계획:")

        # 배포 액션들을 실행 계획으로 변환
        deployment_recommendations = []
        for action in deploy_result.actions:
            rec = Recommendation(
                title=action["description"],
                description=f"Impact: {action['impact']}, Risk: {action['risk']}",
                commands=[action["command"]],
                priority=(
                    Priority.HIGH if action["urgency"] == "high" else Priority.MEDIUM
                ),
            )
            deployment_recommendations.append(rec)

        # 실행 계획 생성
        plan = await execution_engine.create_execution_plan(deployment_recommendations)

        print(f"✅ 실행 계획 생성: {plan.name}")
        print(
            f"   총 {len(plan.steps)}단계, 예상 소요시간: {plan.estimated_duration//60}분"
        )

        # Dry run 실행
        print("\n🔄 배포 시뮬레이션 (Dry Run):")
        result = await execution_engine.execute_plan(plan, dry_run=True)

        for i, step_result in enumerate(result["results"], 1):
            step_id = step_result["step_id"]
            status = step_result["status"]
            print(f"  단계 {i} ({step_id}): {status}")

        print(f"\n✅ 시뮬레이션 완료: {result['status']}")


if __name__ == "__main__":
    # 웹 서비스 관리 데모 실행
    asyncio.run(demo_web_service_management())

    # 배포 파이프라인 데모 실행
    asyncio.run(demo_deployment_pipeline())
