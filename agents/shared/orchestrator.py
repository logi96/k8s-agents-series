"""Universal Agent Orchestration Pattern.

마스터-에이전트 오케스트레이션 패턴을 범용적으로 구현한 모듈입니다.
사용자 요청을 분석하여 적절한 전문 에이전트로 라우팅하고 결과를 종합합니다.

원본: K8s 지능형 운영 시스템의 MasterOrchestrator
적용 가능: 모든 도메인의 멀티 에이전트 시스템
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from dataclasses import asdict
from datetime import datetime
from typing import Any

from .data_models import (
    AgentResponse,
    Recommendation,
    TaskType,
)
from .execution_engine import ExecutionEngine


class BaseAgent(ABC):
    """전문 에이전트의 기본 클래스.

    모든 전문 에이전트가 상속받아야 하는 추상 기본 클래스입니다.
    """

    def __init__(self, name: str, capabilities: list[TaskType]):
        """Initialize base agent with name and capabilities."""
        self.name = name
        self.capabilities = capabilities
        self.logger = logging.getLogger(f"agent.{name}")
        self.request_count = 0
        self.success_count = 0

    @abstractmethod
    async def process(
        self, query: str, context: dict[str, Any] | None = None
    ) -> AgentResponse:
        """에이전트의 핵심 처리 로직.

        Args:
            query: 사용자 쿼리 또는 작업 요청
            context: 추가 컨텍스트 정보

        Returns:
            표준화된 에이전트 응답

        """
        pass

    def can_handle(self, task_type: TaskType) -> bool:
        """이 에이전트가 특정 작업 유형을 처리할 수 있는지 확인."""
        return task_type in self.capabilities

    def get_stats(self) -> dict[str, Any]:
        """에이전트 통계 정보."""
        return {
            "name": self.name,
            "capabilities": [cap.value for cap in self.capabilities],
            "request_count": self.request_count,
            "success_count": self.success_count,
            "success_rate": (
                self.success_count / self.request_count if self.request_count > 0 else 0
            ),
        }


class TaskClassifier:
    """작업 분류기.

    사용자 쿼리를 분석하여 적절한 작업 유형을 결정합니다.
    도메인별로 분류 로직을 커스터마이징할 수 있습니다.
    """

    def __init__(self, domain_keywords: dict[TaskType, list[str]] | None = None):
        """Initialize TaskClassifier with domain keywords.

        Args:
            domain_keywords: 도메인별 키워드 매핑
                예: {TaskType.ANALYSIS: ["analyze", "check", "inspect"]}.
        """
        self.domain_keywords = domain_keywords or self._get_default_keywords()
        self.logger = logging.getLogger("classifier")

    def _get_default_keywords(self) -> dict[TaskType, list[str]]:
        """기본 키워드 매핑."""
        return {
            TaskType.ANALYSIS: [
                "analyze",
                "check",
                "inspect",
                "review",
                "분석",
                "확인",
                "검토",
            ],
            TaskType.OPTIMIZATION: [
                "optimize",
                "improve",
                "enhance",
                "최적화",
                "개선",
                "향상",
            ],
            TaskType.DEPLOYMENT: ["deploy", "install", "setup", "배포", "설치", "설정"],
            TaskType.MONITORING: [
                "monitor",
                "watch",
                "track",
                "모니터",
                "감시",
                "추적",
            ],
            TaskType.MAINTENANCE: [
                "fix",
                "repair",
                "maintain",
                "수정",
                "복구",
                "유지보수",
            ],
            TaskType.GENERAL: ["help", "how", "what", "도움", "방법", "무엇"],
        }

    async def classify(
        self, query: str, context: dict[str, Any] | None = None
    ) -> list[TaskType]:
        """쿼리를 작업 유형으로 분류.

        Args:
            query: 사용자 쿼리
            context: 추가 컨텍스트 (이전 대화 내용 등)

        Returns:
            관련된 작업 유형 목록 (우선순위순)

        """
        query_lower = query.lower()
        task_scores = {}

        # 키워드 기반 스코어링
        for task_type, keywords in self.domain_keywords.items():
            score = 0
            for keyword in keywords:
                if keyword.lower() in query_lower:
                    score += 1
                    if query_lower.startswith(keyword.lower()):
                        score += 1  # 시작 단어에 가산점

            if score > 0:
                task_scores[task_type] = score

        # 컨텍스트 기반 보정
        if context:
            self._apply_context_boost(task_scores, context)

        # 스코어가 없으면 GENERAL로 분류
        if not task_scores:
            task_scores[TaskType.GENERAL] = 1

        # 스코어 기준 정렬
        sorted_tasks = sorted(task_scores.items(), key=lambda x: x[1], reverse=True)

        task_values = [t.value for t, _ in sorted_tasks]
        self.logger.info(
            f"Classified query '{query[:50]}...' as: {task_values}"
        )

        return [task_type for task_type, score in sorted_tasks]

    def _apply_context_boost(
        self, task_scores: dict[TaskType, int], context: dict[str, Any]
    ) -> None:
        """컨텍스트 기반 스코어 보정."""
        # 이전 작업과 연관성이 있으면 가산점
        previous_task = context.get("previous_task_type")
        if previous_task and previous_task in task_scores:
            task_scores[previous_task] = int(task_scores[previous_task] + 0.5)

        # 긴급도가 높으면 관련 작업 유형에 가산점
        if context.get("urgent", False):
            for task_type in [TaskType.MAINTENANCE, TaskType.MONITORING]:
                if task_type in task_scores:
                    task_scores[task_type] = int(task_scores[task_type] + 1)

    def add_keywords(self, task_type: TaskType, keywords: list[str]) -> None:
        """새로운 키워드 추가."""
        if task_type not in self.domain_keywords:
            self.domain_keywords[task_type] = []
        self.domain_keywords[task_type].extend(keywords)


class AgentOrchestrator:
    """마스터 오케스트레이터.

    여러 전문 에이전트를 관리하고 사용자 요청을 적절한 에이전트로 라우팅합니다.
    """

    def __init__(
        self,
        execution_engine: ExecutionEngine | None = None,
        classifier: TaskClassifier | None = None,
    ):
        """Initialize agent orchestrator with engine and classifier."""
        self.agents: dict[str, BaseAgent] = {}
        self.task_agent_mapping: dict[TaskType, list[str]] = {}
        self.classifier = classifier or TaskClassifier()
        self.execution_engine = execution_engine or ExecutionEngine()
        self.logger = logging.getLogger("orchestrator")

        # 통계
        self.request_count = 0
        self.success_count = 0
        self.agent_usage_stats: dict[str, int] = {}

    def register_agent(self, agent: BaseAgent) -> None:
        """전문 에이전트 등록.

        Args:
            agent: 등록할 에이전트 인스턴스

        """
        self.agents[agent.name] = agent

        # 작업 유형별 에이전트 매핑 업데이트
        for capability in agent.capabilities:
            if capability not in self.task_agent_mapping:
                self.task_agent_mapping[capability] = []
            self.task_agent_mapping[capability].append(agent.name)

        capabilities = [c.value for c in agent.capabilities]
        self.logger.info(
            f"Registered agent '{agent.name}' with capabilities: {capabilities}"
        )

    def unregister_agent(self, agent_name: str) -> None:
        """에이전트 등록 해제."""
        if agent_name in self.agents:
            agent = self.agents[agent_name]

            # 매핑에서 제거
            for capability in agent.capabilities:
                if capability in self.task_agent_mapping:
                    self.task_agent_mapping[capability] = [
                        name
                        for name in self.task_agent_mapping[capability]
                        if name != agent_name
                    ]

            del self.agents[agent_name]
            self.logger.info(f"Unregistered agent '{agent_name}'")

    async def process(
        self,
        query: str,
        context: dict[str, Any] | None = None,
        execute: bool = False,
        auto_approve: bool = False,
    ) -> dict[str, Any]:
        """사용자 쿼리 처리.

        Args:
            query: 사용자 쿼리
            context: 추가 컨텍스트
            execute: 권장사항 자동 실행 여부
            auto_approve: 실행 시 자동 승인 여부

        """
        self.request_count += 1
        start_time = datetime.now()

        try:
            # 1. 작업 분류
            task_types = await self.classifier.classify(query, context)

            # 2. 에이전트 라우팅
            agent_responses = await self._route_to_agents(task_types, query, context)

            # 3. 응답 종합
            synthesized_response = self._synthesize_responses(agent_responses)

            # 4. 실행 계획 생성 (필요시)
            action_plan = self._create_action_plan(synthesized_response)

            # 5. 자동 실행 (요청된 경우)
            execution_result = None
            if execute and synthesized_response.get("recommendations"):
                execution_result = await self._execute_recommendations(
                    synthesized_response["recommendations"], auto_approve
                )

            # 최종 응답 구성
            final_response = {
                "status": "success",
                "query": query,
                "task_types": [t.value for t in task_types],
                "involved_agents": [resp.agent_name for resp in agent_responses],
                "response": action_plan,
                "agent_responses": [asdict(resp) for resp in agent_responses],
                "execution_result": execution_result,
                "processing_time": (datetime.now() - start_time).total_seconds(),
                "request_id": self.request_count,
            }

            self.success_count += 1
            self.logger.info(f"Successfully processed query {self.request_count}")

            return final_response

        except Exception as e:
            self.logger.error(f"Failed to process query: {str(e)}")
            return {
                "status": "error",
                "query": query,
                "error": str(e),
                "processing_time": (datetime.now() - start_time).total_seconds(),
                "request_id": self.request_count,
            }

    async def _route_to_agents(
        self,
        task_types: list[TaskType],
        query: str,
        context: dict[str, Any] | None = None,
    ) -> list[AgentResponse]:
        """작업을 적절한 에이전트들로 라우팅."""
        # 중복 제거를 위한 에이전트 세트
        selected_agents: set[str] = set()

        # 각 작업 유형에 대해 가장 적합한 에이전트 선택
        for task_type in task_types:
            if task_type in self.task_agent_mapping:
                # 여러 에이전트가 있는 경우 로드 밸런싱 고려
                available_agents = self.task_agent_mapping[task_type]
                best_agent = self._select_best_agent(available_agents, task_type)
                if best_agent:
                    selected_agents.add(best_agent)

        # GENERAL 작업이고 선택된 에이전트가 없으면 기본 에이전트 사용
        if not selected_agents and TaskType.GENERAL in task_types:
            if self.agents:
                # 가장 범용적인 에이전트 선택 (가장 많은 capability를 가진)
                fallback_agent = max(
                    self.agents.values(), key=lambda a: len(a.capabilities)
                )
                selected_agents.add(fallback_agent.name)

        # 선택된 에이전트들에게 병렬로 요청
        tasks = []
        for agent_name in selected_agents:
            agent = self.agents[agent_name]
            tasks.append(self._call_agent_safely(agent, query, context))

        if not tasks:
            # 처리할 수 있는 에이전트가 없는 경우
            return [
                AgentResponse(
                    status="error",
                    agent_name="orchestrator",
                    task_type=TaskType.GENERAL,
                    summary="No suitable agent found for this query",
                    errors=["No agent available to handle the requested task types"],
                )
            ]

        # 병렬 실행
        responses = await asyncio.gather(*tasks, return_exceptions=True)

        # 예외 처리된 응답들 필터링
        valid_responses = []
        for response in responses:
            if isinstance(response, AgentResponse):
                valid_responses.append(response)
            else:
                # 예외가 발생한 경우
                self.logger.error(f"Agent call failed: {response}")
                valid_responses.append(
                    AgentResponse(
                        status="error",
                        agent_name="unknown",
                        task_type=TaskType.GENERAL,
                        summary="Agent execution failed",
                        errors=[str(response)],
                    )
                )

        return valid_responses

    def _select_best_agent(
        self, available_agents: list[str], task_type: TaskType
    ) -> str | None:
        """최적의 에이전트 선택 (로드 밸런싱 고려)."""
        if not available_agents:
            return None

        if len(available_agents) == 1:
            return available_agents[0]

        # 간단한 로드 밸런싱: 사용 빈도가 낮은 에이전트 우선
        agent_usage = [
            (name, self.agent_usage_stats.get(name, 0))
            for name in available_agents
            if name in self.agents
        ]

        if agent_usage:
            # 사용량이 적은 에이전트 선택
            selected = min(agent_usage, key=lambda x: x[1])[0]
            self.agent_usage_stats[selected] = (
                self.agent_usage_stats.get(selected, 0) + 1
            )
            return selected

        return available_agents[0]

    async def _call_agent_safely(
        self, agent: BaseAgent, query: str, context: dict[str, Any] | None = None
    ) -> AgentResponse:
        """안전한 에이전트 호출 (예외 처리 포함)."""
        try:
            agent.request_count += 1
            response = await agent.process(query, context)

            if response.status == "success":
                agent.success_count += 1

            return response

        except Exception as e:
            self.logger.error(f"Agent {agent.name} failed: {str(e)}")
            return AgentResponse(
                status="error",
                agent_name=agent.name,
                task_type=TaskType.GENERAL,
                summary=f"Agent {agent.name} encountered an error",
                errors=[str(e)],
            )

    def _synthesize_responses(self, responses: list[AgentResponse]) -> dict[str, Any]:
        """여러 에이전트 응답을 종합."""
        synthesized: dict[str, Any] = {
            "status": "success",
            "summary": list[str](),
            "recommendations": list[str](),
            "actions": list[dict[str, Any]](),
            "metrics": dict[str, Any](),
            "errors": list[str](),
            "warnings": list[str](),
        }

        successful_responses = [r for r in responses if r.status == "success"]
        failed_responses = [r for r in responses if r.status == "error"]

        # 실패한 응답이 있으면 경고 상태로 설정
        if failed_responses:
            synthesized["status"] = "warning" if successful_responses else "error"
            for resp in failed_responses:
                synthesized["errors"].extend(list(resp.errors))

        # 성공한 응답들 통합
        for response in successful_responses:
            if response.summary:
                synthesized["summary"].append(
                    f"[{response.agent_name}] {response.summary}"
                )

            synthesized["recommendations"].extend(list(response.recommendations))
            synthesized["actions"].extend(list(response.actions))
            synthesized["metrics"].update(dict(response.metrics))
            synthesized["warnings"].extend(list(response.warnings))

        # 중복 제거
        synthesized["recommendations"] = list(set(synthesized["recommendations"]))

        # 액션 우선순위 정렬
        synthesized["actions"] = self._prioritize_actions(synthesized["actions"])

        return synthesized

    def _prioritize_actions(
        self, actions: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """액션 우선순위 정렬."""

        def get_priority_score(action: dict[str, Any]) -> int:
            score = 0
            if action.get("impact") == "high":
                score += 3
            elif action.get("impact") == "medium":
                score += 2
            elif action.get("impact") == "low":
                score += 1

            if action.get("urgency") == "high":
                score += 2
            elif action.get("urgency") == "medium":
                score += 1

            if action.get("risk") == "low":
                score += 1
            elif action.get("risk") == "high":
                score -= 1

            return score

        return sorted(actions, key=get_priority_score, reverse=True)

    def _create_action_plan(self, synthesized_response: dict[str, Any]) -> str:
        """종합된 응답을 바탕으로 실행 가능한 계획 생성."""
        plan = []

        plan.extend(self._add_status_summary(synthesized_response))
        plan.extend(self._add_metrics_section(synthesized_response))
        plan.extend(self._add_actions_section(synthesized_response))
        plan.extend(self._add_recommendations_section(synthesized_response))
        plan.extend(self._add_warnings_errors_section(synthesized_response))

        return "\n".join(plan) if plan else "처리할 수 있는 내용이 없습니다."

    def _add_status_summary(self, response: dict[str, Any]) -> list[str]:
        """현재 상태 요약 섹션 생성."""
        section = []
        if response["summary"]:
            section.append("## 현재 상태 분석")
            for summary in response["summary"]:
                section.append(f"- {summary}")
        return section

    def _add_metrics_section(self, response: dict[str, Any]) -> list[str]:
        """주요 지표 섹션 생성."""
        section = []
        if response["metrics"]:
            section.append("\n## 주요 지표")
            for key, value in response["metrics"].items():
                section.append(f"- {key}: {value}")
        return section

    def _add_actions_section(self, response: dict[str, Any]) -> list[str]:
        """권장 조치 섹션 생성."""
        section = []
        if response["actions"]:
            section.append("\n## 권장 조치 (우선순위순)")
            for i, action in enumerate(response["actions"][:5], 1):
                description = action.get("description", str(action))
                section.append(f"{i}. {description}")
                if action.get("command"):
                    section.append(f"   실행: `{action['command']}`")
        return section

    def _add_recommendations_section(self, response: dict[str, Any]) -> list[str]:
        """장기 권장사항 섹션 생성."""
        section = []
        if response["recommendations"]:
            section.append("\n## 장기 개선 권장사항")
            for rec in response["recommendations"][:3]:
                section.append(f"- {rec}")
        return section

    def _add_warnings_errors_section(self, response: dict[str, Any]) -> list[str]:
        """경고 및 오류 섹션 생성."""
        section = []
        if response["errors"]:
            section.append("\n## ⚠️ 발생한 오류")
            for error in response["errors"]:
                section.append(f"- {error}")

        if response["warnings"]:
            section.append("\n## ⚠️ 주의사항")
            for warning in response["warnings"]:
                section.append(f"- {warning}")
        return section

    async def _execute_recommendations(
        self, recommendations: list[str], auto_approve: bool = False
    ) -> dict[str, Any]:
        """권장사항 자동 실행."""
        # 권장사항을 Recommendation 객체로 변환
        rec_objects = []
        for i, rec_text in enumerate(recommendations):
            rec = Recommendation(
                title=f"Recommendation {i+1}",
                description=rec_text,
                commands=(
                    [rec_text]
                    if rec_text.startswith(("kubectl", "docker", "python"))
                    else []
                ),
                category="auto_generated",
            )
            rec_objects.append(rec)

        if not rec_objects:
            return {
                "status": "skipped",
                "reason": "No executable recommendations found",
            }

        # 실행 계획 생성
        plan = await self.execution_engine.create_execution_plan(rec_objects)

        # 실행
        result = await self.execution_engine.execute_plan(
            plan, auto_approve=auto_approve
        )

        return result

    def get_orchestrator_stats(self) -> dict[str, Any]:
        """오케스트레이터 통계."""
        return {
            "total_requests": self.request_count,
            "successful_requests": self.success_count,
            "success_rate": (
                self.success_count / self.request_count if self.request_count > 0 else 0
            ),
            "registered_agents": len(self.agents),
            "agent_stats": [agent.get_stats() for agent in self.agents.values()],
            "agent_usage": self.agent_usage_stats,
            "task_coverage": {
                task_type.value: len(agents)
                for task_type, agents in self.task_agent_mapping.items()
            },
        }

    def list_capabilities(self) -> dict[str, list[str]]:
        """등록된 에이전트들의 능력 목록."""
        return {
            task_type.value: agents
            for task_type, agents in self.task_agent_mapping.items()
        }
