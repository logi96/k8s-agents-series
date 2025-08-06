# K8s 지능형 운영 시스템 - 성능 메트릭 및 분석

> **K8s 지능형 운영 시스템** - 성과 지표 추적, ROI 분석 및 성능 최적화  
> 비즈니스 가치 측정과 지속적 성능 개선을 위한 종합적 메트릭 체계

## 📖 문서 네비게이션

- [모니터링 설정](01-monitoring-setup.md)
- [로깅 시스템](02-logging-system.md)
- [알림 시스템](03-alerting-system.md)
- **[성능 메트릭](04-performance-metrics.md)** ← 현재 문서
- [운영 절차](05-operational-procedures.md)

---

## 1. 성능 메트릭 체계 개요

### 1.1 메트릭 분류 및 목적

```yaml
성능 메트릭 계층 구조:

🎯 비즈니스 메트릭 (Level 1):
  - ROI 및 비용 절감
  - 자동화율 및 효율성
  - 사용자 만족도
  - 비즈니스 영향도

⚡ 운영 메트릭 (Level 2):
  - 시스템 가용성
  - 응답 시간 및 처리량
  - 에러율 및 복구 시간
  - 리소스 활용률

🔧 기술 메트릭 (Level 3):
  - 에이전트 성능
  - MCP 서버 통신
  - 인프라 리소스
  - 네트워크 지연
```

### 1.2 성과 지표 목표값 (KPI)

```yaml
핵심 성과 지표 목표:

📈 비즈니스 목표:
  - 월간 비용 절감: $25,000+
  - 운영 자동화율: 80%+
  - 사용자 만족도: 4.5/5.0+
  - MTTR (평균 장애 해결 시간): 30분 이하

⚙️ 시스템 목표:
  - 시스템 가용성: 99.95%+
  - 평균 응답 시간: 3초 이하
  - P95 응답 시간: 10초 이하
  - 쿼리 성공률: 95%+

🔐 보안 목표:
  - 취약점 탐지율: 95%+
  - 보안 정책 준수율: 100%
  - 취약점 평균 해결 시간: 24시간 이하
```

---

## 2. ROI 추적 시스템

### 2.1 ROI 추적기 구현

