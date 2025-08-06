# K8s 지능형 운영 시스템 - 운영 에이전트

> **K8s 지능형 운영 시스템** - 운영 에이전트 구현  
> 성능 분석, 비용 최적화, 스케일링을 담당하는 전문 에이전트

## 📖 문서 네비게이션

**에이전트 시스템**
- [마스터 오케스트레이터](01-master-orchestrator.md)
- **[운영 에이전트](02-ops-agent.md)** ← 현재 문서
- [보안 에이전트](03-security-agent.md)
- [배포 에이전트](04-deployment-agent.md)
- [에이전트 통신](05-agent-communication.md)

---

## 3. 운영 에이전트 (Operations Agent)

### 3.1 운영 에이전트 개요

운영 에이전트는 쿠버네티스 클러스터의 일상적인 운영 작업을 담당하는 전문 에이전트입니다. 성능 분석, 비용 최적화, 리소스 스케일링, 로그 분석 등 운영팀이 수행하는 핵심 업무를 자동화합니다.

#### **핵심 역할**
- **성능 모니터링**: CPU, 메모리, 네트워크 사용률 분석
- **비용 최적화**: 리소스 효율성 분석 및 절약 방안 제시
- **스케일링 관리**: HPA/VPA 설정 및 스케일링 권장사항
- **로그 분석**: 에러 패턴 탐지 및 성능 지표 추출 (v2.1)
- **이상 징후 탐지**: 비정상적인 리소스 사용 패턴 식별

### 3.2 아키텍처 설계

#### **클래스 구조**

```python
# agents/ops_agent/src/agent.py
from strands_agents import Agent, AgentConfig
from typing import Dict, Any, List, Optional
import asyncio
from datetime import datetime, timedelta

class OpsAgent(Agent):
    """운영 에이전트 메인 클래스"""
    
    def __init__(self, config: AgentConfig):
        super().__init__(config)
        
        # MCP 클라이언트들
        self.mcp_clients = {
            "kom": None,  # Kubernetes Operations Management
            "prometheus": None,  # 메트릭 수집
            "fluentbit": None,  # 로그 분석 (v2.1)
            "kubernetes": None  # kubernetes-mcp-server 통합
        }
        
        # 전문 모듈들
        self.performance_analyzer = PerformanceAnalyzer(self.mcp_clients)
        self.cost_optimizer = CostOptimizer(self.mcp_clients)
        self.scaler = AutoScaler(self.mcp_clients)
        self.log_analyzer = LogAnalyzer(self.mcp_clients)  # v2.1
        
        self._init_mcp_clients()
        
    async def process(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """메인 쿼리 처리 메서드"""
        task_type = context.get("task_type", "general")
        
        self.logger.info("Processing ops query",
                        task_type=task_type,
                        query=query[:100])
        
        try:
            # 작업 유형에 따른 처리 분기
            if task_type == "performance":
                return await self._handle_performance_query(query, context)
            elif task_type == "cost":
                return await self._handle_cost_query(query, context)
            elif task_type == "scaling":
                return await self._handle_scaling_query(query, context)
            elif task_type == "troubleshooting":
                return await self._handle_troubleshooting_query(query, context)
            else:
                return await self._handle_general_query(query, context)
                
        except Exception as e:
            self.logger.error("Ops agent processing failed", error=str(e))
            return {
                "status": "error",
                "error": str(e),
                "agent": "OpsAgent"
            }
    
    async def _handle_performance_query(self, query: str, context: Dict) -> Dict[str, Any]:
        """성능 관련 쿼리 처리"""
        namespace = context.get("namespace", "default")
        time_range = context.get("time_range", "1h")
        
        # 병렬로 여러 분석 수행
        tasks = [
            self.performance_analyzer.analyze_resource_usage(namespace),
            self.performance_analyzer.detect_anomalies(time_range),
            self.log_analyzer.analyze_performance_logs(namespace, time_range)  # v2.1
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 결과 통합
        resource_analysis = results[0] if not isinstance(results[0], Exception) else {}
        anomalies = results[1] if not isinstance(results[1], Exception) else {}
        log_analysis = results[2] if not isinstance(results[2], Exception) else {}  # v2.1
        
        return self._synthesize_performance_results(resource_analysis, anomalies, log_analysis)
    
    async def _handle_cost_query(self, query: str, context: Dict) -> Dict[str, Any]:
        """비용 최적화 쿼리 처리"""
        optimization_level = context.get("recommendation_level", "moderate")
        
        # 비용 분석
        cost_analysis = await self.cost_optimizer.calculate_cost_optimization()
        
        # 최적화 권장사항
        recommendations = await self.cost_optimizer.generate_recommendations(optimization_level)
        
        return {
            "status": "success",
            "summary": "비용 최적화 분석 완료",
            "data": cost_analysis,
            "recommendations": recommendations,
            "actions": self._generate_cost_actions(recommendations)
        }
    
    async def _handle_scaling_query(self, query: str, context: Dict) -> Dict[str, Any]:
        """스케일링 관련 쿼리 처리"""
        deployment = context.get("resource_name")
        namespace = context.get("namespace", "default")
        
        # 스케일링 분석
        scaling_analysis = await self.scaler.recommend_scaling(deployment, namespace)
        
        return {
            "status": "success",
            "summary": "스케일링 분석 완료",
            "data": scaling_analysis,
            "recommendations": scaling_analysis.get("recommendations", []),
            "actions": scaling_analysis.get("actions", [])
        }
```

