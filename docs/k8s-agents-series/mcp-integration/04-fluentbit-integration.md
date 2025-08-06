# K8s 지능형 운영 시스템 - Fluentbit MCP 향후 계획

> **K8s 지능형 운영 시스템** - Fluentbit MCP 래퍼 구현 계획 (Phase 3)  
> 로그 수집 및 분석 도구의 AI 에이전트 통합 로드맵

## 📖 문서 네비게이션

- [kom-sdk 통합](01-kom-sdk-integration.md)
- [Prometheus 통합](02-prometheus-integration.md)
- [Kubescape 통합](03-kubescape-integration.md)
- **[Fluentbit 통합](04-fluentbit-integration.md)** ← 현재 문서 (Phase 3 계획)
- [Kubernetes 통합](05-k8s-client-integration.md)
- [MCP 패턴](06-mcp-patterns.md)

---

## 4. Fluentbit MCP 통합 개요 (Phase 3 향후 계획)

### 4.1 Phase 3 추가 배경

#### **왜 Fluentbit MCP가 Phase 3에 추가되는가**
```yaml
문제 상황:
  - 로그 분석 시간 90% 단축 필요
  - 에러 패턴 자동 인식 부재
  - 로그-메트릭 상관관계 분석 한계
  - 대량 로그 데이터에서 인사이트 추출 어려움

예상 효과:
  - 로그 분석 시간: 수시간 → 수분
  - 에러 패턴 인식: 수동 → 자동 AI 분석
  - 문제 해결 시간: 평균 80% 단축
  - 로그 기반 예측 분석 가능

핵심 기능:
  - 구조화된 로그 쿼리 (5개 도구)
  - AI 기반 에러 패턴 분석
  - 로그-메트릭 상관관계 분석
  - 실시간 로그 스트리밍
  - 자동 로그 분류 및 태깅
```