```python
# monitoring/roi_tracker.py
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Any
import structlog
from dataclasses import dataclass
import numpy as np

logger = structlog.get_logger(__name__)

@dataclass
class MetricPoint:
    """메트릭 데이터 포인트"""
    timestamp: datetime
    value: float
    metadata: Dict[str, Any] = None

class ROITracker:
    """ROI 및 성과 지표 종합 추적기"""
    
    def __init__(self):
        self.metrics = {
            "automation_rate": [],
            "mttr_hours": [],
            "monthly_savings": [],
            "security_detection_rate": [],
            "query_success_rate": [],
            "system_availability": [],
            "user_satisfaction": [],
            "cost_per_query": [],
            "resource_utilization": []
        }
        
        # 목표값 설정
        self.targets = {
            "automation_rate": 80.0,      # 80% 자동화율
            "mttr_hours": 0.5,           # 30분 이하 MTTR
            "monthly_savings": 25000.0,   # $25,000 월간 절감
            "security_detection_rate": 95.0,  # 95% 탐지율
            "query_success_rate": 95.0,   # 95% 성공률
            "system_availability": 99.95, # 99.95% 가용성
            "user_satisfaction": 4.5,     # 4.5/5.0 만족도
            "cost_per_query": 0.10,      # $0.10 per query
            "resource_utilization": 70.0  # 70% 리소스 활용률
        }
        
    def track_automation_rate(self) -> float:
        """운영 자동화율 측정 및 추적"""
        # 지난 24시간 동안의 이슈 처리 분석
        total_issues = self._get_total_issues(hours=24)
        auto_resolved = self._get_auto_resolved_issues(hours=24)
        manual_resolved = self._get_manual_resolved_issues(hours=24)
        
        if total_issues > 0:
            rate = (auto_resolved / total_issues) * 100
            
            metric_point = MetricPoint(
                timestamp=datetime.now(),
                value=rate,
                metadata={
                    "total_issues": total_issues,
                    "auto_resolved": auto_resolved,
                    "manual_resolved": manual_resolved,
                    "automation_efficiency": auto_resolved / (auto_resolved + manual_resolved) if (auto_resolved + manual_resolved) > 0 else 0
                }
            )
            
            self.metrics["automation_rate"].append(metric_point)
            
            logger.info(
                "Automation rate tracked",
                rate=f"{rate:.1f}%",
                total=total_issues,
                automated=auto_resolved,
                target_achievement=f"{(rate/self.targets['automation_rate'])*100:.1f}%"
            )
            
            return rate
        return 0.0
        
    def track_mttr(self) -> float:
        """평균 장애 해결 시간 (MTTR) 측정"""
        # 최근 해결된 이슈들의 해결 시간 분석
        resolved_issues = self._get_resolved_issues(days=7)
        
        if resolved_issues:
            resolution_times = []
            for issue in resolved_issues:
                resolution_time = (issue["resolved_at"] - issue["created_at"]).total_seconds() / 3600
                resolution_times.append(resolution_time)
            
            avg_mttr = np.mean(resolution_times)
            median_mttr = np.median(resolution_times)
            p95_mttr = np.percentile(resolution_times, 95)
            
            metric_point = MetricPoint(
                timestamp=datetime.now(),
                value=avg_mttr,
                metadata={
                    "median_hours": median_mttr,
                    "p95_hours": p95_mttr,
                    "sample_size": len(resolved_issues),
                    "issues_by_severity": self._categorize_issues_by_severity(resolved_issues)
                }
            )
            
            self.metrics["mttr_hours"].append(metric_point)
            
            logger.info(
                "MTTR tracked",
                average_hours=f"{avg_mttr:.2f}",
                median_hours=f"{median_mttr:.2f}",
                p95_hours=f"{p95_mttr:.2f}",
                target_achievement=f"{(self.targets['mttr_hours']/avg_mttr)*100:.1f}%" if avg_mttr > 0 else "100%"
            )
            
            return avg_mttr
        return 0.0
        
    def track_cost_savings(self) -> float:
        """월간 비용 절감 추적 및 분석"""
        current_month = datetime.now().replace(day=1)
        
        # 다양한 절감 카테고리별 계산
        resource_savings = self._calculate_resource_savings(current_month)
        operational_savings = self._calculate_operational_savings(current_month)
        security_savings = self._calculate_security_savings(current_month)
        downtime_prevention_savings = self._calculate_downtime_prevention_savings(current_month)
        
        total_savings = (
            resource_savings + 
            operational_savings + 
            security_savings + 
            downtime_prevention_savings
        )
        
        metric_point = MetricPoint(
            timestamp=datetime.now(),
            value=total_savings,
            metadata={
                "resource_optimization": resource_savings,
                "operational_efficiency": operational_savings,
                "security_prevention": security_savings,
                "downtime_prevention": downtime_prevention_savings,
                "savings_per_category": {
                    "resource": resource_savings,
                    "operational": operational_savings,
                    "security": security_savings,
                    "downtime": downtime_prevention_savings
                },
                "projected_annual": total_savings * 12
            }
        )
        
        self.metrics["monthly_savings"].append(metric_point)
        
        logger.info(
            "Cost savings tracked",
            total=f"${total_savings:,.0f}",
            resource=f"${resource_savings:,.0f}",
            operational=f"${operational_savings:,.0f}",
            security=f"${security_savings:,.0f}",
            downtime_prevention=f"${downtime_prevention_savings:,.0f}",
            target_achievement=f"{(total_savings/self.targets['monthly_savings'])*100:.1f}%"
        )
        
        return total_savings
        
    def track_user_satisfaction(self) -> float:
        """사용자 만족도 추적"""
        # 다양한 만족도 지표 수집
        query_quality_scores = self._get_query_quality_scores(days=7)
        response_time_satisfaction = self._get_response_time_satisfaction(days=7)
        overall_satisfaction = self._get_overall_satisfaction_scores(days=7)
        
        if query_quality_scores and response_time_satisfaction and overall_satisfaction:
            # 가중 평균 계산
            weighted_score = (
                np.mean(query_quality_scores) * 0.4 +  # 쿼리 품질 40%
                np.mean(response_time_satisfaction) * 0.3 +  # 응답 시간 30%
                np.mean(overall_satisfaction) * 0.3  # 전체 만족도 30%
            )
            
            metric_point = MetricPoint(
                timestamp=datetime.now(),
                value=weighted_score,
                metadata={
                    "query_quality_avg": np.mean(query_quality_scores),
                    "response_time_satisfaction": np.mean(response_time_satisfaction),
                    "overall_satisfaction": np.mean(overall_satisfaction),
                    "sample_sizes": {
                        "query_quality": len(query_quality_scores),
                        "response_time": len(response_time_satisfaction),
                        "overall": len(overall_satisfaction)
                    }
                }
            )
            
            self.metrics["user_satisfaction"].append(metric_point)
            
            logger.info(
                "User satisfaction tracked",
                weighted_score=f"{weighted_score:.2f}/5.0",
                query_quality=f"{np.mean(query_quality_scores):.2f}",
                response_satisfaction=f"{np.mean(response_time_satisfaction):.2f}",
                overall=f"{np.mean(overall_satisfaction):.2f}",
                target_achievement=f"{(weighted_score/self.targets['user_satisfaction'])*100:.1f}%"
            )
            
            return weighted_score
        return 0.0
        
    def track_system_performance(self) -> Dict[str, float]:
        """시스템 성능 종합 추적"""
        # 응답 시간 메트릭
        avg_response_time = self._get_average_response_time(hours=1)
        p95_response_time = self._get_p95_response_time(hours=1)
        
        # 성공률 메트릭
        query_success_rate = self._get_query_success_rate(hours=24)
        
        # 가용성 메트릭
        system_availability = self._calculate_system_availability(hours=24)
        
        # 리소스 활용률
        resource_utilization = self._get_resource_utilization(hours=1)
        
        performance_metrics = {
            "avg_response_time": avg_response_time,
            "p95_response_time": p95_response_time,
            "query_success_rate": query_success_rate,
            "system_availability": system_availability,
            "resource_utilization": resource_utilization
        }
        
        # 각 메트릭별 추적
        for metric_name, value in performance_metrics.items():
            if metric_name in self.metrics:
                metric_point = MetricPoint(
                    timestamp=datetime.now(),
                    value=value,
                    metadata={"measurement_period": "1h"}
                )
                self.metrics[metric_name].append(metric_point)
        
        logger.info(
            "System performance tracked",
            **{k: f"{v:.2f}" for k, v in performance_metrics.items()}
        )
        
        return performance_metrics
```

