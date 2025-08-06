# K8s 지능형 운영 시스템 - 운영 절차

> **K8s 지능형 운영 시스템** - 일일/주간/월간 운영 절차 및 유지보수 가이드  
> 안정적인 프로덕션 운영을 위한 체계적인 운영 매뉴얼

## 📖 문서 네비게이션

- [모니터링 설정](01-monitoring-setup.md)
- [로깅 시스템](02-logging-system.md)
- [알림 시스템](03-alerting-system.md)
- [성능 메트릭](04-performance-metrics.md)
- **[운영 절차](05-operational-procedures.md)** ← 현재 문서

---

## 1. 일일 운영 절차

### 1.1 시스템 상태 확인 (매일 오전 9시)

```bash
#!/bin/bash
# scripts/daily-health-check.sh
# 일일 시스템 헬스체크 스크립트

echo "🔍 K8s Intelligent Operations - Daily Health Check"
echo "Date: $(date)"
echo "=========================================="

# 1. Pod 상태 확인
echo "📊 Checking Pod Status..."
kubectl get pods -n k8s-ops-prod -o wide

# 2. 에이전트 상태 확인
echo "🤖 Checking Agent Status..."
kubectl logs -n k8s-ops-prod deployment/k8s-ops-master --tail=10
kubectl logs -n k8s-ops-prod deployment/k8s-ops-ops-agent --tail=10
kubectl logs -n k8s-ops-prod deployment/k8s-ops-security-agent --tail=10
kubectl logs -n k8s-ops-prod deployment/k8s-ops-deployment-agent --tail=10

# 3. MCP 서버 연결 상태 확인
echo "🔌 Checking MCP Server Connectivity..."
for server in kom-mcp fluentbit-mcp kubernetes-mcp-server kubescape-mcp; do
    if curl -f -s http://${server}-service:50051/health > /dev/null; then
        echo "✅ $server: Healthy"
    else
        echo "❌ $server: Unhealthy"
    fi
done

# 4. 메트릭 서버 상태 확인
echo "📈 Checking Metrics Server..."
if curl -f -s http://k8s-ops-api:8080/metrics > /dev/null; then
    echo "✅ Metrics server: Healthy"
else
    echo "❌ Metrics server: Unhealthy"
fi

# 5. 지난 24시간 에러율 확인
echo "⚠️  Checking Error Rates (Last 24h)..."
kubectl exec -n monitoring prometheus-0 -- \
    promtool query instant 'rate(k8s_ops_queries_total{status="error"}[24h]) / rate(k8s_ops_queries_total[24h]) * 100' 2>/dev/null || echo "Could not fetch error rate"

# 6. 활성 알림 확인
echo "🚨 Checking Active Alerts..."
kubectl exec -n monitoring alertmanager-0 -- \
    amtool alert query --output=json 2>/dev/null | jq '.[] | .labels.alertname' 2>/dev/null || echo "No active alerts or cannot fetch"

echo "=========================================="
echo "✅ Daily health check completed"
echo "Time: $(date)"
```

### 1.2 일일 체크리스트

```yaml
# docs/operations/daily-checklist.md
## 📋 일일 운영 체크리스트

### 🔍 시스템 상태 확인 (소요시간: 15분)
- [ ] 모든 에이전트 Pod 상태 정상 (Running)
- [ ] MCP 서버 연결 상태 확인 (health endpoint 응답)
- [ ] 메트릭 수집 서버 동작 확인
- [ ] 지난 24시간 에러율 < 5% 확인
- [ ] 활성 알림 검토 및 필요시 대응

### 📊 성능 지표 확인 (소요시간: 10분)
- [ ] 평균 응답 시간 < 3초 확인
- [ ] P95 응답 시간 < 10초 확인
- [ ] 시스템 가용성 > 99.9% 확인
- [ ] CPU/메모리 사용률 정상 범위 확인
- [ ] 쿼리 처리량 정상 수준 확인

### 💰 비용 및 최적화 확인 (소요시간: 10분)
- [ ] 일일 비용 사용량 확인
- [ ] 자동 적용된 비용 최적화 검증
- [ ] 새로운 최적화 기회 식별
- [ ] 리소스 사용 이상 징후 확인

### 🔒 보안 점검 (소요시간: 10분)
- [ ] 새로운 보안 취약점 스캔 결과 확인
- [ ] 보안 정책 위반 사항 검토
- [ ] 비정상적인 접근 패턴 확인
- [ ] 보안 관련 알림 대응

### 📝 로그 및 이슈 확인 (소요시간: 15분)
- [ ] 지난 24시간 에러 로그 검토
- [ ] 성능 병목 구간 식별
- [ ] 사용자 피드백 및 이슈 확인
- [ ] 에이전트별 처리 분포 확인

### 총 소요시간: 약 60분
```

### 1.3 자동화된 일일 보고서 생성