#### **Fluentbit MCP 서버 구조**
```python
# mcp_wrappers/fluentbit_mcp/src/server.py
from mcp import Server, Tool
from mcp.types import TextContent
import json
import asyncio
import subprocess
import re
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass
from datetime import datetime, timedelta
import aiohttp
from collections import Counter, defaultdict

@dataclass
class LogQuery:
    """로그 쿼리 구조"""
    namespace: Optional[str] = None
    pod_name: Optional[str] = None
    container: Optional[str] = None
    time_range: str = "1h"
    log_level: Optional[str] = None
    search_text: Optional[str] = None
    limit: int = 100

@dataclass
class LogAnalysisResult:
    """로그 분석 결과"""
    total_entries: int
    error_count: int
    warning_count: int
    patterns: List[Dict[str, Any]]
    trends: Dict[str, Any]
    recommendations: List[str]

class FluentbitMCPServer:
    """Fluentbit MCP 서버 구현"""
    
    def __init__(self, fluentbit_config: str = "/etc/fluent-bit/fluent-bit.conf"):
        self.server = Server("fluentbit-mcp")
        self.fluentbit_config = fluentbit_config
        self.fluentbit_api = "http://fluentbit:2020"  # Fluentbit HTTP API
        self.log_patterns = {}
        self.session = None
        
        # 5개 핵심 도구 등록
        self._register_all_tools()
        self._initialize_log_patterns()
    
    def _register_all_tools(self):
        """Fluentbit MCP 도구 등록 (5개 핵심 도구)"""
        
        # 1. 구조화된 로그 쿼리
        self.server.add_tool(
            Tool(
                name="query_logs",
                description="Query structured logs with advanced filtering and analysis",
                input_schema={
                    "type": "object",
                    "properties": {
                        "namespace": {
                            "type": "string",
                            "description": "Kubernetes namespace to filter logs"
                        },
                        "pod_name": {
                            "type": "string",
                            "description": "Specific pod name pattern (supports wildcards)"
                        },
                        "container": {
                            "type": "string",
                            "description": "Container name within pod"
                        },
                        "time_range": {
                            "type": "string",
                            "default": "1h",
                            "description": "Time range (e.g., 1h, 30m, 2d)"
                        },
                        "log_level": {
                            "type": "string",
                            "enum": ["debug", "info", "warn", "error", "fatal"],
                            "description": "Filter by log level"
                        },
                        "search_text": {
                            "type": "string",
                            "description": "Text pattern to search in log messages"
                        },
                        "limit": {
                            "type": "integer",
                            "default": 100,
                            "maximum": 1000,
                            "description": "Maximum number of log entries to return"
                        },
                        "include_context": {
                            "type": "boolean",
                            "default": True,
                            "description": "Include surrounding log context"
                        }
                    }
                }
            ),
            self.query_logs
        )
        
        # 2. 에러 패턴 추출 및 분석
        self.server.add_tool(
            Tool(
                name="extract_error_patterns",
                description="Extract and analyze error patterns with AI-powered classification",
                input_schema={
                    "type": "object",
                    "properties": {
                        "namespace": {
                            "type": "string",
                            "description": "Target namespace"
                        },
                        "time_range": {
                            "type": "string",
                            "default": "1h",
                            "description": "Time range to analyze"
                        },
                        "severity_levels": {
                            "type": "array",
                            "items": {"type": "string"},
                            "default": ["error", "fatal", "critical"],
                            "description": "Severity levels to include"
                        },
                        "pattern_threshold": {
                            "type": "integer",
                            "default": 3,
                            "description": "Minimum occurrences to identify as pattern"
                        },
                        "ai_analysis": {
                            "type": "boolean",
                            "default": True,
                            "description": "Enable AI-powered pattern analysis"
                        }
                    }
                }
            ),
            self.extract_error_patterns
        )
        
        # 3. 트렌드 분석
        self.server.add_tool(
            Tool(
                name="analyze_log_trends",
                description="Analyze log volume and pattern trends over time",
                input_schema={
                    "type": "object",
                    "properties": {
                        "namespace": {
                            "type": "string",
                            "description": "Target namespace"
                        },
                        "time_window": {
                            "type": "string",
                            "default": "24h",
                            "description": "Analysis time window"
                        },
                        "granularity": {
                            "type": "string",
                            "enum": ["1m", "5m", "15m", "1h"],
                            "default": "15m",
                            "description": "Time granularity for trend analysis"
                        },
                        "focus_areas": {
                            "type": "array",
                            "items": {"type": "string"},
                            "default": ["errors", "warnings", "performance", "security"],
                            "description": "Areas to focus trend analysis on"
                        },
                        "predict_future": {
                            "type": "boolean",
                            "default": True,
                            "description": "Include future trend predictions"
                        }
                    }
                }
            ),
            self.analyze_log_trends
        )
        
        # 4. 로그-메트릭 상관관계 분석
        self.server.add_tool(
            Tool(
                name="correlate_logs_metrics",
                description="Correlate log patterns with system metrics for root cause analysis",
                input_schema={
                    "type": "object",
                    "properties": {
                        "namespace": {
                            "type": "string",
                            "description": "Target namespace"
                        },
                        "time_range": {
                            "type": "string",
                            "default": "1h",
                            "description": "Analysis time range"
                        },
                        "metric_sources": {
                            "type": "array",
                            "items": {"type": "string"},
                            "default": ["prometheus", "kubernetes"],
                            "description": "Metric sources to correlate with"
                        },
                        "correlation_threshold": {
                            "type": "number",
                            "default": 0.7,
                            "minimum": 0.1,
                            "maximum": 1.0,
                            "description": "Minimum correlation coefficient"
                        },
                        "focus_metrics": {
                            "type": "array",
                            "items": {"type": "string"},
                            "default": ["cpu", "memory", "network", "disk"],
                            "description": "Specific metrics to focus correlation on"
                        }
                    }
                }
            ),
            self.correlate_logs_metrics
        )
        
        # 5. 실시간 로그 스트리밍 및 알림
        self.server.add_tool(
            Tool(
                name="stream_logs",
                description="Stream logs in real-time with intelligent filtering and alerting",
                input_schema={
                    "type": "object",
                    "properties": {
                        "namespace": {
                            "type": "string",
                            "description": "Target namespace"
                        },
                        "pod_selector": {
                            "type": "string",
                            "description": "Pod label selector"
                        },
                        "alert_patterns": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Patterns that should trigger alerts"
                        },
                        "filter_noise": {
                            "type": "boolean",
                            "default": True,
                            "description": "Filter out noisy/irrelevant log entries"
                        },
                        "stream_duration": {
                            "type": "integer",
                            "default": 300,
                            "maximum": 3600,
                            "description": "Stream duration in seconds"
                        },
                        "buffer_size": {
                            "type": "integer",
                            "default": 100,
                            "description": "Number of log entries to buffer"
                        }
                    }
                }
            ),
            self.stream_logs
        )
    
    def _initialize_log_patterns(self):
        """로그 패턴 데이터베이스 초기화"""
        self.log_patterns = {
            "error_patterns": [
                {
                    "name": "java_exception",
                    "pattern": r"Exception in thread|\.java:\d+\)|Caused by:",
                    "severity": "high",
                    "category": "application_error"
                },
                {
                    "name": "python_exception",
                    "pattern": r"Traceback \(most recent call last\)|File \".*\.py\", line \d+",
                    "severity": "high",
                    "category": "application_error"
                },
                {
                    "name": "database_connection",
                    "pattern": r"connection.*failed|database.*error|timeout.*database",
                    "severity": "critical",
                    "category": "database_error"
                },
                {
                    "name": "memory_error",
                    "pattern": r"out of memory|memory.*exhausted|OOMKilled",
                    "severity": "critical",
                    "category": "resource_error"
                },
                {
                    "name": "network_error",
                    "pattern": r"connection refused|timeout|network.*unreachable",
                    "severity": "medium",
                    "category": "network_error"
                }
            ],
            "performance_patterns": [
                {
                    "name": "slow_query",
                    "pattern": r"slow.*query|query.*took.*ms|execution.*time.*exceeded",
                    "severity": "medium",
                    "category": "performance"
                },
                {
                    "name": "high_latency",
                    "pattern": r"latency.*ms|response.*time.*ms|request.*duration",
                    "severity": "medium",
                    "category": "performance"
                }
            ],
            "security_patterns": [
                {
                    "name": "authentication_failure",
                    "pattern": r"authentication.*failed|invalid.*credentials|access.*denied",
                    "severity": "high",
                    "category": "security"
                },
                {
                    "name": "suspicious_activity",
                    "pattern": r"brute.*force|multiple.*failed.*attempts|suspicious.*request",
                    "severity": "critical",
                    "category": "security"
                }
            ]
        }
    
    async def query_logs(self, **kwargs) -> List[TextContent]:
        """구조화된 로그 쿼리"""
        try:
            query = LogQuery(
                namespace=kwargs.get("namespace"),
                pod_name=kwargs.get("pod_name"),
                container=kwargs.get("container"),
                time_range=kwargs.get("time_range", "1h"),
                log_level=kwargs.get("log_level"),
                search_text=kwargs.get("search_text"),
                limit=kwargs.get("limit", 100)
            )
            
            include_context = kwargs.get("include_context", True)
            
            # Fluentbit API를 통한 로그 쿼리
            logs = await self._execute_log_query(query)
            
            if not logs:
                return [TextContent(
                    type="text",
                    text=json.dumps({
                        "operation": "query_logs",
                        "message": "No logs found matching the criteria",
                        "parameters": kwargs
                    }, indent=2, ensure_ascii=False)
                )]
            
            # 로그 분석 및 구조화
            analyzed_logs = self._analyze_log_entries(logs, include_context)
            
            result = {
                "operation": "query_logs",
                "parameters": kwargs,
                "summary": {
                    "total_entries": len(logs),
                    "time_range": query.time_range,
                    "log_levels": analyzed_logs["log_levels"],
                    "sources": analyzed_logs["sources"]
                },
                "logs": analyzed_logs["entries"][:query.limit],
                "insights": analyzed_logs["insights"],
                "recommendations": analyzed_logs["recommendations"]
            }
            
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2, ensure_ascii=False)
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "operation": "query_logs",
                    "error": f"Log query failed: {str(e)}",
                    "parameters": kwargs
                }, indent=2, ensure_ascii=False)
            )]
    
    async def extract_error_patterns(self, **kwargs) -> List[TextContent]:
        """에러 패턴 추출 및 AI 분석"""
        try:
            namespace = kwargs.get("namespace")
            time_range = kwargs.get("time_range", "1h")
            severity_levels = kwargs.get("severity_levels", ["error", "fatal", "critical"])
            pattern_threshold = kwargs.get("pattern_threshold", 3)
            ai_analysis = kwargs.get("ai_analysis", True)
            
            # 에러 로그 수집
            error_query = LogQuery(
                namespace=namespace,
                time_range=time_range,
                log_level="error",  # 에러 레벨 로그만
                limit=1000  # 분석을 위해 더 많은 로그 수집
            )
            
            error_logs = await self._execute_log_query(error_query)
            
            if not error_logs:
                return [TextContent(
                    type="text",
                    text=json.dumps({
                        "operation": "extract_error_patterns",
                        "message": "No error logs found in the specified time range",
                        "parameters": kwargs
                    }, indent=2, ensure_ascii=False)
                )]
            
            # 패턴 추출
            patterns = self._extract_patterns_from_logs(error_logs, pattern_threshold)
            
            # AI 기반 분석 (옵션)
            if ai_analysis:
                ai_insights = await self._ai_analyze_error_patterns(patterns, error_logs)
                patterns = self._merge_ai_insights(patterns, ai_insights)
            
            # 패턴 분류 및 우선순위 설정
            categorized_patterns = self._categorize_and_prioritize_patterns(patterns)
            
            result = {
                "operation": "extract_error_patterns",
                "parameters": kwargs,
                "summary": {
                    "total_error_logs": len(error_logs),
                    "unique_patterns": len(patterns),
                    "pattern_threshold": pattern_threshold,
                    "ai_analysis_enabled": ai_analysis
                },
                "patterns": categorized_patterns,
                "timeline": self._create_error_timeline(error_logs, patterns),
                "impact_analysis": self._analyze_error_impact(error_logs, patterns),
                "recommendations": self._generate_error_recommendations(patterns)
            }
            
            return [TextContent(
                type="text",
                text=json.dumps(result, indent=2, ensure_ascii=False)
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "operation": "extract_error_patterns",
                    "error": f"Error pattern extraction failed: {str(e)}",
                    "parameters": kwargs
                }, indent=2, ensure_ascii=False)
            )]
    
    async def analyze_log_trends(self, **kwargs) -> List[TextContent]:
        """로그 트렌드 분석"""
        try:
            namespace = kwargs.get("namespace")
            time_window = kwargs.get("time_window", "24h")
            granularity = kwargs.get("granularity", "15m")
            focus_areas = kwargs.get("focus_areas", ["errors", "warnings", "performance", "security"])
            predict_future = kwargs.get("predict_future", True)
            
            # 시간 범위별 로그 데이터 수집
            trend_data = await self._collect_trend_data(namespace, time_window, granularity)
            
            # 각 집중 영역별 트렌드 분석
            trend_analysis = {
                "operation": "analyze_log_trends",
                "parameters": kwargs,
                "time_window": time_window,
                "granularity": granularity,
                "trends": {},
                "anomalies": [],
                "insights": [],
                "predictions": {} if predict_future else None
            }
            
            for area in focus_areas:
                area_trends = self._analyze_area_trends(trend_data, area, granularity)
                trend_analysis["trends"][area] = area_trends
                
                # 이상 징후 탐지
                anomalies = self._detect_trend_anomalies(area_trends, area)
                trend_analysis["anomalies"].extend(anomalies)
            
            # 전체적인 인사이트 생성
            trend_analysis["insights"] = self._generate_trend_insights(trend_analysis["trends"])
            
            # 미래 예측 (옵션)
            if predict_future:
                trend_analysis["predictions"] = await self._predict_future_trends(trend_analysis["trends"])
            
            return [TextContent(
                type="text",
                text=json.dumps(trend_analysis, indent=2, ensure_ascii=False)
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "operation": "analyze_log_trends",
                    "error": f"Trend analysis failed: {str(e)}",
                    "parameters": kwargs
                }, indent=2, ensure_ascii=False)
            )]
    
    async def correlate_logs_metrics(self, **kwargs) -> List[TextContent]:
        """로그-메트릭 상관관계 분석"""
        try:
            namespace = kwargs.get("namespace")
            time_range = kwargs.get("time_range", "1h")
            metric_sources = kwargs.get("metric_sources", ["prometheus", "kubernetes"])
            correlation_threshold = kwargs.get("correlation_threshold", 0.7)
            focus_metrics = kwargs.get("focus_metrics", ["cpu", "memory", "network", "disk"])
            
            # 로그 데이터 수집
            log_data = await self._collect_correlation_log_data(namespace, time_range)
            
            # 메트릭 데이터 수집
            metric_data = await self._collect_correlation_metric_data(
                namespace, time_range, metric_sources, focus_metrics
            )
            
            # 상관관계 분석 수행
            correlations = self._calculate_log_metric_correlations(
                log_data, metric_data, correlation_threshold
            )
            
            # 결과 분석 및 구조화
            correlation_analysis = {
                "operation": "correlate_logs_metrics",
                "parameters": kwargs,
                "analysis_period": time_range,
                "correlation_threshold": correlation_threshold,
                "summary": {
                    "log_events_analyzed": len(log_data),
                    "metrics_analyzed": len(metric_data),
                    "significant_correlations": len([c for c in correlations if c["strength"] >= correlation_threshold]),
                    "total_correlations": len(correlations)
                },
                "correlations": correlations,
                "root_cause_candidates": self._identify_root_causes(correlations),
                "recommendations": self._generate_correlation_recommendations(correlations)
            }
            
            return [TextContent(
                type="text",
                text=json.dumps(correlation_analysis, indent=2, ensure_ascii=False)
            )]
            
        except Exception as e:
            return [TextContent(
                type="text",
                text=json.dumps({
                    "operation": "correlate_logs_metrics",
                    "error": f"Correlation analysis failed: {str(e)}",
                    "parameters": kwargs
                }, indent=2, ensure_ascii=False)
            )]
    
    async def _execute_log_query(self, query: LogQuery) -> List[Dict[str, Any]]:
        """Fluentbit API를 통한 로그 쿼리 실행"""
        if not self.session:
            self.session = aiohttp.ClientSession()
        
        # Fluentbit HTTP API 쿼리 구성
        api_url = f"{self.fluentbit_api}/api/v1/logs"
        
        query_params = {
            "limit": query.limit,
            "time_range": query.time_range
        }
        
        if query.namespace:
            query_params["namespace"] = query.namespace
        if query.pod_name:
            query_params["pod"] = query.pod_name
        if query.container:
            query_params["container"] = query.container
        if query.log_level:
            query_params["level"] = query.log_level
        if query.search_text:
            query_params["search"] = query.search_text
        
        try:
            async with self.session.get(api_url, params=query_params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get("logs", [])
                else:
                    # Fluentbit API 실패 시 직접 로그 파일 접근
                    return await self._fallback_log_query(query)
        except Exception:
            # API 접근 실패 시 직접 로그 파일 접근
            return await self._fallback_log_query(query)
    
    async def _fallback_log_query(self, query: LogQuery) -> List[Dict[str, Any]]:
        """직접 로그 파일 접근 (폴백)"""
        # kubectl logs 명령어를 통한 로그 수집
        cmd = ["kubectl", "logs"]
        
        if query.namespace:
            cmd.extend(["-n", query.namespace])
        
        if query.pod_name:
            cmd.append(query.pod_name)
        else:
            cmd.extend(["--all-containers=true", "--prefix=true"])
        
        if query.container:
            cmd.extend(["-c", query.container])
        
        # 시간 범위 처리
        if query.time_range:
            since_duration = self._parse_time_range(query.time_range)
            cmd.extend(["--since", since_duration])
        
        if query.limit and query.limit < 1000:
            cmd.extend(["--tail", str(query.limit)])
        
        # 명령어 실행
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                log_lines = stdout.decode().strip().split('\n')
                return self._parse_log_lines(log_lines, query)
            else:
                return []
                
        except Exception:
            return []
    
    def _analyze_log_entries(self, logs: List[Dict], include_context: bool) -> Dict[str, Any]:
        """로그 엔트리 분석"""
        analysis = {
            "entries": [],
            "log_levels": Counter(),
            "sources": Counter(),
            "insights": [],
            "recommendations": []
        }
        
        for log_entry in logs:
            # 로그 레벨 분석
            level = log_entry.get("level", "unknown").lower()
            analysis["log_levels"][level] += 1
            
            # 소스 분석
            source = f"{log_entry.get('namespace', 'unknown')}/{log_entry.get('pod', 'unknown')}"
            analysis["sources"][source] += 1
            
            # 패턴 매칭
            matched_patterns = self._match_log_patterns(log_entry.get("message", ""))
            
            processed_entry = {
                "timestamp": log_entry.get("timestamp"),
                "level": level,
                "source": source,
                "message": log_entry.get("message", ""),
                "matched_patterns": matched_patterns
            }
            
            # 컨텍스트 정보 추가
            if include_context:
                processed_entry["context"] = {
                    "container": log_entry.get("container"),
                    "labels": log_entry.get("labels", {}),
                    "annotations": log_entry.get("annotations", {})
                }
            
            analysis["entries"].append(processed_entry)
        
        # 인사이트 생성
        analysis["insights"] = self._generate_log_insights(analysis)
        
        # 권장사항 생성
        analysis["recommendations"] = self._generate_log_recommendations(analysis)
        
        return analysis
    
    def _match_log_patterns(self, message: str) -> List[Dict[str, Any]]:
        """로그 메시지의 패턴 매칭"""
        matched_patterns = []
        
        for category, patterns in self.log_patterns.items():
            for pattern_info in patterns:
                if re.search(pattern_info["pattern"], message, re.IGNORECASE):
                    matched_patterns.append({
                        "name": pattern_info["name"],
                        "category": pattern_info["category"],
                        "severity": pattern_info["severity"]
                    })
        
        return matched_patterns
```

