# K8s 지능형 운영 시스템 - Prometheus MCP 향후 계획

> **K8s 지능형 운영 시스템** - Prometheus MCP 래퍼 구현 계획 (Phase 2)  
> 메트릭 수집 및 분석 도구의 AI 에이전트 통합 로드맵

## 📖 문서 네비게이션

- [kom-sdk 통합](01-kom-sdk-integration.md)
- **[Prometheus 통합](02-prometheus-integration.md)** ← 현재 문서
- [Kubescape 통합](03-kubescape-integration.md)
- [Fluentbit 통합](04-fluentbit-integration.md)
- [Kubernetes 통합](05-k8s-client-integration.md)
- [MCP 패턴](06-mcp-patterns.md)

---

## 2. Prometheus MCP 통합 개요

### 2.1 Prometheus MCP 서버 구현

#### **핵심 메트릭 카테고리**
```yaml
시스템 메트릭 (CPU, Memory, Disk, Network):
  - node_cpu_seconds_total
  - node_memory_MemAvailable_bytes
  - node_filesystem_avail_bytes
  - node_network_receive_bytes_total

Kubernetes 메트릭 (Pod, Container, Service):
  - container_cpu_usage_seconds_total
  - container_memory_working_set_bytes
  - kube_pod_status_phase
  - kube_deployment_status_replicas

애플리케이션 메트릭 (HTTP, Database, Custom):
  - http_requests_total
  - database_connections_active
  - custom_business_metrics

SLI/SLO 메트릭 (가용성, 응답시간, 처리량):
  - up (서비스 가용성)
  - http_request_duration_seconds
  - rate(http_requests_total[5m])
```