### 3.3 성능 분석 모듈

#### **PerformanceAnalyzer 구현**

```python
# agents/ops_agent/src/performance.py
from typing import Dict, Any, List
import asyncio
from datetime import datetime, timedelta

class PerformanceAnalyzer:
    """성능 분석 전문 모듈"""
    
    def __init__(self, mcp_clients: Dict[str, Any]):
        self.mcp_clients = mcp_clients
        self.thresholds = {
            "cpu_warning": 70,
            "cpu_critical": 85,
            "memory_warning": 75,
            "memory_critical": 90,
            "network_warning": 80,
            "disk_warning": 80
        }
    
    async def analyze_resource_usage(self, namespace: str = None) -> Dict[str, Any]:
        """리소스 사용률 분석"""
        try:
            # KOM SDK를 통한 Pod 정보 수집
            pod_data = await self.mcp_clients["kom"].call_tool(
                "get_pods",
                {"namespace": namespace, "include_metrics": True}
            )
            
            # Prometheus를 통한 상세 메트릭 수집
            metrics_data = await self._collect_detailed_metrics(namespace)
            
            # 분석 수행
            analysis_result = self._analyze_resource_data(pod_data, metrics_data)
            
            return {
                "status": "success",
                "data": analysis_result,
                "metrics": {
                    "total_pods": len(pod_data.get("data", [])),
                    "avg_cpu_usage": analysis_result.get("avg_cpu_usage", 0),
                    "avg_memory_usage": analysis_result.get("avg_memory_usage", 0),
                    "high_usage_pods": len(analysis_result.get("high_usage_pods", [])),
                    "timestamp": datetime.now().isoformat()
                }
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": f"Performance analysis failed: {str(e)}"
            }
    
    async def _collect_detailed_metrics(self, namespace: str) -> Dict[str, Any]:
        """Prometheus를 통한 상세 메트릭 수집"""
        queries = []
        
        # CPU 사용률 쿼리
        if namespace:
            cpu_query = f'avg by (pod) (rate(container_cpu_usage_seconds_total{{namespace="{namespace}"}}[5m]) * 100)'
            memory_query = f'avg by (pod) (container_memory_usage_bytes{{namespace="{namespace}"}} / container_spec_memory_limit_bytes * 100)'
        else:
            cpu_query = 'avg by (pod) (rate(container_cpu_usage_seconds_total[5m]) * 100)'
            memory_query = 'avg by (pod) (container_memory_usage_bytes / container_spec_memory_limit_bytes * 100)'
        
        queries = [
            ("cpu_usage", cpu_query),
            ("memory_usage", memory_query),
            ("network_io", 'rate(container_network_transmit_bytes_total[5m])'),
            ("disk_io", 'rate(container_fs_writes_bytes_total[5m])')
        ]
        
        metrics = {}
        for metric_name, query in queries:
            try:
                result = await self.mcp_clients["prometheus"].call_tool(
                    "query",
                    {"query": query}
                )
                metrics[metric_name] = result.get("data", {})
            except Exception as e:
                self.logger.warning(f"Failed to collect {metric_name} metrics", error=str(e))
                metrics[metric_name] = {}
        
        return metrics
    
    def _analyze_resource_data(self, pod_data: Dict, metrics_data: Dict) -> Dict[str, Any]:
        """리소스 데이터 분석"""
        pods = pod_data.get("data", [])
        cpu_metrics = metrics_data.get("cpu_usage", {}).get("result", [])
        memory_metrics = metrics_data.get("memory_usage", {}).get("result", [])
        
        analysis = {
            "total_pods": len(pods),
            "high_usage_pods": [],
            "low_usage_pods": [],
            "recommendations": [],
            "avg_cpu_usage": 0,
            "avg_memory_usage": 0,
            "resource_distribution": {}
        }
        
        # CPU/메모리 사용률 분석
        cpu_values = []
        memory_values = []
        
        for pod in pods:
            pod_name = pod.get("name", "")
            pod_cpu = self._get_pod_metric_value(cpu_metrics, pod_name)
            pod_memory = self._get_pod_metric_value(memory_metrics, pod_name)
            
            if pod_cpu is not None:
                cpu_values.append(pod_cpu)
            if pod_memory is not None:
                memory_values.append(pod_memory)
            
            # 높은 사용률 Pod 식별
            if (pod_cpu and pod_cpu > self.thresholds["cpu_warning"]) or \
               (pod_memory and pod_memory > self.thresholds["memory_warning"]):
                analysis["high_usage_pods"].append({
                    "name": pod_name,
                    "namespace": pod.get("namespace", ""),
                    "cpu_usage": pod_cpu,
                    "memory_usage": pod_memory,
                    "severity": self._calculate_severity(pod_cpu, pod_memory)
                })
            
            # 낮은 사용률 Pod 식별 (비용 최적화 대상)
            if (pod_cpu and pod_cpu < 10) and (pod_memory and pod_memory < 20):
                analysis["low_usage_pods"].append({
                    "name": pod_name,
                    "namespace": pod.get("namespace", ""),
                    "cpu_usage": pod_cpu,
                    "memory_usage": pod_memory
                })
        
        # 평균 계산
        if cpu_values:
            analysis["avg_cpu_usage"] = sum(cpu_values) / len(cpu_values)
        if memory_values:
            analysis["avg_memory_usage"] = sum(memory_values) / len(memory_values)
        
        # 권장사항 생성
        analysis["recommendations"] = self._generate_performance_recommendations(analysis)
        
        return analysis
    
    def _get_pod_metric_value(self, metrics: List[Dict], pod_name: str) -> Optional[float]:
        """특정 Pod의 메트릭 값 추출"""
        for metric in metrics:
            if metric.get("metric", {}).get("pod") == pod_name:
                values = metric.get("values", metric.get("value", []))
                if values and len(values) >= 2:
                    return float(values[1])
        return None
    
    def _calculate_severity(self, cpu: float, memory: float) -> str:
        """심각도 계산"""
        if (cpu and cpu > self.thresholds["cpu_critical"]) or \
           (memory and memory > self.thresholds["memory_critical"]):
            return "critical"
        elif (cpu and cpu > self.thresholds["cpu_warning"]) or \
             (memory and memory > self.thresholds["memory_warning"]):
            return "warning"
        else:
            return "info"
    
    async def detect_anomalies(self, time_range: str = "24h") -> Dict[str, Any]:
        """이상 징후 탐지"""
        try:
            # 시간 범위별 메트릭 수집
            anomaly_queries = [
                ("cpu_spikes", f'increase(container_cpu_usage_seconds_total[{time_range}]) > 3600'),
                ("memory_pressure", f'avg_over_time(container_memory_usage_bytes[{time_range}]) > 0.9 * container_spec_memory_limit_bytes'),
                ("pod_restarts", f'increase(kube_pod_container_status_restarts_total[{time_range}]) > 3'),
                ("node_pressure", f'kube_node_status_condition{{condition="MemoryPressure", status="true"}}')
            ]
            
            anomalies = {}
            for anomaly_type, query in anomaly_queries:
                try:
                    result = await self.mcp_clients["prometheus"].call_tool(
                        "query",
                        {"query": query}
                    )
                    anomalies[anomaly_type] = result.get("data", {}).get("result", [])
                except Exception as e:
                    self.logger.warning(f"Anomaly detection failed for {anomaly_type}", error=str(e))
                    anomalies[anomaly_type] = []
            
            # 이상 징후 분석
            analyzed_anomalies = self._analyze_anomalies(anomalies)
            
            return {
                "status": "success",
                "anomalies": analyzed_anomalies,
                "recommendations": self._generate_anomaly_recommendations(analyzed_anomalies)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": f"Anomaly detection failed: {str(e)}"
            }
    
    def _analyze_anomalies(self, raw_anomalies: Dict[str, List]) -> List[Dict[str, Any]]:
        """이상 징후 분석"""
        analyzed = []
        
        for anomaly_type, data in raw_anomalies.items():
            if data:  # 데이터가 있으면 이상 징후 존재
                for item in data:
                    analyzed.append({
                        "type": anomaly_type,
                        "resource": item.get("metric", {}),
                        "value": item.get("value", [None, None])[1],
                        "severity": self._determine_anomaly_severity(anomaly_type),
                        "description": self._get_anomaly_description(anomaly_type)
                    })
        
        return analyzed
    
    def _determine_anomaly_severity(self, anomaly_type: str) -> str:
        """이상 징후 심각도 결정"""
        severity_map = {
            "cpu_spikes": "high",
            "memory_pressure": "critical",
            "pod_restarts": "high",
            "node_pressure": "critical"
        }
        return severity_map.get(anomaly_type, "medium")
    
    def _get_anomaly_description(self, anomaly_type: str) -> str:
        """이상 징후 설명"""
        descriptions = {
            "cpu_spikes": "CPU 사용률이 급격히 증가했습니다",
            "memory_pressure": "메모리 압박 상황이 발생했습니다",
            "pod_restarts": "Pod가 빈번하게 재시작되고 있습니다",
            "node_pressure": "노드에 리소스 압박이 발생했습니다"
        }
        return descriptions.get(anomaly_type, "알 수 없는 이상 징후입니다")
```