```python
# scripts/daily_report_generator.py
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any
import structlog
import json

logger = structlog.get_logger(__name__)

class DailyReportGenerator:
    """일일 운영 리포트 자동 생성기"""
    
    def __init__(self):
        self.report_date = datetime.now().date()
        
    async def generate_daily_report(self) -> Dict[str, Any]:
        """종합 일일 리포트 생성"""
        logger.info("Generating daily report", date=self.report_date)
        
        report = {
            "report_date": self.report_date.isoformat(),
            "generated_at": datetime.now().isoformat(),
            "system_status": await self._get_system_status(),
            "performance_summary": await self._get_performance_summary(),
            "cost_analysis": await self._get_daily_cost_analysis(),
            "security_status": await self._get_security_status(),
            "operational_metrics": await self._get_operational_metrics(),
            "issues_and_alerts": await self._get_issues_and_alerts(),
            "recommendations": await self._get_daily_recommendations()
        }
        
        # 전체 상태 점수 계산
        report["overall_health_score"] = self._calculate_health_score(report)
        
        # 보고서 저장
        await self._save_report(report)
        
        # 알림 발송 (필요시)
        if report["overall_health_score"] < 80:
            await self._send_alert_notification(report)
            
        logger.info(
            "Daily report generated",
            health_score=report["overall_health_score"],
            total_queries=report["operational_metrics"]["total_queries"],
            cost_today=report["cost_analysis"]["total_cost"]
        )
        
        return report
        
    async def _get_system_status(self) -> Dict[str, Any]:
        """시스템 상태 종합"""
        return {
            "agents_status": {
                "master": await self._check_agent_status("master"),
                "ops": await self._check_agent_status("ops"),
                "security": await self._check_agent_status("security"),
                "deployment": await self._check_agent_status("deployment")
            },
            "mcp_servers": await self._check_mcp_servers_status(),
            "infrastructure": await self._check_infrastructure_status(),
            "uptime_percentage": await self._calculate_daily_uptime()
        }
        
    async def _get_performance_summary(self) -> Dict[str, Any]:
        """성능 요약"""
        return {
            "query_metrics": {
                "total_queries": await self._get_daily_query_count(),
                "success_rate": await self._get_daily_success_rate(),
                "avg_response_time": await self._get_avg_response_time(),
                "p95_response_time": await self._get_p95_response_time()
            },
            "agent_performance": await self._get_agent_performance_distribution(),
            "bottlenecks": await self._identify_performance_bottlenecks()
        }
        
    async def _get_daily_cost_analysis(self) -> Dict[str, Any]:
        """일일 비용 분석"""
        return {
            "total_cost": await self._calculate_daily_cost(),
            "cost_breakdown": await self._get_cost_breakdown(),
            "optimization_applied": await self._get_daily_optimizations(),
            "projected_monthly": await self._project_monthly_cost(),
            "vs_budget": await self._compare_with_budget()
        }
        
    async def _get_daily_recommendations(self) -> List[str]:
        """일일 권장사항 생성"""
        recommendations = []
        
        # 성능 기반 권장사항
        performance = await self._get_performance_summary()
        if performance["query_metrics"]["success_rate"] < 95:
            recommendations.append(
                f"쿼리 성공률이 {performance['query_metrics']['success_rate']:.1f}%입니다. "
                "에러 로그를 확인하고 원인을 분석하세요."
            )
            
        if performance["query_metrics"]["avg_response_time"] > 3.0:
            recommendations.append(
                f"평균 응답시간이 {performance['query_metrics']['avg_response_time']:.2f}초입니다. "
                "성능 최적화를 검토하세요."
            )
            
        # 비용 기반 권장사항
        cost_analysis = await self._get_daily_cost_analysis()
        if cost_analysis["vs_budget"]["variance"] > 10:
            recommendations.append(
                "일일 비용이 예산을 10% 이상 초과했습니다. "
                "비용 최적화 방안을 검토하세요."
            )
            
        # 보안 기반 권장사항
        security_status = await self._get_security_status()
        if security_status["critical_vulnerabilities"] > 0:
            recommendations.append(
                f"{security_status['critical_vulnerabilities']}개의 심각한 보안 취약점이 "
                "발견되었습니다. 즉시 대응하세요."
            )
            
        return recommendations
        
    def _calculate_health_score(self, report: Dict[str, Any]) -> float:
        """전체 시스템 건강도 점수 계산 (0-100)"""
        factors = []
        
        # 시스템 가용성 (30%)
        uptime = report["system_status"]["uptime_percentage"]
        factors.append(("uptime", uptime, 0.30))
        
        # 성능 (25%)
        success_rate = report["performance_summary"]["query_metrics"]["success_rate"]
        factors.append(("performance", success_rate, 0.25))
        
        # 응답시간 (20%)
        avg_response = report["performance_summary"]["query_metrics"]["avg_response_time"]
        response_score = max(100 - (avg_response - 3) * 20, 0) if avg_response > 3 else 100
        factors.append(("response_time", response_score, 0.20))
        
        # 보안 상태 (15%)
        critical_vulns = report["security_status"]["critical_vulnerabilities"]
        security_score = max(100 - critical_vulns * 20, 0)
        factors.append(("security", security_score, 0.15))
        
        # 비용 효율성 (10%)
        budget_variance = abs(report["cost_analysis"]["vs_budget"]["variance"])
        cost_score = max(100 - budget_variance * 2, 0)
        factors.append(("cost", cost_score, 0.10))
        
        # 가중 평균 계산
        weighted_score = sum(score * weight for _, score, weight in factors)
        
        return round(weighted_score, 1)
        
    async def _save_report(self, report: Dict[str, Any]):
        """보고서 저장"""
        filename = f"daily_report_{self.report_date.isoformat()}.json"
        filepath = f"/var/log/k8s-ops/reports/{filename}"
        
        try:
            with open(filepath, 'w') as f:
                json.dump(report, f, indent=2, default=str)
                
            logger.info("Daily report saved", filepath=filepath)
            
        except Exception as e:
            logger.error("Failed to save daily report", error=str(e))
```

---

## 2. 주간 운영 절차

### 2.1 주간 시스템 유지보수 (매주 일요일)