### 2.2 성과 분석 및 리포트 생성

```python
    def generate_comprehensive_report(self, period_days: int = 30) -> Dict[str, Any]:
        """종합 성과 리포트 생성"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=period_days)
        
        report = {
            "report_period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
                "days": period_days
            },
            "executive_summary": {},
            "detailed_metrics": {},
            "trends_analysis": {},
            "achievement_rates": {},
            "recommendations": [],
            "roi_analysis": {}
        }
        
        # 각 메트릭별 분석
        for metric_name, metric_data in self.metrics.items():
            if not metric_data:
                continue
                
            # 기간 내 데이터 필터링
            period_data = [
                point for point in metric_data 
                if start_date <= point.timestamp <= end_date
            ]
            
            if not period_data:
                continue
                
            # 통계 계산
            values = [point.value for point in period_data]
            metric_analysis = {
                "current": values[-1] if values else 0,
                "average": np.mean(values),
                "median": np.median(values),
                "std_dev": np.std(values),
                "min": np.min(values),
                "max": np.max(values),
                "trend": self._calculate_trend(period_data),
                "data_points": len(values),
                "target": self.targets.get(metric_name, 0),
                "achievement_rate": self._calculate_achievement_rate(metric_name, values[-1]) if values else 0
            }
            
            report["detailed_metrics"][metric_name] = metric_analysis
            
        # 종합 달성률 계산
        overall_achievement = np.mean([
            data["achievement_rate"] for data in report["detailed_metrics"].values()
            if data["achievement_rate"] > 0
        ])
        
        report["achievement_rates"]["overall"] = overall_achievement
        
        # ROI 분석
        report["roi_analysis"] = self._calculate_roi_analysis(period_data=report["detailed_metrics"])
        
        # 실행 요약
        report["executive_summary"] = {
            "overall_performance": "excellent" if overall_achievement >= 90 else "good" if overall_achievement >= 75 else "needs_improvement",
            "key_achievements": self._identify_key_achievements(report["detailed_metrics"]),
            "areas_for_improvement": self._identify_improvement_areas(report["detailed_metrics"]),
            "cost_impact": report["roi_analysis"].get("total_value_generated", 0)
        }
        
        # 권장사항 생성
        report["recommendations"] = self._generate_actionable_recommendations(report["detailed_metrics"])
        
        logger.info(
            "Comprehensive report generated",
            period_days=period_days,
            overall_achievement=f"{overall_achievement:.1f}%",
            metrics_count=len(report["detailed_metrics"]),
            recommendations_count=len(report["recommendations"])
        )
        
        return report
        
    def _calculate_roi_analysis(self, period_data: Dict) -> Dict[str, Any]:
        """ROI 상세 분석"""
        roi_analysis = {
            "investment_categories": {
                "infrastructure": 15000,  # 월간 인프라 비용
                "development": 25000,     # 월간 개발 비용
                "operations": 8000        # 월간 운영 비용
            },
            "total_investment": 48000,
            "value_generated": {},
            "roi_ratios": {}
        }
        
        # 가치 생성 계산
        if "monthly_savings" in period_data:
            cost_savings = period_data["monthly_savings"]["current"]
            roi_analysis["value_generated"]["cost_savings"] = cost_savings
            
        if "automation_rate" in period_data:
            automation_value = self._calculate_automation_value(period_data["automation_rate"]["current"])
            roi_analysis["value_generated"]["automation_efficiency"] = automation_value
            
        if "mttr_hours" in period_data:
            downtime_prevention_value = self._calculate_downtime_prevention_value(period_data["mttr_hours"]["current"])
            roi_analysis["value_generated"]["downtime_prevention"] = downtime_prevention_value
            
        # 총 가치 생성
        total_value = sum(roi_analysis["value_generated"].values())
        roi_analysis["total_value_generated"] = total_value
        
        # ROI 비율 계산
        if roi_analysis["total_investment"] > 0:
            roi_analysis["roi_percentage"] = ((total_value - roi_analysis["total_investment"]) / roi_analysis["total_investment"]) * 100
            roi_analysis["payback_period_months"] = roi_analysis["total_investment"] / total_value if total_value > 0 else float('inf')
        
        return roi_analysis
        
    def _generate_actionable_recommendations(self, metrics_data: Dict) -> List[Dict[str, Any]]:
        """실행 가능한 권장사항 생성"""
        recommendations = []
        
        for metric_name, data in metrics_data.items():
            achievement_rate = data["achievement_rate"]
            trend = data["trend"]
            current = data["current"]
            target = data["target"]
            
            # 목표 미달성 항목
            if achievement_rate < 80:
                rec = {
                    "priority": "high" if achievement_rate < 60 else "medium",
                    "metric": metric_name,
                    "issue": f"{metric_name} is {achievement_rate:.1f}% of target",
                    "current_value": current,
                    "target_value": target,
                    "actions": self._get_improvement_actions(metric_name, achievement_rate),
                    "expected_timeline": self._estimate_improvement_timeline(metric_name, achievement_rate),
                    "resources_required": self._estimate_required_resources(metric_name)
                }
                recommendations.append(rec)
                
            # 하락 추세 항목
            elif trend == "declining":
                rec = {
                    "priority": "medium",
                    "metric": metric_name,
                    "issue": f"{metric_name} is showing declining trend",
                    "current_value": current,
                    "target_value": target,
                    "actions": self._get_trend_reversal_actions(metric_name),
                    "expected_timeline": "2-4 weeks",
                    "resources_required": "monitoring and analysis"
                }
                recommendations.append(rec)
        
        # 우선순위별 정렬
        recommendations.sort(key=lambda x: {"high": 1, "medium": 2, "low": 3}[x["priority"]])
        
        return recommendations
        
    def _get_improvement_actions(self, metric_name: str, achievement_rate: float) -> List[str]:
        """메트릭별 개선 액션 제안"""
        actions_map = {
            "automation_rate": [
                "추가 운영 시나리오 자동화 개발",
                "에이전트 학습 데이터 확장",
                "수동 개입이 필요한 케이스 분석 및 개선",
                "자동화 룰 엔진 고도화"
            ],
            "mttr_hours": [
                "진단 알고리즘 개선",
                "자동 복구 기능 확장",
                "에스컬레이션 프로세스 최적화",
                "실시간 모니터링 강화"
            ],
            "monthly_savings": [
                "추가 비용 최적화 기회 탐색",
                "리소스 사용 패턴 심화 분석",
                "자동 스케일링 정책 개선",
                "클라우드 비용 최적화 도구 활용"
            ],
            "query_success_rate": [
                "에러 핸들링 로직 개선",
                "MCP 서버 안정성 향상",
                "쿼리 파싱 및 이해 능력 개선",
                "장애 복구 메커니즘 강화"
            ],
            "user_satisfaction": [
                "사용자 피드백 시스템 개선",
                "응답 품질 향상",
                "UI/UX 개선",
                "개인화 기능 추가"
            ]
        }
        
        return actions_map.get(metric_name, ["상세 분석을 통한 개선 방안 도출"])
```