#### **Prometheus MCP 서버 구조**
```python
# mcp_wrappers/prometheus_mcp/src/server.py
from mcp import Server, Tool
from mcp.types import TextContent
import json
import asyncio
import aiohttp
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from datetime import datetime, timedelta
import re

@dataclass
class PrometheusQuery:
    """Prometheus 쿼리 구조"""
    query: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    step: Optional[str] = None
    timeout: str = "30s"

@dataclass 
class MetricResult:
    """메트릭 쿼리 결과"""
    metric_name: str
    labels: Dict[str, str]
    values: List[tuple]  # (timestamp, value) pairs
    query_time: float

class PrometheusMCPServer:
    """Prometheus MCP 서버 구현"""
    
    def __init__(self, prometheus_url: str = "http://prometheus:9090"):
        self.server = Server("prometheus-mcp")
        self.prometheus_url = prometheus_url.rstrip('/')
        self.session = None
        
        # 7개 핵심 도구 등록
        self._register_all_tools()
    
    def _register_all_tools(self):
        """Prometheus MCP 도구 등록"""
        
        # 1. 즉시 메트릭 쿼리
        self.server.add_tool(
            Tool(
                name="query_metrics",
                description="Execute instant Prometheus query for current metrics",
                input_schema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "PromQL query string"
                        },
                        "timeout": {
                            "type": "string",
                            "default": "30s",
                            "description": "Query timeout duration"
                        },
                        "format_output": {
                            "type": "boolean",
                            "default": True,
                            "description": "Format output for AI consumption"
                        }
                    },
                    "required": ["query"]
                }
            ),
            self.query_metrics
        )
        
        # 2. 시계열 범위 쿼리
        self.server.add_tool(
            Tool(
                name="query_range",
                description="Execute range query for time series data analysis",
                input_schema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "PromQL query string"
                        },
                        "start": {
                            "type": "string",
                            "description": "Start time (RFC3339 or relative like -1h)"
                        },
                        "end": {
                            "type": "string",
                            "description": "End time (RFC3339 or relative)"
                        },
                        "step": {
                            "type": "string",
                            "default": "15s",
                            "description": "Query resolution step"
                        },
                        "analyze_trends": {
                            "type": "boolean",
                            "default": True,
                            "description": "Include trend analysis"
                        }
                    },
                    "required": ["query", "start", "end"]
                }
            ),
            self.query_range
        )
        
        # 3. 리소스 사용량 분석
        self.server.add_tool(
            Tool(
                name="analyze_resource_usage",
                description="Analyze CPU, memory, and disk usage patterns",
                input_schema={
                    "type": "object",
                    "properties": {
                        "namespace": {
                            "type": "string",
                            "description": "Target Kubernetes namespace"
                        },
                        "pod_selector": {
                            "type": "string",
                            "description": "Pod label selector"
                        },
                        "time_range": {
                            "type": "string",
                            "default": "1h",
                            "description": "Analysis time range"
                        },
                        "include_predictions": {
                            "type": "boolean",
                            "default": True,
                            "description": "Include usage predictions"
                        }
                    }
                }
            ),
            self.analyze_resource_usage
        )
        
        # 4. 성능 이상 탐지
        self.server.add_tool(
            Tool(
                name="detect_anomalies",
                description="Detect performance anomalies using statistical analysis",
                input_schema={
                    "type": "object",
                    "properties": {
                        "lookback_minutes": {
                            "type": "integer",
                            "default": 60,
                            "description": "Minutes of historical data to analyze"
                        },
                        "sensitivity": {
                            "type": "string",
                            "enum": ["low", "medium", "high"],
                            "default": "medium",
                            "description": "Anomaly detection sensitivity"
                        },
                        "metrics_focus": {
                            "type": "array",
                            "items": {"type": "string"},
                            "default": ["cpu", "memory", "latency", "errors"],
                            "description": "Metrics to focus anomaly detection on"
                        }
                    }
                }
            ),
            self.detect_anomalies
        )
        
        # 5. SLI/SLO 계산
        self.server.add_tool(
            Tool(
                name="calculate_slo",
                description="Calculate Service Level Indicators and Objectives",
                input_schema={
                    "type": "object",
                    "properties": {
                        "service_name": {
                            "type": "string",
                            "description": "Target service name"
                        },
                        "slo_config": {
                            "type": "object",
                            "description": "SLO configuration (availability, latency, error_rate)",
                            "properties": {
                                "availability_target": {
                                    "type": "number",
                                    "default": 99.9,
                                    "description": "Availability SLO percentage"
                                },
                                "latency_target": {
                                    "type": "number",
                                    "default": 500,
                                    "description": "Latency SLO in milliseconds (p95)"
                                },
                                "error_rate_target": {
                                    "type": "number", 
                                    "default": 1.0,
                                    "description": "Error rate SLO percentage"
                                }
                            }
                        },
                        "time_window": {
                            "type": "string",
                            "default": "7d",
                            "description": "SLO calculation time window"
                        }
                    },
                    "required": ["service_name"]
                }
            ),
            self.calculate_slo
        )
        
        # 6. 알럴트 규칙 관리
        self.server.add_tool(
            Tool(
                name="manage_alert_rules",
                description="Manage Prometheus alerting rules dynamically",
                input_schema={
                    "type": "object",
                    "properties": {
                        "action": {
                            "type": "string",
                            "enum": ["list", "create", "update", "delete"],
                            "description": "Action to perform on alert rules"
                        },
                        "rule_config": {
                            "type": "object",
                            "description": "Alert rule configuration",
                            "properties": {
                                "name": {"type": "string"},
                                "query": {"type": "string"},
                                "duration": {"type": "string", "default": "5m"},
                                "severity": {"type": "string", "default": "warning"},
                                "description": {"type": "string"}
                            }
                        },
                        "rule_group": {
                            "type": "string",
                            "default": "k8s-ops",
                            "description": "Alert rule group name"
                        }
                    },
                    "required": ["action"]
                }
            ),
            self.manage_alert_rules
        )
        
        # 7. 커스텀 대시보드 생성
        self.server.add_tool(
            Tool(
                name="create_dashboard",
                description="Generate custom Grafana dashboard configuration",
                input_schema={
                    "type": "object",
                    "properties": {
                        "dashboard_name": {
                            "type": "string",
                            "description": "Dashboard name"
                        },
                        "metrics_config": {
                            "type": "array",
                            "description": "List of metrics to include",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "title": {"type": "string"},
                                    "query": {"type": "string"},
                                    "chart_type": {"type": "string", "default": "line"},
                                    "time_range": {"type": "string", "default": "1h"}
                                }
                            }
                        },
                        "layout": {
                            "type": "string",
                            "enum": ["single_row", "two_columns", "grid"],
                            "default": "two_columns",
                            "description": "Dashboard layout"
                        }
                    },
                    "required": ["dashboard_name", "metrics_config"]
                }
            ),
            self.create_dashboard
        )
    
    async def query_metrics(self, **kwargs) -> List[TextContent]:
        """즉시 메트릭 쿼리 실행"""
        try:
            query = kwargs["query"]
            timeout = kwargs.get("timeout", "30s")
            format_output = kwargs.get("format_output", True)
            
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            # Prometheus 즉시 쿼리 실행
            url = f"{self.prometheus_url}/api/v1/query"
            params = {
                "query": query,
                "timeout": timeout
            }
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data["status"] == "success":
                        result = data["data"]["result"]
                        
                        if format_output:
                            formatted_result = self._format_query_result(result, query)
                            return [TextContent(
                                type="text",
                                text=json.dumps(formatted_result, indent=2, ensure_ascii=False)
                            )]
                        else:
                            return [TextContent(
                                type="text", 
                                text=json.dumps({
                                    "query": query,
                                    "result": result,
                                    "result_count": len(result)
                                }, indent=2, ensure_ascii=False)
                            )]
                    else:
                        return [TextContent(
                            type="text",
                            text=json.dumps({
                                "error": data.get("error", "Query failed"),
                                "query": query
                            }, indent=2, ensure_ascii=False)
                        )]
                else:
                    return [TextContent(
                        type="text",
                        text=json.dumps({
                            "error": f"HTTP {response.status}: {await response.text()}",
                            "query": query
                        }, indent=2, ensure_ascii=False)
                    )]
                    
        except Exception as e:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "error": f"Unexpected error: {str(e)}",
                    "query": kwargs.get("query", "unknown")
                }, indent=2, ensure_ascii=False)
            )]
    
    async def query_range(self, **kwargs) -> List[TextContent]:
        """시계열 범위 쿼리 실행"""
        try:
            query = kwargs["query"]
            start = kwargs["start"]
            end = kwargs["end"]
            step = kwargs.get("step", "15s")
            analyze_trends = kwargs.get("analyze_trends", True)
            
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            # 시간 문자열 정규화
            start_time = self._normalize_time_string(start)
            end_time = self._normalize_time_string(end)
            
            url = f"{self.prometheus_url}/api/v1/query_range"
            params = {
                "query": query,
                "start": start_time,
                "end": end_time,
                "step": step
            }
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    if data["status"] == "success":
                        result = data["data"]["result"]
                        
                        formatted_result = {
                            "query": query,
                            "time_range": {
                                "start": start,
                                "end": end,
                                "step": step
                            },
                            "series_count": len(result),
                            "data": result
                        }
                        
                        if analyze_trends:
                            # 트렌드 분석 추가
                            trend_analysis = self._analyze_time_series_trends(result)
                            formatted_result["trend_analysis"] = trend_analysis
                        
                        return [TextContent(
                            type="text",
                            text=json.dumps(formatted_result, indent=2, ensure_ascii=False)
                        )]
                    else:
                        return [TextContent(
                            type="text",
                            text=json.dumps({
                                "error": data.get("error", "Range query failed"),
                                "query": query
                            }, indent=2, ensure_ascii=False)
                        )]
                else:
                    return [TextContent(
                        type="text",
                        text=json.dumps({
                            "error": f"HTTP {response.status}: {await response.text()}",
                            "query": query
                        }, indent=2, ensure_ascii=False)
                    )]
                    
        except Exception as e:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "error": f"Unexpected error: {str(e)}",
                    "query": kwargs.get("query", "unknown")
                }, indent=2, ensure_ascii=False)
            )]
    
    async def analyze_resource_usage(self, **kwargs) -> List[TextContent]:
        """리소스 사용량 분석"""
        try:
            namespace = kwargs.get("namespace")
            pod_selector = kwargs.get("pod_selector")
            time_range = kwargs.get("time_range", "1h")
            include_predictions = kwargs.get("include_predictions", True)
            
            # 분석할 메트릭 쿼리 구성
            base_filters = []
            if namespace:
                base_filters.append(f'namespace="{namespace}"')
            if pod_selector:
                # 라벨 셀렉터를 Prometheus 쿼리로 변환
                label_conditions = pod_selector.split(',')
                for condition in label_conditions:
                    if '=' in condition:
                        key, value = condition.split('=', 1)
                        base_filters.append(f'{key.strip()}="{value.strip()}"')
            
            filter_string = ','.join(base_filters) if base_filters else ''
            filter_clause = f'{{{filter_string}}}' if filter_string else ''
            
            # CPU 사용량 쿼리
            cpu_queries = {
                "current_usage": f"rate(container_cpu_usage_seconds_total{filter_clause}[5m])",
                "avg_usage": f"avg_over_time(rate(container_cpu_usage_seconds_total{filter_clause}[5m])[{time_range}:])",
                "max_usage": f"max_over_time(rate(container_cpu_usage_seconds_total{filter_clause}[5m])[{time_range}:])"
            }
            
            # 메모리 사용량 쿼리
            memory_queries = {
                "current_usage": f"container_memory_working_set_bytes{filter_clause}",
                "avg_usage": f"avg_over_time(container_memory_working_set_bytes{filter_clause}[{time_range}:])",
                "max_usage": f"max_over_time(container_memory_working_set_bytes{filter_clause}[{time_range}:])"
            }
            
            # 모든 쿼리 병렬 실행
            analysis_results = {
                "cpu_analysis": {},
                "memory_analysis": {},
                "summary": {},
                "recommendations": []
            }
            
            # CPU 분석
            for metric_name, query in cpu_queries.items():
                result = await self._execute_single_query(query)
                analysis_results["cpu_analysis"][metric_name] = result
            
            # 메모리 분석
            for metric_name, query in memory_queries.items():
                result = await self._execute_single_query(query)
                analysis_results["memory_analysis"][metric_name] = result
            
            # 요약 생성
            analysis_results["summary"] = self._generate_usage_summary(
                analysis_results["cpu_analysis"],
                analysis_results["memory_analysis"]
            )
            
            # 권장사항 생성
            analysis_results["recommendations"] = self._generate_usage_recommendations(
                analysis_results["cpu_analysis"],
                analysis_results["memory_analysis"]
            )
            
            # 예측 분석 (옵션)
            if include_predictions:
                predictions = await self._predict_resource_usage(
                    analysis_results["cpu_analysis"],
                    analysis_results["memory_analysis"],
                    time_range
                )
                analysis_results["predictions"] = predictions
            
            return [TextContent(
                type="text",
                text=json.dumps({
                    "operation": "analyze_resource_usage",
                    "parameters": {
                        "namespace": namespace,
                        "pod_selector": pod_selector,
                        "time_range": time_range
                    },
                    "analysis": analysis_results
                }, indent=2, ensure_ascii=False)
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "error": f"Resource usage analysis failed: {str(e)}",
                    "parameters": kwargs
                }, indent=2, ensure_ascii=False)
            )]
    
    async def detect_anomalies(self, **kwargs) -> List[TextContent]:
        """성능 이상 탐지"""
        try:
            lookback_minutes = kwargs.get("lookback_minutes", 60)
            sensitivity = kwargs.get("sensitivity", "medium")
            metrics_focus = kwargs.get("metrics_focus", ["cpu", "memory", "latency", "errors"])
            
            # 민감도별 임계값 설정
            sensitivity_thresholds = {
                "low": {"z_score": 3.0, "change_rate": 0.5},
                "medium": {"z_score": 2.5, "change_rate": 0.3},
                "high": {"z_score": 2.0, "change_rate": 0.2}
            }
            
            threshold = sensitivity_thresholds[sensitivity]
            time_window = f"{lookback_minutes}m"
            
            anomalies = {
                "detected_anomalies": [],
                "analysis_period": time_window,
                "sensitivity": sensitivity,
                "metrics_analyzed": metrics_focus,
                "summary": {
                    "total_anomalies": 0,
                    "critical_anomalies": 0,
                    "affected_services": set()
                }
            }
            
            # 메트릭별 이상 탐지
            for metric_type in metrics_focus:
                if metric_type == "cpu":
                    cpu_anomalies = await self._detect_cpu_anomalies(time_window, threshold)
                    anomalies["detected_anomalies"].extend(cpu_anomalies)
                
                elif metric_type == "memory":
                    memory_anomalies = await self._detect_memory_anomalies(time_window, threshold)
                    anomalies["detected_anomalies"].extend(memory_anomalies)
                
                elif metric_type == "latency":
                    latency_anomalies = await self._detect_latency_anomalies(time_window, threshold)
                    anomalies["detected_anomalies"].extend(latency_anomalies)
                
                elif metric_type == "errors":
                    error_anomalies = await self._detect_error_rate_anomalies(time_window, threshold)
                    anomalies["detected_anomalies"].extend(error_anomalies)
            
            # 요약 통계 계산
            anomalies["summary"]["total_anomalies"] = len(anomalies["detected_anomalies"])
            anomalies["summary"]["critical_anomalies"] = len([
                a for a in anomalies["detected_anomalies"] 
                if a.get("severity") == "critical"
            ])
            
            # 영향받은 서비스 목록
            for anomaly in anomalies["detected_anomalies"]:
                service = anomaly.get("labels", {}).get("service")
                if service:
                    anomalies["summary"]["affected_services"].add(service)
            
            # set을 list로 변환 (JSON 직렬화를 위해)
            anomalies["summary"]["affected_services"] = list(anomalies["summary"]["affected_services"])
            
            return [TextContent(
                type="text",
                text=json.dumps({
                    "operation": "detect_anomalies",
                    "parameters": kwargs,
                    "results": anomalies
                }, indent=2, ensure_ascii=False)
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "error": f"Anomaly detection failed: {str(e)}",
                    "parameters": kwargs
                }, indent=2, ensure_ascii=False)
            )]
    
    def _format_query_result(self, result: List[Dict], query: str) -> Dict[str, Any]:
        """쿼리 결과를 AI 친화적 형태로 포맷"""
        formatted = {
            "query": query,
            "result_type": "instant",
            "series_count": len(result),
            "metrics": []
        }
        
        for series in result:
            metric_info = {
                "metric_name": series["metric"].get("__name__", "unknown"),
                "labels": series["metric"],
                "value": float(series["value"][1]) if series.get("value") else None,
                "timestamp": series["value"][0] if series.get("value") else None
            }
            formatted["metrics"].append(metric_info)
        
        # 기본 통계 추가
        if formatted["metrics"]:
            values = [m["value"] for m in formatted["metrics"] if m["value"] is not None]
            if values:
                formatted["statistics"] = {
                    "min": min(values),
                    "max": max(values),
                    "avg": sum(values) / len(values),
                    "count": len(values)
                }
        
        return formatted
    
    def _normalize_time_string(self, time_str: str) -> str:
        """시간 문자열 정규화"""
        if time_str.startswith('-'):
            # 상대 시간 (예: -1h, -30m)
            return str(int(datetime.now().timestamp()) + self._parse_relative_time(time_str))
        elif time_str in ['now', 'current']:
            return str(int(datetime.now().timestamp()))
        else:
            # 절대 시간으로 가정
            return time_str
    
    def _parse_relative_time(self, relative: str) -> int:
        """상대 시간을 초 단위로 변환"""
        if relative.endswith('s'):
            return -int(relative[1:-1])
        elif relative.endswith('m'):
            return -int(relative[1:-1]) * 60
        elif relative.endswith('h'):
            return -int(relative[1:-1]) * 3600
        elif relative.endswith('d'):
            return -int(relative[1:-1]) * 86400
        else:
            return -3600  # 기본값 1시간 전
    
    async def _execute_single_query(self, query: str) -> Dict[str, Any]:
        """단일 쿼리 실행"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
            
            url = f"{self.prometheus_url}/api/v1/query"
            params = {"query": query}
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    if data["status"] == "success":
                        return {"success": True, "data": data["data"]["result"]}
                    else:
                        return {"success": False, "error": data.get("error")}
                else:
                    return {"success": False, "error": f"HTTP {response.status}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
```