```bash
#!/bin/bash
# scripts/weekly-maintenance.sh
# 주간 시스템 유지보수 스크립트

echo "🔧 K8s Intelligent Operations - Weekly Maintenance"
echo "Date: $(date)"
echo "=========================================="

# 1. 시스템 업데이트 확인
echo "📦 Checking for system updates..."
kubectl get pods -n k8s-ops-prod -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.spec.containers[0].image}{"\n"}{end}'

# 2. 로그 로테이션 확인
echo "📋 Checking log rotation..."
du -sh /var/log/k8s-ops/
find /var/log/k8s-ops/ -name "*.log" -mtime +7 -exec ls -la {} \;

# 3. 백업 상태 확인
echo "💾 Checking backup status..."
kubectl get backups -n k8s-ops-prod

# 4. 성능 트렌드 분석
echo "📊 Generating weekly performance report..."
python3 /scripts/weekly_performance_analysis.py

# 5. 보안 스캔 실행
echo "🔒 Running security scan..."
kubectl exec -n k8s-ops-prod deployment/k8s-ops-security-agent -- \
    python -c "from agents.security_agent.scanner import SecurityScanner; scanner = SecurityScanner(); scanner.full_cluster_scan()"

# 6. 데이터베이스 정리
echo "🗃️ Cleaning up old data..."
python3 /scripts/cleanup_old_data.py --days=30

echo "=========================================="
echo "✅ Weekly maintenance completed"
echo "Time: $(date)"
```

### 2.2 주간 체크리스트

```yaml
# docs/operations/weekly-checklist.md
## 📋 주간 운영 체크리스트

### 🔄 시스템 유지보수 (소요시간: 2시간)
- [ ] 에이전트 및 MCP 서버 버전 업데이트 확인
- [ ] 보안 패치 적용 여부 확인
- [ ] 로그 로테이션 상태 점검
- [ ] 백업 상태 검증 및 복구 테스트
- [ ] 데이터베이스 정리 및 최적화

### 📈 성능 분석 및 최적화 (소요시간: 1.5시간)
- [ ] 주간 성능 트렌드 분석 리포트 생성
- [ ] 성능 병목 구간 식별 및 개선 계획 수립
- [ ] 리소스 사용률 분석 및 용량 계획 업데이트
- [ ] SLA 준수율 확인 및 개선 방안 검토
- [ ] 자동 최적화 결과 검증

### 💰 비용 최적화 검토 (소요시간: 1시간)
- [ ] 주간 비용 분석 및 예산 대비 검토
- [ ] 신규 비용 절감 기회 식별
- [ ] 자동 적용된 최적화 효과 측정
- [ ] 클라우드 리소스 사용 패턴 분석
- [ ] 차주 비용 예측 및 계획

### 🔒 보안 검토 (소요시간: 1시간)
- [ ] 전체 클러스터 보안 스캔 실행
- [ ] 새로 발견된 취약점 분석 및 대응 계획
- [ ] 보안 정책 준수 상태 점검
- [ ] 접근 권한 및 인증 시스템 검토
- [ ] 보안 관련 교육 필요성 검토

### 📊 운영 개선 (소요시간: 1시간)
- [ ] 사용자 피드백 수집 및 분석
- [ ] 새로운 자동화 시나리오 식별
- [ ] 에이전트 학습 데이터 품질 검토
- [ ] 문서 업데이트 및 지식 공유
- [ ] 팀 내 베스트 프랙티스 공유

### 📝 보고 및 계획 (소요시간: 30분)
- [ ] 주간 운영 리포트 작성
- [ ] 차주 목표 및 우선순위 설정
- [ ] 필요한 리소스 및 지원 요청
- [ ] 이슈 및 개선사항 추적 상태 업데이트

### 총 소요시간: 약 7시간 (팀 분담 시 3-4시간)
```

### 2.3 주간 성능 분석 스크립트