### 3.4 비용 최적화 모듈

#### **CostOptimizer 구현**

```python
# agents/ops_agent/src/cost_optimizer.py
from typing import Dict, Any, List
from datetime import datetime, timedelta

class CostOptimizer:
    """비용 최적화 전문 모듈"""
    
    def __init__(self, mcp_clients: Dict[str, Any]):
        self.mcp_clients = mcp_clients
        
        # AWS 인스턴스 비용 (예시, 실제로는 외부 API 사용)
        self.instance_costs = {
            "t3.micro": 0.0104,   # per hour
            "t3.small": 0.0208,
            "t3.medium": 0.0416,
            "t3.large": 0.0832,
            "m5.large": 0.096,
            "m5.xlarge": 0.192,
            "m5.2xlarge": 0.384
        }
    
    async def calculate_cost_optimization(self) -> Dict[str, Any]:
        """비용 최적화 분석"""
        try:
            # 노드 정보 수집
            nodes_data = await self._collect_node_information()
            
            # 리소스 사용률 수집
            utilization_data = await self._collect_utilization_data()
            
            # 비용 분석
            cost_analysis = self._analyze_costs(nodes_data, utilization_data)
            
            return {
                "status": "success",
                "current_monthly_cost": cost_analysis["current_monthly_cost"],
                "potential_savings": cost_analysis["potential_savings"],
                "savings_percentage": f"{cost_analysis['savings_percentage']:.1f}%",
                "optimization_opportunities": cost_analysis["opportunities"],
                "detailed_analysis": cost_analysis["details"]
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": f"Cost analysis failed: {str(e)}"
            }
    
    async def _collect_node_information(self) -> List[Dict[str, Any]]:
        """노드 정보 수집"""
        try:
            result = await self.mcp_clients["kom"].call_tool(
                "get_nodes",
                {"include_capacity": True}
            )
            return result.get("data", [])
        except Exception as e:
            self.logger.error("Failed to collect node information", error=str(e))
            return []
    
    async def _collect_utilization_data(self) -> Dict[str, Any]:
        """리소스 사용률 데이터 수집"""
        utilization_queries = [
            ("node_cpu_usage", 'avg by (node) (100 - (avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m])) * 100))'),
            ("node_memory_usage", 'avg by (node) ((1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100)'),
            ("pod_cpu_requests", 'sum by (node) (kube_pod_container_resource_requests_cpu_cores)'),
            ("pod_memory_requests", 'sum by (node) (kube_pod_container_resource_requests_memory_bytes)')
        ]
        
        utilization = {}
        for metric_name, query in utilization_queries:
            try:
                result = await self.mcp_clients["prometheus"].call_tool(
                    "query",
                    {"query": query}
                )
                utilization[metric_name] = result.get("data", {}).get("result", [])
            except Exception as e:
                self.logger.warning(f"Failed to collect {metric_name}", error=str(e))
                utilization[metric_name] = []
        
        return utilization
    
    def _analyze_costs(self, nodes: List[Dict], utilization: Dict) -> Dict[str, Any]:
        """비용 분석 수행"""
        total_monthly_cost = 0
        potential_savings = 0
        opportunities = []
        node_details = []
        
        for node in nodes:
            node_name = node.get("name", "")
            instance_type = node.get("labels", {}).get("node.kubernetes.io/instance-type", "unknown")
            
            # 노드별 비용 계산
            hourly_cost = self.instance_costs.get(instance_type, 0.1)  # 기본값
            monthly_cost = hourly_cost * 24 * 30
            total_monthly_cost += monthly_cost
            
            # 사용률 분석
            cpu_usage = self._get_node_utilization(utilization["node_cpu_usage"], node_name)
            memory_usage = self._get_node_utilization(utilization["node_memory_usage"], node_name)
            
            # 최적화 기회 식별
            optimization = self._identify_optimization_opportunity(
                node_name, instance_type, cpu_usage, memory_usage, monthly_cost
            )
            
            if optimization:
                opportunities.append(optimization)
                potential_savings += optimization.get("potential_saving", 0)
            
            node_details.append({
                "name": node_name,
                "instance_type": instance_type,
                "monthly_cost": monthly_cost,
                "cpu_usage": cpu_usage,
                "memory_usage": memory_usage,
                "optimization": optimization
            })
        
        savings_percentage = (potential_savings / total_monthly_cost * 100) if total_monthly_cost > 0 else 0
        
        return {
            "current_monthly_cost": total_monthly_cost,
            "potential_savings": potential_savings,
            "savings_percentage": savings_percentage,
            "opportunities": opportunities,
            "details": node_details
        }
    
    def _get_node_utilization(self, metrics: List[Dict], node_name: str) -> float:
        """특정 노드의 사용률 추출"""
        for metric in metrics:
            if metric.get("metric", {}).get("node") == node_name:
                values = metric.get("value", [None, None])
                if len(values) >= 2:
                    return float(values[1])
        return 0.0
    
    def _identify_optimization_opportunity(self, node_name: str, instance_type: str, 
                                         cpu_usage: float, memory_usage: float, 
                                         monthly_cost: float) -> Optional[Dict[str, Any]]:
        """최적화 기회 식별"""
        
        # 저사용률 노드 (다운사이징 기회)
        if cpu_usage < 20 and memory_usage < 30:
            smaller_instance = self._get_smaller_instance(instance_type)
            if smaller_instance:
                new_cost = self.instance_costs[smaller_instance] * 24 * 30
                saving = monthly_cost - new_cost
                
                return {
                    "type": "downsize_instance",
                    "node": node_name,
                    "current_instance": instance_type,
                    "recommended_instance": smaller_instance,
                    "current_cost": monthly_cost,
                    "new_cost": new_cost,
                    "potential_saving": saving,
                    "description": f"{node_name} 노드를 {instance_type}에서 {smaller_instance}로 다운사이징"
                }
        
        # 유휴 노드 (제거 기회)
        if cpu_usage < 5 and memory_usage < 10:
            return {
                "type": "remove_node",
                "node": node_name,
                "current_instance": instance_type,
                "current_cost": monthly_cost,
                "potential_saving": monthly_cost,
                "description": f"{node_name} 유휴 노드 제거 검토"
            }
        
        return None
    
    def _get_smaller_instance(self, current_instance: str) -> Optional[str]:
        """더 작은 인스턴스 타입 추천"""
        instance_hierarchy = [
            "t3.micro", "t3.small", "t3.medium", "t3.large",
            "m5.large", "m5.xlarge", "m5.2xlarge"
        ]
        
        try:
            current_idx = instance_hierarchy.index(current_instance)
            if current_idx > 0:
                return instance_hierarchy[current_idx - 1]
        except ValueError:
            pass
        
        return None
    
    async def generate_recommendations(self, level: str = "moderate") -> List[Dict[str, Any]]:
        """최적화 권장사항 생성"""
        recommendations = []
        
        # 레벨별 권장사항 강도 조정
        if level == "conservative":
            thresholds = {"cpu": 10, "memory": 20}
        elif level == "aggressive":
            thresholds = {"cpu": 30, "memory": 40}
        else:  # moderate
            thresholds = {"cpu": 20, "memory": 30}
        
        # 일반적인 비용 최적화 권장사항
        general_recommendations = [
            {
                "type": "resource_limits",
                "priority": "high",
                "description": "모든 Pod에 리소스 limits 설정",
                "impact": "과도한 리소스 사용 방지",
                "implementation": "kubectl 명령어를 통한 리소스 limits 설정"
            },
            {
                "type": "spot_instances",
                "priority": "medium",
                "description": "개발/테스트 환경에 Spot 인스턴스 활용",
                "impact": "최대 90% 비용 절감",
                "implementation": "클러스터 오토스케일러 설정에 Spot 인스턴스 그룹 추가"
            },
            {
                "type": "storage_optimization",
                "priority": "medium",
                "description": "사용하지 않는 PVC 정리",
                "impact": "스토리지 비용 절감",
                "implementation": "미사용 PVC 자동 감지 및 정리 스크립트 실행"
            }
        ]
        
        recommendations.extend(general_recommendations)
        return recommendations
```