### 4.2 AI 기반 로그 분석 엔진

#### **지능형 로그 분석기**
```python
class AILogAnalyzer:
    """AI 기반 로그 분석 엔진"""
    
    def __init__(self, fluentbit_client):
        self.client = fluentbit_client
        self.pattern_cache = {}
        self.anomaly_models = {}
    
    async def intelligent_error_analysis(self, 
                                       error_logs: List[Dict],
                                       context_window: int = 10) -> Dict[str, Any]:
        """지능형 에러 분석"""
        
        analysis = {
            "error_classification": {},
            "root_cause_analysis": {},
            "impact_assessment": {},
            "remediation_suggestions": [],
            "confidence_scores": {}
        }
        
        # 1. 에러 자동 분류
        classified_errors = self._classify_errors_with_ml(error_logs)
        analysis["error_classification"] = classified_errors
        
        # 2. 근본 원인 분석
        root_causes = await self._analyze_root_causes(error_logs, context_window)
        analysis["root_cause_analysis"] = root_causes
        
        # 3. 영향도 평가
        impact = self._assess_error_impact(error_logs, classified_errors)
        analysis["impact_assessment"] = impact
        
        # 4. 자동 해결 방안 제안
        remediation = self._suggest_remediation_actions(classified_errors, root_causes)
        analysis["remediation_suggestions"] = remediation
        
        # 5. 신뢰도 점수 계산
        confidence = self._calculate_analysis_confidence(analysis)
        analysis["confidence_scores"] = confidence
        
        return analysis
    
    def _classify_errors_with_ml(self, error_logs: List[Dict]) -> Dict[str, Any]:
        """머신러닝 기반 에러 분류"""
        
        classifications = {
            "application_errors": [],
            "infrastructure_errors": [],
            "security_errors": [],
            "performance_errors": [],
            "unknown_errors": []
        }
        
        for log in error_logs:
            message = log.get("message", "")
            
            # 단순화된 분류 로직 (실제로는 ML 모델 사용)
            if any(keyword in message.lower() for keyword in ["exception", "stacktrace", "nullpointer"]):
                classifications["application_errors"].append({
                    "log": log,
                    "subcategory": "runtime_exception",
                    "confidence": 0.85
                })
            elif any(keyword in message.lower() for keyword in ["connection", "timeout", "network"]):
                classifications["infrastructure_errors"].append({
                    "log": log,
                    "subcategory": "network_issue",
                    "confidence": 0.90
                })
            elif any(keyword in message.lower() for keyword in ["authentication", "unauthorized", "forbidden"]):
                classifications["security_errors"].append({
                    "log": log,
                    "subcategory": "auth_failure",
                    "confidence": 0.95
                })
            elif any(keyword in message.lower() for keyword in ["slow", "latency", "performance"]):
                classifications["performance_errors"].append({
                    "log": log,
                    "subcategory": "performance_degradation",
                    "confidence": 0.80
                })
            else:
                classifications["unknown_errors"].append({
                    "log": log,
                    "subcategory": "unclassified",
                    "confidence": 0.30
                })
        
        return classifications
    
    async def _analyze_root_causes(self, 
                                 error_logs: List[Dict],
                                 context_window: int) -> Dict[str, Any]:
        """근본 원인 분석"""
        
        root_causes = {
            "primary_causes": [],
            "contributing_factors": [],
            "correlation_analysis": {},
            "timeline_analysis": {}
        }
        
        # 시간대별 에러 그룹핑
        time_groups = self._group_errors_by_time(error_logs, context_window)
        
        for time_group, errors in time_groups.items():
            # 같은 시간대의 에러들 간 상관관계 분석
            correlations = self._find_error_correlations(errors)
            
            if correlations:
                root_causes["correlation_analysis"][time_group] = correlations
                
                # 가장 가능성 높은 근본 원인 식별
                primary_cause = self._identify_primary_cause(correlations)
                if primary_cause:
                    root_causes["primary_causes"].append({
                        "timeframe": time_group,
                        "cause": primary_cause,
                        "evidence": correlations,
                        "confidence": 0.75
                    })
        
        return root_causes
```

---

## 다음 단계

Fluentbit MCP 통합을 완료했다면, 다음으로 Kubernetes 통합 MCP를 살펴보세요.

**[Kubernetes 통합 →](05-k8s-client-integration.md)**

---

## 문서 메타데이터

- **작성일**: 2025-08-03
- **버전**: v2.1 (신규 필수)
- **대상 독자**: 로그 분석 엔지니어, SRE, DevOps 팀, MCP 개발자
- **필수 배경 지식**: Fluentbit, 로그 분석, 시계열 데이터, AI/ML 기초
- **예상 읽기 시간**: 25분