---

## 3. 성능 최적화 전략

### 3.1 자동 성능 최적화 시스템

```python
# monitoring/performance_optimizer.py
import asyncio
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import structlog

logger = structlog.get_logger(__name__)

@dataclass
class OptimizationRecommendation:
    """성능 최적화 권장사항"""
    category: str  # resource, query, infrastructure
    priority: str  # high, medium, low
    title: str
    description: str
    expected_improvement: float  # 예상 개선율 (%)
    implementation_effort: str  # low, medium, high
    estimated_savings: float  # 예상 절감액 (USD)
    actions: List[str]

class PerformanceOptimizer:
    """자동 성능 최적화 시스템"""
    
    def __init__(self):
        self.optimization_history = []
        self.active_optimizations = {}
        
    async def analyze_performance_bottlenecks(self) -> List[OptimizationRecommendation]:
        """성능 병목점 분석 및 최적화 권장사항 생성"""
        recommendations = []
        
        # 1. 쿼리 성능 분석
        query_recommendations = await self._analyze_query_performance()
        recommendations.extend(query_recommendations)
        
        # 2. 리소스 사용률 분석
        resource_recommendations = await self._analyze_resource_usage()
        recommendations.extend(resource_recommendations)
        
        # 3. MCP 서버 성능 분석
        mcp_recommendations = await self._analyze_mcp_performance()
        recommendations.extend(mcp_recommendations)
        
        # 4. 인프라 최적화 분석
        infrastructure_recommendations = await self._analyze_infrastructure()
        recommendations.extend(infrastructure_recommendations)
        
        # 우선순위별 정렬
        recommendations.sort(key=lambda x: self._calculate_priority_score(x), reverse=True)
        
        logger.info(
            "Performance analysis completed",
            total_recommendations=len(recommendations),
            high_priority=len([r for r in recommendations if r.priority == "high"]),
            estimated_total_savings=sum(r.estimated_savings for r in recommendations)
        )
        
        return recommendations
        
    async def _analyze_query_performance(self) -> List[OptimizationRecommendation]:
        """쿼리 성능 분석"""
        recommendations = []
        
        # 느린 쿼리 패턴 분석
        slow_queries = await self._get_slow_query_patterns()
        
        if slow_queries:
            # 가장 느린 쿼리 타입들에 대한 최적화 권장
            for query_pattern in slow_queries[:3]:  # 상위 3개
                if query_pattern["avg_duration"] > 5.0:  # 5초 이상
                    rec = OptimizationRecommendation(
                        category="query",
                        priority="high" if query_pattern["avg_duration"] > 10.0 else "medium",
                        title=f"Optimize {query_pattern['pattern']} queries",
                        description=f"Query pattern '{query_pattern['pattern']}' has average response time of {query_pattern['avg_duration']:.2f}s",
                        expected_improvement=25.0,  # 25% 응답시간 개선 예상
                        implementation_effort="medium",
                        estimated_savings=self._calculate_query_optimization_savings(query_pattern),
                        actions=[
                            "쿼리 처리 로직 최적화",
                            "캐싱 전략 구현",
                            "병렬 처리 도입",
                            "에이전트 라우팅 개선"
                        ]
                    )
                    recommendations.append(rec)
        
        # 에이전트별 성능 불균형 분석
        agent_performance = await self._get_agent_performance_distribution()
        
        for agent, metrics in agent_performance.items():
            if metrics["error_rate"] > 0.1:  # 10% 이상 에러율
                rec = OptimizationRecommendation(
                    category="query",
                    priority="high",
                    title=f"Improve {agent} agent reliability",
                    description=f"{agent} agent has {metrics['error_rate']*100:.1f}% error rate",
                    expected_improvement=50.0,
                    implementation_effort="high",
                    estimated_savings=5000.0,  # 에러로 인한 운영 비용 절감
                    actions=[
                        "에러 핸들링 로직 강화",
                        "재시도 메커니즘 개선",
                        "입력 검증 강화",
                        "외부 의존성 안정성 개선"
                    ]
                )
                recommendations.append(rec)
        
        return recommendations
        
    async def _analyze_resource_usage(self) -> List[OptimizationRecommendation]:
        """리소스 사용률 분석"""
        recommendations = []
        
        # CPU/메모리 사용 패턴 분석
        resource_metrics = await self._get_resource_usage_patterns()
        
        # CPU 사용률이 낮은 경우 (< 30%)
        if resource_metrics.get("avg_cpu_usage", 0) < 30:
            rec = OptimizationRecommendation(
                category="resource",
                priority="medium",
                title="Optimize resource allocation - CPU underutilized",
                description=f"Average CPU usage is {resource_metrics['avg_cpu_usage']:.1f}%, consider rightsizing",
                expected_improvement=20.0,
                implementation_effort="low",
                estimated_savings=2000.0,  # 월간 인프라 비용 절감
                actions=[
                    "Pod 리소스 request/limit 조정",
                    "수직적 스케일링 적용",
                    "리소스 예약 최적화"
                ]
            )
            recommendations.append(rec)
            
        # 메모리 사용률이 높은 경우 (> 80%)
        if resource_metrics.get("avg_memory_usage", 0) > 80:
            rec = OptimizationRecommendation(
                category="resource",
                priority="high",
                title="Address high memory usage",
                description=f"Average memory usage is {resource_metrics['avg_memory_usage']:.1f}%, risk of OOM",
                expected_improvement=30.0,
                implementation_effort="medium",
                estimated_savings=0.0,  # 안정성 개선 (비용 절감보다는 위험 방지)
                actions=[
                    "메모리 누수 점검",
                    "메모리 limit 증가",
                    "캐시 사이즈 최적화",
                    "가비지 컬렉션 튜닝"
                ]
            )
            recommendations.append(rec)
            
        return recommendations
        
    async def _analyze_mcp_performance(self) -> List[OptimizationRecommendation]:
        """MCP 서버 성능 분석"""
        recommendations = []
        
        # MCP 서버별 성능 지표 수집
        mcp_metrics = await self._get_mcp_server_metrics()
        
        for server_name, metrics in mcp_metrics.items():
            # 높은 에러율
            if metrics.get("error_rate", 0) > 0.05:  # 5% 이상
                rec = OptimizationRecommendation(
                    category="infrastructure",
                    priority="high",
                    title=f"Fix {server_name} MCP server reliability",
                    description=f"{server_name} MCP server has {metrics['error_rate']*100:.1f}% error rate",
                    expected_improvement=40.0,
                    implementation_effort="high",
                    estimated_savings=3000.0,
                    actions=[
                        "MCP 서버 안정성 개선",
                        "연결 풀 최적화",
                        "타임아웃 설정 조정",
                        "헬스체크 강화"
                    ]
                )
                recommendations.append(rec)
                
            # 느린 응답 시간
            if metrics.get("avg_response_time", 0) > 2.0:  # 2초 이상
                rec = OptimizationRecommendation(
                    category="infrastructure",
                    priority="medium",
                    title=f"Optimize {server_name} MCP server performance",
                    description=f"{server_name} MCP server avg response: {metrics['avg_response_time']:.2f}s",
                    expected_improvement=35.0,
                    implementation_effort="medium",
                    estimated_savings=1500.0,
                    actions=[
                        "MCP 서버 캐싱 구현",
                        "쿼리 최적화",
                        "데이터베이스 인덱싱",
                        "연결 재사용 최적화"
                    ]
                )
                recommendations.append(rec)
        
        return recommendations
        
    def _calculate_priority_score(self, rec: OptimizationRecommendation) -> float:
        """최적화 권장사항 우선순위 점수 계산"""
        priority_weights = {"high": 3, "medium": 2, "low": 1}
        effort_weights = {"low": 3, "medium": 2, "high": 1}
        
        priority_score = priority_weights[rec.priority]
        effort_score = effort_weights[rec.implementation_effort]
        impact_score = rec.expected_improvement / 100.0
        savings_score = min(rec.estimated_savings / 5000.0, 2.0)  # 정규화
        
        return (priority_score * 0.3 + 
                effort_score * 0.2 + 
                impact_score * 0.3 + 
                savings_score * 0.2)
        
    async def implement_auto_optimizations(self, recommendations: List[OptimizationRecommendation]) -> Dict[str, Any]:
        """자동으로 적용 가능한 최적화 실행"""
        auto_applicable = [
            rec for rec in recommendations 
            if rec.implementation_effort == "low" and rec.category in ["resource", "query"]
        ]
        
        results = {
            "total_attempted": len(auto_applicable),
            "successful": 0,
            "failed": 0,
            "improvements": {}
        }
        
        for rec in auto_applicable:
            try:
                success = await self._apply_optimization(rec)
                if success:
                    results["successful"] += 1
                    results["improvements"][rec.title] = {
                        "expected_improvement": rec.expected_improvement,
                        "estimated_savings": rec.estimated_savings
                    }
                else:
                    results["failed"] += 1
                    
            except Exception as e:
                logger.error(
                    "Auto-optimization failed",
                    optimization=rec.title,
                    error=str(e)
                )
                results["failed"] += 1
        
        logger.info(
            "Auto-optimization completed",
            attempted=results["total_attempted"],
            successful=results["successful"],
            failed=results["failed"]
        )
        
        return results
        
    async def _apply_optimization(self, rec: OptimizationRecommendation) -> bool:
        """개별 최적화 항목 적용"""
        try:
            if rec.category == "resource" and "rightsizing" in rec.title.lower():
                return await self._apply_resource_rightsizing(rec)
            elif rec.category == "query" and "caching" in rec.description.lower():
                return await self._apply_query_caching(rec)
            
            return False
            
        except Exception as e:
            logger.error(
                "Optimization application failed",
                optimization=rec.title,
                error=str(e)
            )
            return False
            
    async def _apply_resource_rightsizing(self, rec: OptimizationRecommendation) -> bool:
        """리소스 라이트사이징 적용"""
        # Pod 리소스 설정 조정 로직
        logger.info("Applying resource rightsizing", optimization=rec.title)
        
        # 실제 구현에서는 Kubernetes API를 통해 Pod 스펙 조정
        # 여기서는 시뮬레이션
        await asyncio.sleep(1)
        
        return True
        
    async def _apply_query_caching(self, rec: OptimizationRecommendation) -> bool:
        """쿼리 캐싱 적용"""
        logger.info("Applying query caching", optimization=rec.title)
        
        # 캐싱 전략 구현
        await asyncio.sleep(1)
        
        return True
```