```python
# scripts/weekly_performance_analysis.py
import asyncio
from datetime import datetime, timedelta
import pandas as pd
import matplotlib.pyplot as plt
import structlog
from typing import Dict, Any, List

logger = structlog.get_logger(__name__)

class WeeklyPerformanceAnalyzer:
    """주간 성능 분석 및 리포트 생성기"""
    
    def __init__(self):
        self.analysis_date = datetime.now()
        self.week_start = self.analysis_date - timedelta(days=7)
        
    async def generate_weekly_analysis(self) -> Dict[str, Any]:
        """주간 성능 분석 리포트 생성"""
        logger.info("Starting weekly performance analysis")
        
        analysis = {
            "period": {
                "start": self.week_start.isoformat(),
                "end": self.analysis_date.isoformat()
            },
            "query_analysis": await self._analyze_query_performance(),
            "system_performance": await self._analyze_system_performance(),
            "cost_analysis": await self._analyze_weekly_costs(),
            "user_satisfaction": await self._analyze_user_satisfaction(),
            "trends": await self._analyze_trends(),
            "predictions": await self._generate_predictions(),
            "recommendations": await self._generate_weekly_recommendations()
        }
        
        # 차트 생성
        await self._generate_performance_charts(analysis)
        
        # 리포트 저장
        await self._save_analysis_report(analysis)
        
        logger.info("Weekly performance analysis completed")
        return analysis
        
    async def _analyze_query_performance(self) -> Dict[str, Any]:
        """쿼리 성능 분석"""
        # 일별 쿼리 통계 수집
        daily_stats = []
        
        for i in range(7):
            day = self.week_start + timedelta(days=i)
            day_stats = await self._get_daily_query_stats(day)
            daily_stats.append(day_stats)
            
        # 주간 집계
        total_queries = sum(day["total"] for day in daily_stats)
        avg_success_rate = sum(day["success_rate"] for day in daily_stats) / 7
        avg_response_time = sum(day["avg_response_time"] for day in daily_stats) / 7
        
        # 에이전트별 분석
        agent_performance = await self._analyze_agent_performance_weekly()
        
        # 쿼리 패턴 분석
        query_patterns = await self._analyze_query_patterns_weekly()
        
        return {
            "total_queries": total_queries,
            "daily_average": total_queries / 7,
            "success_rate": avg_success_rate,
            "avg_response_time": avg_response_time,
            "daily_breakdown": daily_stats,
            "agent_performance": agent_performance,
            "query_patterns": query_patterns,
            "peak_hours": await self._identify_peak_hours(),
            "performance_issues": await self._identify_weekly_issues()
        }
        
    async def _analyze_trends(self) -> Dict[str, Any]:
        """성능 트렌드 분석"""
        # 지난 4주간 데이터 수집
        weeks_data = []
        for i in range(4):
            week_start = self.week_start - timedelta(weeks=i)
            week_end = week_start + timedelta(days=6)
            week_data = await self._get_week_summary(week_start, week_end)
            weeks_data.append(week_data)
            
        # 트렌드 계산
        trends = {
            "query_volume": self._calculate_trend([w["total_queries"] for w in weeks_data]),
            "success_rate": self._calculate_trend([w["success_rate"] for w in weeks_data]),
            "response_time": self._calculate_trend([w["avg_response_time"] for w in weeks_data]),
            "cost": self._calculate_trend([w["total_cost"] for w in weeks_data]),
            "user_satisfaction": self._calculate_trend([w["user_satisfaction"] for w in weeks_data])
        }
        
        return {
            "historical_data": weeks_data,
            "trends": trends,
            "trend_summary": self._summarize_trends(trends)
        }
        
    async def _generate_predictions(self) -> Dict[str, Any]:
        """다음 주 성능 예측"""
        historical_data = await self._get_historical_performance_data(weeks=8)
        
        predictions = {
            "next_week_query_volume": self._predict_query_volume(historical_data),
            "expected_response_time": self._predict_response_time(historical_data),
            "potential_issues": await self._predict_potential_issues(historical_data),
            "resource_requirements": await self._predict_resource_needs(historical_data),
            "cost_projection": self._predict_weekly_cost(historical_data)
        }
        
        return predictions
        
    async def _generate_weekly_recommendations(self) -> List[Dict[str, Any]]:
        """주간 권장사항 생성"""
        recommendations = []
        
        # 성능 분석 기반 권장사항
        query_analysis = await self._analyze_query_performance()
        
        if query_analysis["success_rate"] < 95:
            recommendations.append({
                "category": "performance",
                "priority": "high",
                "title": "Improve query success rate",
                "description": f"Success rate is {query_analysis['success_rate']:.1f}%, below target of 95%",
                "actions": [
                    "분석 에러 로그 패턴",
                    "에이전트 안정성 개선",
                    "MCP 서버 연결 최적화",
                    "재시도 로직 강화"
                ],
                "timeline": "This week"
            })
            
        # 트렌드 기반 권장사항
        trends = await self._analyze_trends()
        
        if trends["trends"]["response_time"] == "increasing":
            recommendations.append({
                "category": "performance",
                "priority": "medium",
                "title": "Address increasing response times",
                "description": "Response time trend is increasing over the past 4 weeks",
                "actions": [
                    "성능 병목 구간 분석",
                    "캐싱 전략 개선",
                    "리소스 스케일링 검토",
                    "쿼리 최적화 적용"
                ],
                "timeline": "Next 2 weeks"
            })
            
        # 비용 기반 권장사항
        cost_analysis = await self._analyze_weekly_costs()
        
        if cost_analysis["week_over_week_change"] > 15:
            recommendations.append({
                "category": "cost",
                "priority": "medium",
                "title": "Review cost increases",
                "description": f"Weekly cost increased by {cost_analysis['week_over_week_change']:.1f}%",
                "actions": [
                    "비용 증가 원인 분석",
                    "리소스 사용률 최적화",
                    "불필요한 리소스 정리",
                    "자동 스케일링 정책 검토"
                ],
                "timeline": "This week"
            })
            
        return recommendations
        
    def _calculate_trend(self, values: List[float]) -> str:
        """트렌드 방향 계산"""
        if len(values) < 2:
            return "stable"
            
        # 선형 회귀를 통한 트렌드 계산
        import numpy as np
        
        x = np.arange(len(values))
        y = np.array(values)
        
        # 기울기 계산
        slope = np.polyfit(x, y, 1)[0]
        
        # 상대적 변화율 계산
        avg_value = np.mean(values)
        if avg_value != 0:
            relative_change = (slope * (len(values) - 1)) / avg_value
            
            if relative_change > 0.1:  # 10% 이상 증가
                return "increasing"
            elif relative_change < -0.1:  # 10% 이상 감소
                return "decreasing"
            else:
                return "stable"
        else:
            return "stable"
            
    async def _generate_performance_charts(self, analysis: Dict[str, Any]):
        """성능 차트 생성"""
        import matplotlib.pyplot as plt
        import seaborn as sns
        
        # 스타일 설정
        plt.style.use('seaborn-v0_8')
        fig, axes = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('Weekly Performance Analysis', fontsize=16)
        
        # 1. 일별 쿼리 볼륨
        daily_data = analysis["query_analysis"]["daily_breakdown"]
        days = [datetime.fromisoformat(day["date"]).strftime("%m/%d") for day in daily_data]
        queries = [day["total"] for day in daily_data]
        
        axes[0, 0].bar(days, queries, color='skyblue')
        axes[0, 0].set_title('Daily Query Volume')
        axes[0, 0].set_ylabel('Number of Queries')
        axes[0, 0].tick_params(axis='x', rotation=45)
        
        # 2. 응답 시간 트렌드
        response_times = [day["avg_response_time"] for day in daily_data]
        axes[0, 1].plot(days, response_times, marker='o', color='orange')
        axes[0, 1].set_title('Response Time Trend')
        axes[0, 1].set_ylabel('Response Time (seconds)')
        axes[0, 1].tick_params(axis='x', rotation=45)
        
        # 3. 성공률 트렌드
        success_rates = [day["success_rate"] for day in daily_data]
        axes[1, 0].plot(days, success_rates, marker='s', color='green')
        axes[1, 0].set_title('Success Rate Trend')
        axes[1, 0].set_ylabel('Success Rate (%)')
        axes[1, 0].set_ylim(90, 100)
        axes[1, 0].tick_params(axis='x', rotation=45)
        
        # 4. 에이전트별 성능 분포
        agent_perf = analysis["query_analysis"]["agent_performance"]
        agents = list(agent_perf.keys())
        avg_times = [agent_perf[agent]["avg_response_time"] for agent in agents]
        
        axes[1, 1].bar(agents, avg_times, color='lightcoral')
        axes[1, 1].set_title('Agent Response Time Distribution')
        axes[1, 1].set_ylabel('Average Response Time (seconds)')
        axes[1, 1].tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        
        # 차트 저장
        chart_filename = f"weekly_performance_{self.analysis_date.strftime('%Y%m%d')}.png"
        plt.savefig(f"/var/log/k8s-ops/reports/charts/{chart_filename}", dpi=300, bbox_inches='tight')
        plt.close()
        
        logger.info("Performance charts generated", filename=chart_filename)
```

