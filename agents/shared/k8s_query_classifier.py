"""K8s Query Classifier.

K8s 도메인에 특화된 자연어 쿼리 분류기입니다.
사용자 쿼리를 분석하여 적절한 팀(Operations/Security/Deployment)으로 라우팅합니다.
"""

import logging
import re
from dataclasses import dataclass
from typing import Any

from .data_models import TaskType
from .k8s_models import (
    K8S_DOMAIN_KEYWORDS,
    K8sContext,
    K8sTaskType,
    k8s_task_to_base_task,
)
from .orchestrator import TaskClassifier


@dataclass
class K8sQueryAnalysis:
    """K8s 쿼리 분석 결과."""

    primary_task: K8sTaskType
    secondary_tasks: list[K8sTaskType]
    confidence_score: float
    extracted_context: K8sContext
    mixed_query: bool = False
    complexity: str = "simple"  # simple, moderate, complex


class K8sQueryClassifier(TaskClassifier):
    """K8s 전용 쿼리 분류기.

    사용자의 자연어 쿼리를 분석하여 적절한 K8s 작업 유형으로 분류합니다.
    TeamA(Operations), TeamB(Security), TeamC(Deployment) 중 최적의 팀을 선택합니다.
    """

    def __init__(self) -> None:
        """Initialize K8s query classifier with domain keywords."""
        # K8s 도메인 키워드를 TaskType으로 변환하여 초기화
        converted_keywords = {}
        for k8s_task, keywords in K8S_DOMAIN_KEYWORDS.items():
            base_task = k8s_task_to_base_task(k8s_task)
            converted_keywords[base_task] = keywords

        super().__init__(converted_keywords)
        self.logger = logging.getLogger("k8s.classifier")

        # K8s 특화 패턴들
        self._setup_k8s_patterns()

    def _setup_k8s_patterns(self) -> None:
        """K8s 특화 패턴 설정."""
        self.resource_patterns = {
            "pod": [r"\bpod[s]?\b", r"\b파드[들]?\b"],
            "deployment": [r"\bdeployment[s]?\b", r"\b배포[들]?\b", r"\bdeploy[s]?\b"],
            "service": [r"\bservice[s]?\b", r"\bsvc[s]?\b", r"\b서비스[들]?\b"],
            "namespace": [r"\bnamespace[s]?\b", r"\bns\b", r"\b네임스페이스[들]?\b"],
            "node": [r"\bnode[s]?\b", r"\b노드[들]?\b"],
            "secret": [r"\bsecret[s]?\b", r"\b시크릿[들]?\b"],
            "configmap": [r"\bconfigmap[s]?\b", r"\bcm\b", r"\b컨피그맵[들]?\b"],
        }

        self.mixed_query_indicators = [
            # 여러 도메인을 언급하는 패턴들
            ["보안", "성능"],
            ["security", "performance"],
            ["배포", "모니터링"],
            ["deploy", "monitor"],
            ["전체", "시스템"],
            ["overall", "system"],
            ["헬스체크", "상태"],
            ["health", "status"],
        ]

        self.complexity_indicators = {
            "complex": [
                "자동화",
                "automation",
                "워크플로우",
                "workflow",
                "다단계",
                "multi-step",
                "조건부",
                "conditional",
            ],
            "moderate": [
                "분석",
                "analysis",
                "최적화",
                "optimization",
                "비교",
                "compare",
                "권장사항",
                "recommendation",
            ],
        }

    async def classify(
        self, query: str, context: dict[str, Any] | None = None
    ) -> list[TaskType]:
        """K8s 쿼리 분류 (기본 호환성)."""
        analysis = await self.analyze_k8s_query(query, context)

        # K8sTaskType을 TaskType으로 변환
        result = [k8s_task_to_base_task(analysis.primary_task)]
        if analysis.secondary_tasks:
            result.extend(
                [k8s_task_to_base_task(task) for task in analysis.secondary_tasks]
            )

        return result

    async def analyze_k8s_query(
        self, query: str, context: dict[str, Any] | None = None
    ) -> K8sQueryAnalysis:
        """K8s 쿼리 심화 분석.

        Args:
            query: 사용자 쿼리
            context: 추가 컨텍스트

        Returns:
            K8sQueryAnalysis: 상세 분석 결과

        """
        query_lower = query.lower()

        # 1. 기본 키워드 스코어링
        task_scores = self._calculate_keyword_scores(query_lower)

        # 2. K8s 리소스 패턴 분석
        resource_context = self._extract_resource_context(query_lower)

        # 3. 혼합 쿼리 감지
        is_mixed = self._detect_mixed_query(query_lower)

        # 4. 복잡도 분석
        complexity = self._analyze_complexity(query_lower)

        # 5. 컨텍스트 기반 보정
        if context:
            self._apply_k8s_context_boost(task_scores, context)

        # 6. 최종 분류 결정
        primary_task, secondary_tasks, confidence = (
            self._determine_final_classification(task_scores, is_mixed, complexity)
        )

        # 7. K8s 컨텍스트 추출
        k8s_context = self._build_k8s_context(query, context, resource_context)

        analysis = K8sQueryAnalysis(
            primary_task=primary_task,
            secondary_tasks=secondary_tasks,
            confidence_score=confidence,
            extracted_context=k8s_context,
            mixed_query=is_mixed,
            complexity=complexity,
        )

        self.logger.info(
            f"K8s query classified: '{query[:50]}...' -> "
            f"{primary_task.value} (confidence: {confidence:.2f})"
        )

        return analysis

    def _calculate_keyword_scores(self, query_lower: str) -> dict[K8sTaskType, float]:
        """키워드 기반 스코어 계산."""
        task_scores = {}

        for task_type, keywords in K8S_DOMAIN_KEYWORDS.items():
            score = 0.0
            matched_keywords = []

            for keyword in keywords:
                keyword_lower = keyword.lower()
                if keyword_lower in query_lower:
                    # 기본 점수
                    base_score = 1.0

                    # 시작 단어 가산점
                    if query_lower.startswith(keyword_lower):
                        base_score += 0.5

                    # 완전 단어 매치 가산점
                    if re.search(r"\b" + re.escape(keyword_lower) + r"\b", query_lower):
                        base_score += 0.3

                    # 중요 키워드 가산점
                    if keyword_lower in [
                        "CPU",
                        "memory",
                        "vulnerability",
                        "deploy",
                        "security",
                    ]:
                        base_score += 0.5

                    score += base_score
                    matched_keywords.append(keyword)

            if score > 0:
                task_scores[task_type] = score
                self.logger.debug(
                    f"Task {task_type.value}: score={score:.2f}, "
                    f"keywords={matched_keywords}"
                )

        return task_scores

    def _extract_resource_context(self, query_lower: str) -> dict[str, list[str]]:
        """K8s 리소스 컨텍스트 추출."""
        resource_context = {}

        for resource_type, patterns in self.resource_patterns.items():
            matches = []
            for pattern in patterns:
                found = re.findall(pattern, query_lower, re.IGNORECASE)
                matches.extend(found)

            if matches:
                resource_context[resource_type] = matches

        return resource_context

    def _detect_mixed_query(self, query_lower: str) -> bool:
        """혼합 쿼리 감지."""
        for indicators in self.mixed_query_indicators:
            if all(indicator in query_lower for indicator in indicators):
                return True

        # 여러 도메인 키워드가 동시에 나타나는 경우
        domain_count = 0
        for task_type, keywords in K8S_DOMAIN_KEYWORDS.items():
            if any(keyword.lower() in query_lower for keyword in keywords):
                domain_count += 1

        return domain_count >= 2

    def _analyze_complexity(self, query_lower: str) -> str:
        """쿼리 복잡도 분석."""
        for complexity_level, indicators in self.complexity_indicators.items():
            if any(indicator in query_lower for indicator in indicators):
                return complexity_level

        # 쿼리 길이 기반 복잡도
        word_count = len(query_lower.split())
        if word_count > 15:
            return "complex"
        elif word_count > 8:
            return "moderate"

        return "simple"

    def _apply_k8s_context_boost(
        self, task_scores: dict[K8sTaskType, float], context: dict[str, Any]
    ) -> None:
        """K8s 컨텍스트 기반 스코어 보정."""
        # 이전 작업 컨텍스트
        previous_task = context.get("previous_task_type")
        if previous_task and isinstance(previous_task, K8sTaskType):
            if previous_task in task_scores:
                task_scores[previous_task] += 0.5

        # 네임스페이스 컨텍스트
        namespace = context.get("namespace")
        if namespace:
            # 특정 네임스페이스는 특정 팀과 연관될 수 있음
            if "security" in namespace or "sec" in namespace:
                if K8sTaskType.SECURITY in task_scores:
                    task_scores[K8sTaskType.SECURITY] += 0.3
            elif "deploy" in namespace or "prod" in namespace:
                if K8sTaskType.DEPLOYMENT in task_scores:
                    task_scores[K8sTaskType.DEPLOYMENT] += 0.3

        # 긴급도 컨텍스트
        if context.get("urgent", False):
            # 긴급한 경우 운영팀이 먼저 대응
            if K8sTaskType.OPERATIONS in task_scores:
                task_scores[K8sTaskType.OPERATIONS] += 0.8

    def _determine_final_classification(
        self, task_scores: dict[K8sTaskType, float], is_mixed: bool, complexity: str
    ) -> tuple[K8sTaskType, list[K8sTaskType], float]:
        """최종 분류 결정."""
        if not task_scores:
            return K8sTaskType.OPERATIONS, [], 0.1  # 기본값

        # 스코어 정규화
        max_score = max(task_scores.values())
        normalized_scores = {k: v / max_score for k, v in task_scores.items()}

        # 주 작업 결정
        primary_task = max(task_scores.items(), key=lambda x: x[1])[0]
        confidence = normalized_scores[primary_task]

        # 보조 작업 결정
        secondary_tasks = []
        if is_mixed or complexity == "complex":
            for task_type, norm_score in normalized_scores.items():
                if task_type != primary_task and norm_score > 0.3:
                    secondary_tasks.append(task_type)

        # 혼합 쿼리 표시
        if is_mixed and len(task_scores) > 1:
            secondary_tasks.append(K8sTaskType.MIXED)

        return primary_task, secondary_tasks, confidence

    def _build_k8s_context(
        self,
        query: str,
        context: dict[str, Any] | None,
        resource_context: dict[str, list[str]],
    ) -> K8sContext:
        """K8s 컨텍스트 구축."""
        k8s_context = K8sContext()

        # 기본 컨텍스트에서 추출
        if context:
            k8s_context.namespace = context.get("namespace", "default")
            k8s_context.cluster = context.get("cluster", "default")
            k8s_context.time_range = context.get("time_range")
            k8s_context.labels = context.get("labels", {})

        # 쿼리에서 네임스페이스 추출
        ns_match = re.search(
            r"(?:namespace|ns)\s+([a-zA-Z0-9\-]+)", query, re.IGNORECASE
        )
        if ns_match:
            k8s_context.namespace = ns_match.group(1)

        # 쿼리에서 시간 범위 추출
        time_patterns = [
            r"last\s+(\d+)\s+(minute|hour|day)s?",
            r"past\s+(\d+)\s+(minute|hour|day)s?",
            r"최근\s+(\d+)\s*(분|시간|일)",
        ]

        for pattern in time_patterns:
            time_match = re.search(pattern, query, re.IGNORECASE)
            if time_match:
                amount = time_match.group(1)
                unit = time_match.group(2)
                k8s_context.time_range = {"amount": amount, "unit": unit}
                break

        return k8s_context

    def add_k8s_keywords(self, task_type: K8sTaskType, keywords: list[str]) -> None:
        """K8s 키워드 추가."""
        if task_type not in K8S_DOMAIN_KEYWORDS:
            K8S_DOMAIN_KEYWORDS[task_type] = []
        K8S_DOMAIN_KEYWORDS[task_type].extend(keywords)

        # 부모 클래스에도 업데이트 (TaskType으로 변환)
        converted_keywords = {}
        for k8s_task, kw_list in K8S_DOMAIN_KEYWORDS.items():
            base_task = k8s_task_to_base_task(k8s_task)
            converted_keywords[base_task] = kw_list
        self.domain_keywords = converted_keywords

    def get_classification_stats(self) -> dict[str, Any]:
        """분류 통계."""
        return {
            "total_keywords": sum(
                len(keywords) for keywords in K8S_DOMAIN_KEYWORDS.values()
            ),
            "task_types": [task.value for task in K8sTaskType],
            "resource_patterns": list(self.resource_patterns.keys()),
            "mixed_indicators": len(self.mixed_query_indicators),
        }