### 3.5 로그 분석 모듈 (v2.1 신규)

#### **LogAnalyzer 구현**

```python
# agents/ops_agent/src/log_analyzer.py
from typing import Dict, Any, List
import re
from datetime import datetime, timedelta

class LogAnalyzer:
    """로그 분석 전문 모듈 (v2.1 신규)"""
    
    def __init__(self, mcp_clients: Dict[str, Any]):
        self.mcp_clients = mcp_clients
        
        # 에러 패턴 정의
        self.error_patterns = [
            {"pattern": r"OutOfMemory|OOMKilled", "type": "memory", "severity": "critical"},
            {"pattern": r"connection refused|connection timeout", "type": "network", "severity": "high"},
            {"pattern": r"permission denied|unauthorized", "type": "auth", "severity": "high"},
            {"pattern": r"disk full|no space left", "type": "storage", "severity": "critical"},
            {"pattern": r"panic|fatal|crash", "type": "application", "severity": "critical"},
            {"pattern": r"warning|warn", "type": "general", "severity": "medium"},
            {"pattern": r"error|err|exception", "type": "general", "severity": "high"}
        ]
    
    async def analyze_performance_logs(self, namespace: str, time_range: str = "1h") -> Dict[str, Any]:
        """성능 관련 로그 분석"""
        try:
            # 로그 데이터 수집
            logs_data = await self.mcp_clients["fluentbit"].call_tool(
                "query_logs",
                {
                    "namespace": namespace,
                    "time_range": time_range,
                    "level": ["error", "warn", "info"]
                }
            )
            
            # 에러 패턴 탐지
            error_analysis = await self._detect_error_patterns(logs_data)
            
            # 성능 지표 추출
            performance_metrics = await self._extract_performance_metrics(logs_data)
            
            # 트렌드 분석
            trend_analysis = await self._analyze_log_trends(namespace, time_range)
            
            return {
                "status": "success",
                "error_analysis": error_analysis,
                "performance_metrics": performance_metrics,
                "trends": trend_analysis,
                "recommendations": self._generate_log_recommendations(error_analysis)
            }
            
        except Exception as e:
            return {
                "status": "error",
                "error": f"Log analysis failed: {str(e)}"
            }
    
    async def _detect_error_patterns(self, logs_data: Dict) -> List[Dict[str, Any]]:
        """에러 패턴 탐지"""
        detected_errors = []
        logs = logs_data.get("data", [])
        
        for log_entry in logs:
            message = log_entry.get("message", "")
            timestamp = log_entry.get("timestamp")
            pod_name = log_entry.get("kubernetes", {}).get("pod_name")
            
            for pattern_info in self.error_patterns:
                if re.search(pattern_info["pattern"], message, re.IGNORECASE):
                    detected_errors.append({
                        "timestamp": timestamp,
                        "pod": pod_name,
                        "error_type": pattern_info["type"],
                        "severity": pattern_info["severity"],
                        "message": message[:200],  # 메시지 일부만
                        "pattern": pattern_info["pattern"]
                    })
        
        # 에러 집계 및 통계
        error_stats = self._aggregate_errors(detected_errors)
        
        return {
            "detected_errors": detected_errors[:50],  # 최대 50개만
            "statistics": error_stats
        }
    
    def _aggregate_errors(self, errors: List[Dict]) -> Dict[str, Any]:
        """에러 집계 통계"""
        stats = {
            "total_errors": len(errors),
            "by_type": {},
            "by_severity": {},
            "by_pod": {},
            "error_rate": 0
        }
        
        for error in errors:
            error_type = error["error_type"]
            severity = error["severity"]
            pod = error["pod"]
            
            stats["by_type"][error_type] = stats["by_type"].get(error_type, 0) + 1
            stats["by_severity"][severity] = stats["by_severity"].get(severity, 0) + 1
            if pod:
                stats["by_pod"][pod] = stats["by_pod"].get(pod, 0) + 1
        
        return stats
    
    async def _extract_performance_metrics(self, logs_data: Dict) -> Dict[str, Any]:
        """로그에서 성능 지표 추출"""
        metrics = {
            "response_times": [],
            "request_counts": 0,
            "slow_queries": [],
            "high_latency_requests": []
        }
        
        logs = logs_data.get("data", [])
        
        for log_entry in logs:
            message = log_entry.get("message", "")
            
            # HTTP 응답 시간 추출
            response_time_match = re.search(r"(\d+)ms|(\d+\.\d+)s", message)
            if response_time_match:
                if response_time_match.group(1):  # ms
                    response_time = int(response_time_match.group(1))
                else:  # seconds
                    response_time = float(response_time_match.group(2)) * 1000
                
                metrics["response_times"].append(response_time)
                
                if response_time > 1000:  # 1초 이상
                    metrics["high_latency_requests"].append({
                        "timestamp": log_entry.get("timestamp"),
                        "response_time": response_time,
                        "pod": log_entry.get("kubernetes", {}).get("pod_name")
                    })
            
            # 요청 수 카운트
            if re.search(r"GET|POST|PUT|DELETE", message):
                metrics["request_counts"] += 1
        
        # 평균 응답 시간 계산
        if metrics["response_times"]:
            metrics["avg_response_time"] = sum(metrics["response_times"]) / len(metrics["response_times"])
            metrics["max_response_time"] = max(metrics["response_times"])
        
        return metrics
    
    async def _analyze_log_trends(self, namespace: str, time_range: str) -> Dict[str, Any]:
        """로그 트렌드 분석"""
        try:
            trend_data = await self.mcp_clients["fluentbit"].call_tool(
                "analyze_trends",
                {
                    "namespace": namespace,
                    "time_range": time_range,
                    "metrics": ["error_rate", "log_volume", "unique_errors"]
                }
            )
            
            return trend_data.get("data", {})
            
        except Exception as e:
            self.logger.warning("Trend analysis failed", error=str(e))
            return {}
    
    def _generate_log_recommendations(self, error_analysis: Dict) -> List[Dict[str, Any]]:
        """로그 분석 기반 권장사항"""
        recommendations = []
        
        error_stats = error_analysis.get("statistics", {})
        
        # 메모리 관련 에러가 많은 경우
        memory_errors = error_stats.get("by_type", {}).get("memory", 0)
        if memory_errors > 5:
            recommendations.append({
                "type": "memory_optimization",
                "priority": "high",
                "description": f"{memory_errors}개의 메모리 관련 에러 감지",
                "action": "메모리 limits 증가 또는 메모리 누수 확인 필요"
            })
        
        # 네트워크 에러가 많은 경우
        network_errors = error_stats.get("by_type", {}).get("network", 0)
        if network_errors > 10:
            recommendations.append({
                "type": "network_troubleshooting",
                "priority": "medium",
                "description": f"{network_errors}개의 네트워크 관련 에러 감지",
                "action": "네트워크 연결성 및 서비스 디스커버리 확인 필요"
            })
        
        # 특정 Pod에서 에러가 집중되는 경우
        pod_errors = error_stats.get("by_pod", {})
        for pod, count in pod_errors.items():
            if count > 20:
                recommendations.append({
                    "type": "pod_investigation",
                    "priority": "high",
                    "description": f"Pod {pod}에서 {count}개 에러 발생",
                    "action": f"Pod {pod} 상태 및 로그 상세 확인 필요"
                })
        
        return recommendations[:5]  # 최대 5개 권장사항
```

---

## 다음 단계

운영 에이전트의 구현을 확인했다면, 다음 문서에서 보안을 담당하는 전문 에이전트를 살펴보세요.

**[보안 에이전트 →](03-security-agent.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: DevOps 엔지니어, SRE, 성능 최적화 전문가
- **필수 배경 지식**: Kubernetes, Prometheus, 성능 모니터링, 로그 분석
- **예상 읽기 시간**: 25분