---

## 3. 월간 운영 절차

### 3.1 월간 종합 검토 (매월 첫째 주)

```bash
#!/bin/bash
# scripts/monthly-review.sh
# 월간 종합 시스템 검토

echo "📊 K8s Intelligent Operations - Monthly Review"
echo "Date: $(date)"
echo "Month: $(date +%Y-%m)"
echo "=========================================="

# 1. 월간 성능 리포트 생성
echo "📈 Generating monthly performance report..."
python3 /scripts/monthly_performance_report.py

# 2. 보안 감사 실행
echo "🔒 Running monthly security audit..."
python3 /scripts/security_audit.py --comprehensive

# 3. 재해 복구 테스트
echo "💾 Testing disaster recovery procedures..."
python3 /scripts/dr_test.py --dry-run

# 4. 성능 벤치마크 실행
echo "⚡ Running performance benchmarks..."
python3 /scripts/performance_benchmark.py

# 5. ROI 분석 리포트 생성
echo "💰 Generating ROI analysis..."
python3 /scripts/roi_analysis.py --monthly

# 6. 시스템 최적화 권장사항 생성
echo "🎯 Generating optimization recommendations..."
python3 /scripts/optimization_recommendations.py

echo "=========================================="
echo "✅ Monthly review completed"
echo "Time: $(date)"
```

### 3.2 월간 체크리스트

```yaml
# docs/operations/monthly-checklist.md
## 📋 월간 운영 체크리스트

### 🔍 전체 시스템 검토 (소요시간: 4시간)
- [ ] 아키텍처 검토 및 개선점 도출
- [ ] 전체 시스템 성능 벤치마크 실행
- [ ] 용량 계획 업데이트 및 확장성 검토
- [ ] 기술 부채 평가 및 해결 계획 수립
- [ ] 모니터링 및 알림 시스템 효과성 검토

### 🔒 종합 보안 감사 (소요시간: 3시간)
- [ ] 전체 클러스터 보안 감사 실행
- [ ] 보안 정책 및 절차 검토
- [ ] 접근 권한 및 인증 시스템 전면 점검
- [ ] 보안 사고 대응 절차 테스트
- [ ] 규정 준수 상태 확인 및 인증 갱신

### 🚨 재해 복구 테스트 (소요시간: 2시간)
- [ ] 백업 시스템 전체 테스트
- [ ] 재해 복구 절차 실행 테스트
- [ ] RTO/RPO 목표 달성 여부 확인
- [ ] 복구 문서 업데이트
- [ ] 팀 재해 대응 훈련 실시

### 📊 성과 분석 및 ROI 측정 (소요시간: 3시간)
- [ ] 월간 종합 성과 리포트 작성
- [ ] ROI 상세 분석 및 측정
- [ ] 비용 효율성 종합 평가
- [ ] 자동화 효과 측정 및 분석
- [ ] 사용자 만족도 조사 실시

### 🎯 전략적 계획 수립 (소요시간: 2시간)
- [ ] 다음 분기 목표 및 KPI 설정
- [ ] 신규 기능 우선순위 결정
- [ ] 리소스 할당 및 예산 계획 수립
- [ ] 기술 로드맵 업데이트
- [ ] 팀 역량 개발 계획 수립

### 📚 지식 관리 및 문서화 (소요시간: 2시간)
- [ ] 운영 문서 전면 검토 및 업데이트
- [ ] 베스트 프랙티스 문서화
- [ ] 교육 자료 업데이트
- [ ] 지식 공유 세션 계획
- [ ] 외부 커뮤니티 참여 및 기여

### 🔄 프로세스 개선 (소요시간: 2시간)
- [ ] 운영 프로세스 효율성 평가
- [ ] 자동화 기회 추가 식별
- [ ] 팀 협업 프로세스 개선
- [ ] 고객 지원 프로세스 최적화
- [ ] 피드백 수집 및 개선 방안 수립

### 총 소요시간: 약 18시간 (팀 분담 시 8-10시간)
```