### 2.2 고급 메트릭 분석 도구

#### **AI 친화적 메트릭 분석기**
```python
class PrometheusMetricsAnalyzer:
    """Prometheus 메트릭 지능형 분석기"""
    
    def __init__(self, prometheus_client):
        self.client = prometheus_client
        self.analysis_cache = {}
    
    async def analyze_service_health(self, 
                                   service_name: str,
                                   time_window: str = "1h") -> Dict[str, Any]:
        """서비스 건강 상태 종합 분석"""
        
        health_analysis = {
            "service_name": service_name,
            "analysis_time": datetime.now().isoformat(),
            "time_window": time_window,
            "overall_health": "unknown",
            "components": {
                "availability": {},
                "performance": {},
                "errors": {},
                "resources": {}
            },
            "recommendations": [],
            "alerts_needed": []
        }
        
        # 1. 가용성 분석
        availability_query = f'up{{service="{service_name}"}}'
        availability_result = await self.client.query_metrics(query=availability_query)
        health_analysis["components"]["availability"] = self._analyze_availability(
            availability_result, service_name
        )
        
        # 2. 성능 분석 (응답 시간)
        latency_query = f'histogram_quantile(0.95, rate(http_request_duration_seconds_bucket{{service="{service_name}"}}[5m]))'
        latency_result = await self.client.query_metrics(query=latency_query)
        health_analysis["components"]["performance"] = self._analyze_performance(
            latency_result, service_name
        )
        
        # 3. 에러율 분석
        error_rate_query = f'rate(http_requests_total{{service="{service_name}",status=~"5..||4.."}}[5m]) / rate(http_requests_total{{service="{service_name}"}}[5m])'
        error_result = await self.client.query_metrics(query=error_rate_query)
        health_analysis["components"]["errors"] = self._analyze_error_rates(
            error_result, service_name
        )
        
        # 4. 리소스 사용량 분석
        cpu_query = f'rate(container_cpu_usage_seconds_total{{service="{service_name}"}}[5m])'
        memory_query = f'container_memory_working_set_bytes{{service="{service_name}"}}'
        
        cpu_result = await self.client.query_metrics(query=cpu_query)
        memory_result = await self.client.query_metrics(query=memory_query)
        
        health_analysis["components"]["resources"] = self._analyze_resource_health(
            cpu_result, memory_result, service_name
        )
        
        # 5. 전체 건강 상태 판단
        health_analysis["overall_health"] = self._determine_overall_health(
            health_analysis["components"]
        )
        
        # 6. 권장사항 및 알럴트 생성
        health_analysis["recommendations"] = self._generate_health_recommendations(
            health_analysis["components"]
        )
        health_analysis["alerts_needed"] = self._generate_health_alerts(
            health_analysis["components"]
        )
        
        return health_analysis
    
    def _analyze_availability(self, result: Dict, service_name: str) -> Dict[str, Any]:
        """가용성 분석"""
        if not result.get("success") or not result.get("data"):
            return {
                "status": "unknown",
                "message": "Unable to retrieve availability data"
            }
        
        instances = result["data"]
        total_instances = len(instances)
        up_instances = len([i for i in instances if float(i.get("value", [0, "0"])[1]) == 1.0])
        
        availability_ratio = up_instances / total_instances if total_instances > 0 else 0
        
        return {
            "status": "healthy" if availability_ratio >= 0.95 else "degraded" if availability_ratio >= 0.5 else "critical",
            "availability_percentage": availability_ratio * 100,
            "instances_up": up_instances,
            "total_instances": total_instances,
            "details": {
                "up_instances": [i["metric"] for i in instances if float(i.get("value", [0, "0"])[1]) == 1.0],
                "down_instances": [i["metric"] for i in instances if float(i.get("value", [0, "0"])[1]) == 0.0]
            }
        }
    
    def _analyze_performance(self, result: Dict, service_name: str) -> Dict[str, Any]:
        """성능 분석"""
        if not result.get("success") or not result.get("data"):
            return {
                "status": "unknown",
                "message": "Unable to retrieve performance data"
            }
        
        latency_data = result["data"]
        if not latency_data:
            return {
                "status": "no_data",
                "message": "No latency data available"
            }
        
        # P95 응답 시간 분석
        latencies = [float(item.get("value", [0, "0"])[1]) for item in latency_data]
        avg_latency = sum(latencies) / len(latencies) if latencies else 0
        
        # 성능 임계값 기준
        status = "healthy"
        if avg_latency > 2.0:  # 2초 이상
            status = "critical"
        elif avg_latency > 1.0:  # 1초 이상
            status = "degraded"
        
        return {
            "status": status,
            "avg_p95_latency_seconds": avg_latency,
            "max_latency_seconds": max(latencies) if latencies else 0,
            "min_latency_seconds": min(latencies) if latencies else 0,
            "endpoints_analyzed": len(latency_data)
        }
```

---

## 다음 단계

Prometheus MCP 통합을 완료했다면, 다음으로 Kubescape 포괄적 보안 스캔 및 컴플라이언스 MCP 통합을 살펴보세요.

**[Kubescape 통합 →](03-kubescape-integration.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v1.0
- **대상 독자**: SRE, 모니터링 엔지니어, MCP 개발자
- **필수 배경 지식**: Prometheus, PromQL, 메트릭 기반 모니터링
- **예상 읽기 시간**: 18분