---

## 4. 비용 효율성 분석

### 4.1 비용 추적 및 최적화 시스템

```python
# monitoring/cost_analyzer.py
from typing import Dict, List, Any, Tuple
from datetime import datetime, timedelta
import structlog

logger = structlog.get_logger(__name__)

class CostAnalyzer:
    """비용 효율성 분석 및 최적화 시스템"""
    
    def __init__(self):
        self.cost_categories = {
            "infrastructure": 0.0,
            "compute": 0.0,
            "storage": 0.0,
            "network": 0.0,
            "llm_api": 0.0,
            "operational": 0.0
        }
        
    async def analyze_cost_efficiency(self) -> Dict[str, Any]:
        """비용 효율성 종합 분석"""
        analysis = {
            "current_costs": await self._get_current_costs(),
            "cost_trends": await self._analyze_cost_trends(),
            "optimization_opportunities": await self._identify_cost_optimizations(),
            "roi_metrics": await self._calculate_cost_roi(),
            "recommendations": []
        }
        
        # 비용 효율성 점수 계산
        analysis["efficiency_score"] = self._calculate_efficiency_score(analysis)
        
        # 권장사항 생성
        analysis["recommendations"] = self._generate_cost_recommendations(analysis)
        
        logger.info(
            "Cost efficiency analysis completed",
            total_monthly_cost=analysis["current_costs"]["total"],
            efficiency_score=analysis["efficiency_score"],
            optimization_opportunities=len(analysis["optimization_opportunities"])
        )
        
        return analysis
        
    async def _get_current_costs(self) -> Dict[str, float]:
        """현재 비용 분석"""
        costs = {}
        
        # 인프라 비용 (Pod, Node 등)
        costs["infrastructure"] = await self._calculate_infrastructure_costs()
        
        # 컴퓨팅 비용 (CPU, Memory)
        costs["compute"] = await self._calculate_compute_costs()
        
        # 스토리지 비용
        costs["storage"] = await self._calculate_storage_costs()
        
        # 네트워크 비용
        costs["network"] = await self._calculate_network_costs()
        
        # LLM API 비용
        costs["llm_api"] = await self._calculate_llm_api_costs()
        
        # 운영 비용 (인적 비용 등)
        costs["operational"] = await self._calculate_operational_costs()
        
        costs["total"] = sum(costs.values())
        
        return costs
        
    async def _identify_cost_optimizations(self) -> List[Dict[str, Any]]:
        """비용 최적화 기회 식별"""
        optimizations = []
        
        # 1. 미사용 리소스 식별
        unused_resources = await self._find_unused_resources()
        if unused_resources:
            optimizations.append({
                "type": "unused_resources",
                "title": "Remove unused resources",
                "potential_savings": unused_resources["estimated_savings"],
                "resources": unused_resources["resources"],
                "effort": "low"
            })
            
        # 2. 오버프로비저닝된 리소스
        overprovisioned = await self._find_overprovisioned_resources()
        if overprovisioned:
            optimizations.append({
                "type": "rightsizing",
                "title": "Right-size overprovisioned resources",
                "potential_savings": overprovisioned["estimated_savings"],
                "resources": overprovisioned["resources"],
                "effort": "medium"
            })
            
        # 3. 스팟 인스턴스 활용 기회
        spot_opportunities = await self._find_spot_instance_opportunities()
        if spot_opportunities:
            optimizations.append({
                "type": "spot_instances",
                "title": "Utilize spot instances for non-critical workloads",
                "potential_savings": spot_opportunities["estimated_savings"],
                "workloads": spot_opportunities["workloads"],
                "effort": "high"
            })
            
        # 4. 스토리지 최적화
        storage_optimizations = await self._find_storage_optimizations()
        if storage_optimizations:
            optimizations.append({
                "type": "storage_optimization",
                "title": "Optimize storage usage and tiers",
                "potential_savings": storage_optimizations["estimated_savings"],
                "actions": storage_optimizations["actions"],
                "effort": "medium"
            })
            
        return optimizations
        
    def _calculate_efficiency_score(self, analysis: Dict[str, Any]) -> float:
        """비용 효율성 점수 계산 (0-100)"""
        factors = []
        
        # 1. 비용 대비 처리량
        current_costs = analysis["current_costs"]["total"]
        monthly_queries = self._get_monthly_query_count()
        if monthly_queries > 0:
            cost_per_query = current_costs / monthly_queries
            # $0.10 per query를 기준으로 점수 계산
            query_efficiency = min((0.10 / cost_per_query) * 100, 100) if cost_per_query > 0 else 0
            factors.append(query_efficiency)
            
        # 2. 리소스 활용률
        resource_utilization = self._get_average_resource_utilization()
        # 70% 활용률을 목표로 점수 계산
        utilization_score = min((resource_utilization / 70) * 100, 100)
        factors.append(utilization_score)
        
        # 3. 최적화 기회 활용도
        total_optimization_potential = sum(
            opt["potential_savings"] for opt in analysis["optimization_opportunities"]
        )
        if current_costs > 0:
            optimization_ratio = total_optimization_potential / current_costs
            # 20% 이하의 최적화 여지를 목표로 함
            optimization_score = max(100 - (optimization_ratio * 500), 0)
            factors.append(optimization_score)
            
        # 4. 비용 증가율 안정성
        cost_trend = analysis["cost_trends"].get("monthly_growth_rate", 0)
        # 5% 이하의 월간 증가율을 목표
        stability_score = max(100 - (abs(cost_trend) * 20), 0) if cost_trend > 5 else 100
        factors.append(stability_score)
        
        return sum(factors) / len(factors) if factors else 0
```

---

## 5. 다음 단계

성능 메트릭 및 분석 시스템을 완료했습니다. 마지막으로 일상적인 운영 절차를 살펴보세요.

**[운영 절차 →](05-operational-procedures.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0  
- **대상 독자**: 성능 엔지니어, SRE, 비즈니스 분석가
- **필수 배경 지식**: 성과 지표 분석, ROI 계산, 비용 최적화
- **예상 읽기 시간**: 25분