### 3.3 월간 ROI 분석 스크립트

```python
# scripts/monthly_roi_analysis.py
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List
import pandas as pd
import numpy as np
import structlog

logger = structlog.get_logger(__name__)

class MonthlyROIAnalyzer:
    """월간 ROI 및 비즈니스 가치 분석기"""
    
    def __init__(self):
        self.analysis_date = datetime.now()
        self.month_start = self.analysis_date.replace(day=1)
        
    async def generate_monthly_roi_report(self) -> Dict[str, Any]:
        """월간 ROI 종합 리포트 생성"""
        logger.info("Starting monthly ROI analysis")
        
        report = {
            "period": {
                "month": self.analysis_date.strftime("%Y-%m"),
                "start": self.month_start.isoformat(),
                "end": self.analysis_date.isoformat()
            },
            "financial_metrics": await self._analyze_financial_metrics(),
            "operational_efficiency": await self._analyze_operational_efficiency(),
            "automation_impact": await self._analyze_automation_impact(),
            "cost_optimization": await self._analyze_cost_optimization(),
            "business_value": await self._calculate_business_value(),
            "roi_summary": await self._calculate_roi_summary(),
            "comparative_analysis": await self._perform_comparative_analysis(),
            "strategic_recommendations": await self._generate_strategic_recommendations()
        }
        
        # 종합 평가 점수
        report["overall_score"] = self._calculate_overall_score(report)
        
        # 리포트 저장 및 공유
        await self._save_and_distribute_report(report)
        
        logger.info(
            "Monthly ROI analysis completed",
            overall_score=report["overall_score"],
            total_savings=report["cost_optimization"]["total_savings"],
            roi_percentage=report["roi_summary"]["roi_percentage"]
        )
        
        return report
        
    async def _analyze_financial_metrics(self) -> Dict[str, Any]:
        """재무 지표 분석"""
        # 월간 운영 비용 계산
        total_costs = await self._calculate_monthly_costs()
        
        # 비용 절감 효과
        cost_savings = await self._calculate_monthly_cost_savings()
        
        # 수익 기여도
        revenue_impact = await self._calculate_revenue_impact()
        
        return {
            "total_operating_costs": total_costs,
            "cost_breakdown": await self._get_cost_breakdown(),
            "cost_savings": cost_savings,
            "revenue_impact": revenue_impact,
            "net_benefit": cost_savings + revenue_impact - total_costs,
            "cost_trends": await self._analyze_cost_trends(),
            "budget_performance": await self._analyze_budget_performance()
        }
        
    async def _analyze_automation_impact(self) -> Dict[str, Any]:
        """자동화 효과 분석"""
        # 자동화된 작업 수 및 시간 절약
        automation_stats = await self._get_automation_statistics()
        
        # 인적 비용 절약 계산
        labor_cost_savings = automation_stats["hours_saved"] * 50  # $50/hour 가정
        
        # 에러 감소 효과
        error_reduction = await self._calculate_error_reduction_impact()
        
        return {
            "automated_tasks": automation_stats["total_tasks"],
            "automation_rate": automation_stats["automation_percentage"],
            "hours_saved": automation_stats["hours_saved"],
            "labor_cost_savings": labor_cost_savings,
            "error_reduction": error_reduction,
            "quality_improvement": await self._measure_quality_improvement(),
            "scalability_benefit": await self._calculate_scalability_benefit()
        }
        
    async def _calculate_business_value(self) -> Dict[str, Any]:
        """비즈니스 가치 계산"""
        # 정량적 가치
        quantitative_value = {
            "cost_reduction": await self._get_total_cost_reduction(),
            "productivity_gain": await self._calculate_productivity_gain(),
            "risk_mitigation": await self._calculate_risk_mitigation_value(),
            "scalability_value": await self._calculate_scalability_value()
        }
        
        # 정성적 가치
        qualitative_value = {
            "user_satisfaction_improvement": await self._measure_satisfaction_improvement(),
            "operational_agility": await self._measure_operational_agility(),
            "knowledge_accumulation": await self._measure_knowledge_value(),
            "competitive_advantage": await self._assess_competitive_advantage()
        }
        
        total_quantitative = sum(quantitative_value.values())
        
        return {
            "quantitative_value": quantitative_value,
            "total_quantitative": total_quantitative,
            "qualitative_value": qualitative_value,
            "strategic_value": await self._assess_strategic_value(),
            "future_value_potential": await self._estimate_future_value()
        }
        
    async def _generate_strategic_recommendations(self) -> List[Dict[str, Any]]:
        """전략적 권장사항 생성"""
        recommendations = []
        
        # ROI 기반 권장사항
        roi_summary = await self._calculate_roi_summary()
        
        if roi_summary["roi_percentage"] > 300:  # 300% 이상 ROI
            recommendations.append({
                "category": "expansion",
                "priority": "high",
                "title": "Scale system deployment",
                "description": f"ROI of {roi_summary['roi_percentage']:.1f}% indicates high value - consider expanding to more clusters",
                "business_impact": "high",
                "timeline": "Next quarter",
                "investment_required": 100000,
                "expected_return": 400000
            })
            
        # 자동화 확장 권장사항
        automation_impact = await self._analyze_automation_impact()
        
        if automation_impact["automation_rate"] < 70:
            recommendations.append({
                "category": "automation",
                "priority": "medium",
                "title": "Increase automation coverage",
                "description": f"Current automation rate is {automation_impact['automation_rate']:.1f}% - expand to more operational scenarios",
                "business_impact": "medium",
                "timeline": "Next 2 months",
                "investment_required": 50000,
                "expected_return": 120000
            })
            
        # 비용 최적화 권장사항
        cost_optimization = await self._analyze_cost_optimization()
        
        if cost_optimization["optimization_potential"] > 15:  # 15% 이상 추가 최적화 가능
            recommendations.append({
                "category": "cost_optimization",
                "priority": "high",
                "title": "Implement advanced cost optimization",
                "description": f"Additional {cost_optimization['optimization_potential']:.1f}% cost reduction possible",
                "business_impact": "high",
                "timeline": "Next month",
                "investment_required": 25000,
                "expected_return": 150000
            })
            
        return recommendations
        
    def _calculate_overall_score(self, report: Dict[str, Any]) -> float:
        """종합 평가 점수 계산 (0-100)"""
        factors = []
        
        # ROI 점수 (30%)
        roi_percentage = report["roi_summary"]["roi_percentage"]
        roi_score = min(roi_percentage / 200 * 100, 100)  # 200% ROI를 기준으로 정규화
        factors.append(("roi", roi_score, 0.30))
        
        # 비용 절감 점수 (25%)
        cost_savings = report["cost_optimization"]["total_savings"]
        target_savings = 25000  # 월간 목표 절감액
        cost_score = min(cost_savings / target_savings * 100, 100)
        factors.append(("cost_savings", cost_score, 0.25))
        
        # 자동화 효과 점수 (20%)
        automation_rate = report["automation_impact"]["automation_rate"]
        auto_score = min(automation_rate / 80 * 100, 100)  # 80% 자동화율 목표
        factors.append(("automation", auto_score, 0.20))
        
        # 운영 효율성 점수 (15%)
        efficiency = report["operational_efficiency"]["efficiency_score"]
        factors.append(("efficiency", efficiency, 0.15))
        
        # 비즈니스 가치 점수 (10%)
        business_value = report["business_value"]["total_quantitative"]
        value_score = min(business_value / 100000 * 100, 100)  # $100K 기준
        factors.append(("business_value", value_score, 0.10))
        
        # 가중 평균 계산
        weighted_score = sum(score * weight for _, score, weight in factors)
        
        return round(weighted_score, 1)
```

---

## 4. 긴급 상황 대응 절차

### 4.1 장애 대응 프로세스

```yaml
# docs/operations/incident-response.md
## 🚨 긴급 상황 대응 절차

### Severity 1 (Critical - 15분 내 대응)
- 시스템 전체 다운
- 데이터 손실 위험
- 보안 침해 의심

#### 즉시 행동:
1. [ ] 온콜 팀 즉시 호출
2. [ ] 사고 대응 채널 생성 (#incident-YYYYMMDD-HHMM)
3. [ ] 시스템 상태 확인 및 로그 수집
4. [ ] 필요시 서비스 격리 또는 중단
5. [ ] 고객 통보 준비

### Severity 2 (High - 30분 내 대응)
- 핵심 기능 부분 장애
- 성능 심각한 저하
- MCP 서버 다중 장애

#### 대응 절차:
1. [ ] 담당 팀 통보
2. [ ] 문제 범위 및 영향도 파악
3. [ ] 임시 해결책 적용
4. [ ] 근본 원인 분석 시작
5. [ ] 진행 상황 주기적 업데이트

### Severity 3 (Medium - 2시간 내 대응)
- 단일 에이전트 장애
- 경미한 성능 저하
- 비핵심 기능 문제

#### 대응 절차:
1. [ ] 이슈 티켓 생성
2. [ ] 담당자 할당
3. [ ] 해결 계획 수립
4. [ ] 정기 업데이트
5. [ ] 해결 후 검증
```

### 4.2 자동 복구 시스템

```python
# scripts/auto_recovery.py
import asyncio
from datetime import datetime
from typing import Dict, Any, List
import structlog

logger = structlog.get_logger(__name__)

class AutoRecoverySystem:
    """자동 장애 복구 시스템"""
    
    def __init__(self):
        self.recovery_actions = {
            "pod_crashloop": self._recover_crashloop_pod,
            "mcp_server_down": self._recover_mcp_server,
            "high_memory_usage": self._recover_memory_issue,
            "high_error_rate": self._recover_error_rate,
            "slow_response": self._recover_slow_response
        }
        
    async def monitor_and_recover(self):
        """지속적 모니터링 및 자동 복구"""
        logger.info("Starting auto-recovery monitoring")
        
        while True:
            try:
                # 시스템 상태 확인
                issues = await self._detect_issues()
                
                # 발견된 이슈 처리
                for issue in issues:
                    await self._handle_issue(issue)
                    
                # 5분마다 확인
                await asyncio.sleep(300)
                
            except Exception as e:
                logger.error("Auto-recovery monitoring error", error=str(e))
                await asyncio.sleep(60)  # 에러 시 1분 후 재시도
                
    async def _detect_issues(self) -> List[Dict[str, Any]]:
        """시스템 이슈 감지"""
        issues = []
        
        # Pod 상태 확인
        pod_issues = await self._check_pod_health()
        issues.extend(pod_issues)
        
        # MCP 서버 상태 확인
        mcp_issues = await self._check_mcp_servers()
        issues.extend(mcp_issues)
        
        # 성능 지표 확인
        performance_issues = await self._check_performance_metrics()
        issues.extend(performance_issues)
        
        # 리소스 사용률 확인
        resource_issues = await self._check_resource_usage()
        issues.extend(resource_issues)
        
        return issues
        
    async def _handle_issue(self, issue: Dict[str, Any]):
        """개별 이슈 처리"""
        issue_type = issue["type"]
        
        if issue_type in self.recovery_actions:
            logger.info("Attempting auto-recovery", issue_type=issue_type, details=issue)
            
            try:
                success = await self.recovery_actions[issue_type](issue)
                
                if success:
                    logger.info("Auto-recovery successful", issue_type=issue_type)
                    await self._log_recovery_action(issue, "success")
                else:
                    logger.warning("Auto-recovery failed", issue_type=issue_type)
                    await self._escalate_issue(issue)
                    
            except Exception as e:
                logger.error("Auto-recovery error", issue_type=issue_type, error=str(e))
                await self._escalate_issue(issue)
        else:
            logger.info("No auto-recovery available", issue_type=issue_type)
            await self._escalate_issue(issue)
            
    async def _recover_crashloop_pod(self, issue: Dict[str, Any]) -> bool:
        """CrashLoop 상태 Pod 복구"""
        pod_name = issue["pod_name"]
        namespace = issue["namespace"]
        
        logger.info("Recovering crashloop pod", pod=pod_name, namespace=namespace)
        
        # 1. Pod 로그 수집
        logs = await self._get_pod_logs(pod_name, namespace)
        
        # 2. 일반적인 문제 패턴 확인 및 해결
        if "OutOfMemory" in logs:
            # 메모리 제한 증가
            success = await self._increase_memory_limit(pod_name, namespace)
            if success:
                return True
                
        if "connection refused" in logs.lower():
            # 의존성 서비스 상태 확인 및 복구
            success = await self._recover_dependencies(pod_name, namespace)
            if success:
                return True
                
        # 3. Pod 재시작
        success = await self._restart_pod(pod_name, namespace)
        return success
        
    async def _recover_mcp_server(self, issue: Dict[str, Any]) -> bool:
        """MCP 서버 복구"""
        server_name = issue["server_name"]
        
        logger.info("Recovering MCP server", server=server_name)
        
        # 1. 서비스 재시작
        success = await self._restart_service(f"{server_name}-service")
        
        if success:
            # 2. 연결 테스트
            await asyncio.sleep(30)  # 서비스 시작 대기
            healthy = await self._test_mcp_connection(server_name)
            return healthy
            
        return False
        
    async def _escalate_issue(self, issue: Dict[str, Any]):
        """이슈 에스컬레이션"""
        severity = issue.get("severity", "medium")
        
        # Slack 알림 발송
        await self._send_slack_alert({
            "type": "auto_recovery_failed",
            "issue": issue,
            "timestamp": datetime.now().isoformat(),
            "action_required": True
        })
        
        # 심각한 이슈인 경우 온콜 팀 호출
        if severity == "critical":
            await self._trigger_oncall_alert(issue)
            
        logger.warning("Issue escalated", issue=issue, severity=severity)
```

---

## 5. 문서 및 지식 관리

### 5.1 운영 문서 체계

```yaml
# docs/operations/documentation-structure.md
## 📚 운영 문서 체계

### 일일 운영 문서
- daily-checklist.md - 일일 체크리스트
- daily-procedures/ - 상세 일일 절차
- troubleshooting-guide.md - 일반적 문제 해결 가이드

### 주간/월간 운영 문서  
- weekly-maintenance.md - 주간 유지보수 절차
- monthly-review.md - 월간 검토 절차
- performance-analysis/ - 성능 분석 템플릿

### 긴급 대응 문서
- incident-response.md - 사고 대응 절차
- emergency-contacts.md - 긴급 연락처
- recovery-procedures/ - 복구 절차 모음

### 시스템 문서
- architecture-overview.md - 시스템 아키텍처
- configuration-guide.md - 설정 가이드
- api-documentation/ - API 문서

### 프로세스 문서
- change-management.md - 변경 관리 절차
- deployment-process.md - 배포 프로세스
- monitoring-setup.md - 모니터링 설정 가이드
```

### 5.2 지식 공유 및 교육

```python
# scripts/knowledge_manager.py
class KnowledgeManager:
    """운영 지식 관리 시스템"""
    
    async def generate_weekly_lessons_learned(self):
        """주간 교훈 사항 정리"""
        lessons = {
            "incidents": await self._analyze_weekly_incidents(),
            "optimizations": await self._collect_optimization_insights(),
            "user_feedback": await self._process_user_feedback(),
            "best_practices": await self._identify_best_practices()
        }
        
        # 문서 생성 및 공유
        await self._create_lessons_learned_document(lessons)
        
    async def update_troubleshooting_guide(self):
        """문제 해결 가이드 자동 업데이트"""
        # 최근 해결된 이슈들 분석
        recent_issues = await self._get_recent_resolved_issues()
        
        # 새로운 패턴 식별
        new_patterns = await self._identify_new_issue_patterns(recent_issues)
        
        # 가이드 업데이트
        for pattern in new_patterns:
            await self._add_to_troubleshooting_guide(pattern)
```

---

## 다음 단계

운영 절차 문서화를 완료했습니다. 이제 비즈니스 가치와 확장 계획을 검토해보세요.

**[아키텍처 폴더로 돌아가기 ←](../architecture/01-system-overview.md)**  
**[비즈니스 분석으로 이동하기 →](../business/01-roi-analysis.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: 운영 팀, SRE, 시스템 관리자
- **필수 배경 지식**: Kubernetes 운영, 모니터링 시스템, 장애 대응
- **예상 읽기 시간**: 30분