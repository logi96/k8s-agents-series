"""Log Analyzer for K8s DeploymentAgent.

Advanced log analysis engine that provides intelligent log processing,
anomaly detection, and deployment troubleshooting for K8s workloads.

Phase 2.3: TeamC Deployment & GitOps - Log analysis and monitoring engine.
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Pattern, Tuple

from ..shared.cluster_state_models import ClusterState, PodInfo
from ..shared.evaluation_models import K8sPlan, PlanType


class LogLevel(Enum):
    """Log level classification."""
    TRACE = "trace"
    DEBUG = "debug"
    INFO = "info"
    WARN = "warn"
    ERROR = "error"
    FATAL = "fatal"


class LogCategory(Enum):
    """Log message categories."""
    APPLICATION = "application"
    SYSTEM = "system"
    NETWORK = "network"
    SECURITY = "security"
    PERFORMANCE = "performance"
    DEPLOYMENT = "deployment"
    INFRASTRUCTURE = "infrastructure"


class AnomalyType(Enum):
    """Types of log anomalies."""
    ERROR_SPIKE = "error_spike"
    PERFORMANCE_DEGRADATION = "performance_degradation"
    UNUSUAL_PATTERN = "unusual_pattern"
    SECURITY_THREAT = "security_threat"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    NETWORK_ISSUE = "network_issue"
    DEPLOYMENT_FAILURE = "deployment_failure"


@dataclass
class LogEntry:
    """Individual log entry."""
    entry_id: str
    timestamp: datetime
    level: LogLevel
    message: str
    source: str  # pod name, container name, etc.
    namespace: str
    
    # Parsed information
    category: LogCategory = LogCategory.APPLICATION
    tags: List[str] = field(default_factory=list)
    structured_data: Dict[str, Any] = field(default_factory=dict)
    
    # Classification
    is_error: bool = False
    is_warning: bool = False
    severity_score: float = 0.0  # 0-10 scale
    
    # Context
    thread_id: Optional[str] = None
    request_id: Optional[str] = None
    user_id: Optional[str] = None
    
    # Raw data
    raw_message: str = ""
    parsed_successfully: bool = True


@dataclass
class LogPattern:
    """Log pattern for matching and classification."""
    pattern_id: str
    name: str
    regex: Pattern[str]
    category: LogCategory
    severity: float
    description: str
    
    # Pattern metadata
    is_error_pattern: bool = False
    is_performance_pattern: bool = False
    is_security_pattern: bool = False
    
    # Action recommendations
    recommended_actions: List[str] = field(default_factory=list)
    escalation_required: bool = False


@dataclass
class LogAnomaly:
    """Detected log anomaly."""
    anomaly_id: str
    anomaly_type: AnomalyType
    severity: str  # low, medium, high, critical
    confidence_score: float  # 0-1 scale
    
    # Detection details
    detected_at: datetime = field(default_factory=datetime.now)
    affected_resources: List[str] = field(default_factory=list)
    log_entries: List[LogEntry] = field(default_factory=list)
    
    # Analysis
    description: str = ""
    root_cause_analysis: str = ""
    impact_assessment: str = ""
    
    # Recommendations
    immediate_actions: List[str] = field(default_factory=list)
    resolution_steps: List[str] = field(default_factory=list)
    prevention_measures: List[str] = field(default_factory=list)
    
    # Metrics
    frequency: int = 1
    duration_minutes: float = 0.0
    error_rate_increase: float = 0.0


@dataclass
class LogAnalysisResult:
    """Complete log analysis result."""
    analysis_id: str
    timestamp: datetime
    analyzed_period: timedelta
    
    # Summary statistics
    total_entries: int = 0
    error_entries: int = 0
    warning_entries: int = 0
    info_entries: int = 0
    
    # Analysis results
    anomalies: List[LogAnomaly] = field(default_factory=list)
    patterns_matched: Dict[str, int] = field(default_factory=dict)
    error_trends: Dict[str, int] = field(default_factory=dict)
    
    # Resource analysis
    resource_analysis: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    performance_insights: Dict[str, Any] = field(default_factory=dict)
    
    # Recommendations
    critical_issues: List[str] = field(default_factory=list)
    optimization_opportunities: List[str] = field(default_factory=list)
    monitoring_recommendations: List[str] = field(default_factory=list)


class LogAnalyzer:
    """Advanced K8s log analysis engine.
    
    Provides comprehensive log analysis including:
    - Intelligent log parsing and classification
    - Anomaly detection and pattern recognition
    - Performance trend analysis
    - Security threat detection
    - Deployment failure root cause analysis
    - Automated troubleshooting recommendations
    - Real-time log monitoring and alerting
    """
    
    def __init__(self):
        """Initialize Log Analyzer."""
        self.logger = logging.getLogger(__name__)
        
        # Analysis configuration
        self.max_log_entries = 10000
        self.analysis_window_minutes = 30
        self.anomaly_detection_threshold = 0.7
        self.error_rate_threshold = 5.0  # percentage
        
        # Pattern matching
        self.log_patterns = self._initialize_log_patterns()
        self.custom_patterns: Dict[str, LogPattern] = {}
        
        # Analysis state
        self.recent_analyses: List[LogAnalysisResult] = []
        self.known_anomalies: Dict[str, LogAnomaly] = {}
        self.baseline_metrics: Dict[str, float] = {}
        
        # Statistics
        self.logs_analyzed = 0
        self.anomalies_detected = 0
        self.patterns_matched = 0
        self.deployments_analyzed = 0
    
    async def analyze_deployment_logs(
        self,
        application_name: str,
        namespace: str,
        cluster_state: ClusterState,
        time_window_minutes: Optional[int] = None
    ) -> LogAnalysisResult:
        """Analyze logs for a specific deployment.
        
        Args:
            application_name: Application name to analyze
            namespace: Target namespace
            cluster_state: Current cluster state
            time_window_minutes: Analysis time window (default: 30 minutes)
            
        Returns:
            Comprehensive log analysis results with anomalies and recommendations
        """
        analysis_id = f"log_analysis_{application_name}_{int(datetime.now().timestamp() * 1000)}"
        analysis_start = datetime.now()
        window_minutes = time_window_minutes or self.analysis_window_minutes
        
        self.logger.info(f"Starting log analysis {analysis_id} for {application_name} in {namespace}")
        self.deployments_analyzed += 1
        
        try:
            # Find deployment pods
            deployment_pods = [
                pod for pod in cluster_state.pods
                if pod.namespace == namespace and 
                application_name in pod.labels.get("app", "")
            ]
            
            if not deployment_pods:
                raise ValueError(f"No pods found for deployment {application_name} in namespace {namespace}")
            
            # Initialize analysis result
            analysis_result = LogAnalysisResult(
                analysis_id=analysis_id,
                timestamp=analysis_start,
                analyzed_period=timedelta(minutes=window_minutes)
            )
            
            # Collect and parse logs from all pods
            all_log_entries = []
            for pod in deployment_pods:
                pod_logs = await self._collect_pod_logs(pod, window_minutes)
                parsed_logs = self._parse_log_entries(pod_logs, pod)
                all_log_entries.extend(parsed_logs)
            
            # Update statistics
            analysis_result.total_entries = len(all_log_entries)
            analysis_result.error_entries = len([log for log in all_log_entries if log.is_error])
            analysis_result.warning_entries = len([log for log in all_log_entries if log.is_warning])
            analysis_result.info_entries = analysis_result.total_entries - analysis_result.error_entries - analysis_result.warning_entries
            
            self.logs_analyzed += analysis_result.total_entries
            
            # Perform pattern matching
            self._match_log_patterns(all_log_entries, analysis_result)
            
            # Detect anomalies
            await self._detect_log_anomalies(all_log_entries, analysis_result)
            
            # Analyze performance trends
            self._analyze_performance_trends(all_log_entries, analysis_result)
            
            # Perform resource analysis
            self._analyze_resource_logs(all_log_entries, deployment_pods, analysis_result)
            
            # Generate recommendations
            self._generate_analysis_recommendations(analysis_result)
            
            # Store analysis result
            self.recent_analyses.append(analysis_result)
            if len(self.recent_analyses) > 20:
                self.recent_analyses = self.recent_analyses[-20:]
            
            self.logger.info(
                f"Log analysis completed - Entries: {analysis_result.total_entries}, "
                f"Errors: {analysis_result.error_entries}, "
                f"Anomalies: {len(analysis_result.anomalies)}"
            )
            
            return analysis_result
            
        except Exception as e:
            self.logger.error(f"Log analysis failed: {str(e)}")
            raise Exception(f"Log analysis failed: {str(e)}")
    
    async def _collect_pod_logs(self, pod: PodInfo, window_minutes: int) -> List[str]:
        """Collect logs from a pod."""
        # Simulate log collection (would use kubectl logs in production)
        log_lines = []
        
        # Generate sample log entries based on pod state
        base_logs = 50 if pod.ready else 100  # More logs if pod is having issues
        
        for i in range(base_logs):
            timestamp = datetime.now() - timedelta(minutes=window_minutes-i)
            
            # Generate different types of log entries
            if not pod.ready and i < 10:
                # Error logs for unhealthy pods
                log_lines.append(
                    f"{timestamp.isoformat()} ERROR [main] Failed to start application: Connection refused"
                )
            elif i % 20 == 0:
                # Warning logs
                log_lines.append(
                    f"{timestamp.isoformat()} WARN [http-worker] High memory usage detected: 85%"
                )
            elif i % 30 == 0:
                # Performance logs
                log_lines.append(
                    f"{timestamp.isoformat()} INFO [metrics] Response time: 1250ms (threshold: 1000ms)"
                )
            else:
                # Normal info logs
                log_lines.append(
                    f"{timestamp.isoformat()} INFO [main] Processing request {i} from user-123"
                )
        
        return log_lines
    
    def _parse_log_entries(self, log_lines: List[str], pod: PodInfo) -> List[LogEntry]:
        """Parse raw log lines into structured log entries."""
        parsed_entries = []
        
        for i, line in enumerate(log_lines):
            try:
                entry_id = f"log_{pod.name}_{i}"
                
                # Extract timestamp
                timestamp_match = re.search(r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})', line)
                timestamp = datetime.fromisoformat(timestamp_match.group(1)) if timestamp_match else datetime.now()
                
                # Extract log level
                level_match = re.search(r'\b(TRACE|DEBUG|INFO|WARN|ERROR|FATAL)\b', line)
                level_str = level_match.group(1) if level_match else "INFO"
                level = LogLevel(level_str.lower())
                
                # Extract message (everything after log level and thread info)
                message_match = re.search(r'\b(?:TRACE|DEBUG|INFO|WARN|ERROR|FATAL)\b.*?\](.*)', line)
                message = message_match.group(1).strip() if message_match else line
                
                # Create log entry
                entry = LogEntry(
                    entry_id=entry_id,
                    timestamp=timestamp,
                    level=level,
                    message=message,
                    source=pod.name,
                    namespace=pod.namespace,
                    raw_message=line,
                    is_error=level in [LogLevel.ERROR, LogLevel.FATAL],
                    is_warning=level == LogLevel.WARN
                )
                
                # Classify and extract additional information
                self._classify_log_entry(entry)
                
                parsed_entries.append(entry)
                
            except Exception as e:
                # Create fallback entry for unparseable logs
                fallback_entry = LogEntry(
                    entry_id=f"log_{pod.name}_{i}_fallback",
                    timestamp=datetime.now(),
                    level=LogLevel.INFO,
                    message=line,
                    source=pod.name,
                    namespace=pod.namespace,
                    raw_message=line,
                    parsed_successfully=False
                )
                parsed_entries.append(fallback_entry)
        
        return parsed_entries
    
    def _classify_log_entry(self, entry: LogEntry) -> None:
        """Classify log entry and extract structured information."""
        message_lower = entry.message.lower()
        
        # Determine category
        if any(term in message_lower for term in ["connection", "network", "socket", "timeout"]):
            entry.category = LogCategory.NETWORK
        elif any(term in message_lower for term in ["security", "auth", "unauthorized", "forbidden"]):
            entry.category = LogCategory.SECURITY
        elif any(term in message_lower for term in ["memory", "cpu", "performance", "response time"]):
            entry.category = LogCategory.PERFORMANCE
        elif any(term in message_lower for term in ["deploy", "start", "stop", "restart"]):
            entry.category = LogCategory.DEPLOYMENT
        elif any(term in message_lower for term in ["system", "kernel", "disk", "filesystem"]):
            entry.category = LogCategory.SYSTEM
        else:
            entry.category = LogCategory.APPLICATION
        
        # Extract request ID
        request_id_match = re.search(r'request[_-]?id[:\s]+([a-zA-Z0-9-]+)', entry.message, re.IGNORECASE)
        if request_id_match:
            entry.request_id = request_id_match.group(1)
        
        # Extract user ID
        user_id_match = re.search(r'user[_-]?id[:\s]+([a-zA-Z0-9-]+)', entry.message, re.IGNORECASE)
        if user_id_match:
            entry.user_id = user_id_match.group(1)
        
        # Calculate severity score
        if entry.level == LogLevel.FATAL:
            entry.severity_score = 10.0
        elif entry.level == LogLevel.ERROR:
            entry.severity_score = 8.0
        elif entry.level == LogLevel.WARN:
            entry.severity_score = 5.0
        elif entry.level == LogLevel.INFO:
            entry.severity_score = 2.0
        else:
            entry.severity_score = 1.0
        
        # Add tags based on content
        if "exception" in message_lower or "error" in message_lower:
            entry.tags.append("exception")
        if "timeout" in message_lower:
            entry.tags.append("timeout")
        if "memory" in message_lower:
            entry.tags.append("memory")
        if "performance" in message_lower or "slow" in message_lower:
            entry.tags.append("performance")
    
    def _match_log_patterns(self, log_entries: List[LogEntry], analysis_result: LogAnalysisResult) -> None:
        """Match log entries against known patterns."""
        for entry in log_entries:
            for pattern in self.log_patterns:
                if pattern.regex.search(entry.message):
                    pattern_name = pattern.name
                    if pattern_name not in analysis_result.patterns_matched:
                        analysis_result.patterns_matched[pattern_name] = 0
                    analysis_result.patterns_matched[pattern_name] += 1
                    self.patterns_matched += 1
                    
                    # Update entry classification based on pattern
                    if pattern.is_error_pattern and not entry.is_error:
                        entry.is_error = True
                        analysis_result.error_entries += 1
                        analysis_result.info_entries -= 1
                    
                    entry.severity_score = max(entry.severity_score, pattern.severity)
    
    async def _detect_log_anomalies(self, log_entries: List[LogEntry], analysis_result: LogAnalysisResult) -> None:
        """Detect anomalies in log patterns."""
        # Error rate spike detection
        await self._detect_error_spikes(log_entries, analysis_result)
        
        # Performance degradation detection
        await self._detect_performance_anomalies(log_entries, analysis_result)
        
        # Unusual pattern detection
        await self._detect_unusual_patterns(log_entries, analysis_result)
        
        # Security threat detection
        await self._detect_security_threats(log_entries, analysis_result)
        
        # Update statistics
        self.anomalies_detected += len(analysis_result.anomalies)
    
    async def _detect_error_spikes(self, log_entries: List[LogEntry], analysis_result: LogAnalysisResult) -> None:
        """Detect error rate spikes."""
        if analysis_result.total_entries == 0:
            return
        
        error_rate = (analysis_result.error_entries / analysis_result.total_entries) * 100
        
        if error_rate > self.error_rate_threshold:
            anomaly = LogAnomaly(
                anomaly_id=f"error_spike_{int(datetime.now().timestamp() * 1000)}",
                anomaly_type=AnomalyType.ERROR_SPIKE,
                severity="high" if error_rate > 15 else "medium",
                confidence_score=min(1.0, error_rate / 20.0),
                description=f"Error rate spike detected: {error_rate:.1f}% (threshold: {self.error_rate_threshold}%)",
                affected_resources=list(set([entry.source for entry in log_entries if entry.is_error])),
                log_entries=[entry for entry in log_entries if entry.is_error][:10],
                error_rate_increase=error_rate - self.error_rate_threshold,
                immediate_actions=[
                    "Investigate recent deployments or changes",
                    "Check application health endpoints",
                    "Review error logs for common patterns"
                ],
                resolution_steps=[
                    "Identify root cause of increased error rate",
                    "Consider rollback if related to recent deployment",
                    "Scale up resources if errors are capacity-related"
                ]
            )
            analysis_result.anomalies.append(anomaly)
            self.known_anomalies[anomaly.anomaly_id] = anomaly
    
    async def _detect_performance_anomalies(self, log_entries: List[LogEntry], analysis_result: LogAnalysisResult) -> None:
        """Detect performance degradation anomalies."""
        performance_logs = [
            entry for entry in log_entries 
            if entry.category == LogCategory.PERFORMANCE or "performance" in entry.tags
        ]
        
        if len(performance_logs) > 10:  # Significant number of performance logs
            anomaly = LogAnomaly(
                anomaly_id=f"performance_anomaly_{int(datetime.now().timestamp() * 1000)}",
                anomaly_type=AnomalyType.PERFORMANCE_DEGRADATION,
                severity="medium",
                confidence_score=0.7,
                description=f"Performance degradation detected: {len(performance_logs)} performance-related log entries",
                affected_resources=list(set([entry.source for entry in performance_logs])),
                log_entries=performance_logs[:5],
                immediate_actions=[
                    "Check resource utilization (CPU, memory)",
                    "Review application performance metrics",
                    "Identify performance bottlenecks"
                ],
                resolution_steps=[
                    "Optimize slow queries or operations",
                    "Scale resources if needed",
                    "Review and tune application configuration"
                ]
            )
            analysis_result.anomalies.append(anomaly)
    
    async def _detect_unusual_patterns(self, log_entries: List[LogEntry], analysis_result: LogAnalysisResult) -> None:
        """Detect unusual log patterns."""
        # Look for repeated error messages
        error_messages = {}
        for entry in log_entries:
            if entry.is_error:
                msg_key = entry.message[:100]  # First 100 characters
                if msg_key not in error_messages:
                    error_messages[msg_key] = []
                error_messages[msg_key].append(entry)
        
        # Detect patterns with high frequency
        for msg_key, entries in error_messages.items():
            if len(entries) > 5:  # Same error message repeated more than 5 times
                anomaly = LogAnomaly(
                    anomaly_id=f"unusual_pattern_{hash(msg_key) % 10000}",
                    anomaly_type=AnomalyType.UNUSUAL_PATTERN,
                    severity="medium",
                    confidence_score=0.8,
                    description=f"Repeated error pattern detected: '{msg_key[:50]}...' occurred {len(entries)} times",
                    affected_resources=list(set([entry.source for entry in entries])),
                    log_entries=entries[:3],
                    frequency=len(entries),
                    immediate_actions=[
                        "Investigate the root cause of repeated errors",
                        "Check if this is a configuration issue",
                        "Review recent changes that might cause this pattern"
                    ]
                )
                analysis_result.anomalies.append(anomaly)
    
    async def _detect_security_threats(self, log_entries: List[LogEntry], analysis_result: LogAnalysisResult) -> None:
        """Detect potential security threats in logs."""
        security_logs = [
            entry for entry in log_entries 
            if entry.category == LogCategory.SECURITY or 
            any(term in entry.message.lower() for term in ["unauthorized", "forbidden", "attack", "intrusion"])
        ]
        
        if security_logs:
            anomaly = LogAnomaly(
                anomaly_id=f"security_threat_{int(datetime.now().timestamp() * 1000)}",
                anomaly_type=AnomalyType.SECURITY_THREAT,
                severity="high",
                confidence_score=0.9,
                description=f"Potential security threats detected in {len(security_logs)} log entries",
                affected_resources=list(set([entry.source for entry in security_logs])),
                log_entries=security_logs[:5],
                immediate_actions=[
                    "Review security logs immediately",
                    "Check for unauthorized access attempts",
                    "Verify application security configurations"
                ],
                resolution_steps=[
                    "Implement additional security measures",
                    "Update access controls and authentication",
                    "Monitor for further security incidents"
                ]
            )
            analysis_result.anomalies.append(anomaly)
    
    def _analyze_performance_trends(self, log_entries: List[LogEntry], analysis_result: LogAnalysisResult) -> None:
        """Analyze performance trends from log entries."""
        # Extract performance metrics from logs
        response_times = []
        memory_usage = []
        
        for entry in log_entries:
            # Extract response times
            response_time_match = re.search(r'response time[:\s]+(\d+)ms', entry.message, re.IGNORECASE)
            if response_time_match:
                response_times.append(int(response_time_match.group(1)))
            
            # Extract memory usage
            memory_match = re.search(r'memory usage[:\s]+(\d+)%', entry.message, re.IGNORECASE)
            if memory_match:
                memory_usage.append(int(memory_match.group(1)))
        
        # Calculate performance insights
        performance_insights = {}
        
        if response_times:
            avg_response_time = sum(response_times) / len(response_times)
            max_response_time = max(response_times)
            performance_insights["average_response_time_ms"] = avg_response_time
            performance_insights["max_response_time_ms"] = max_response_time
            performance_insights["slow_requests"] = len([rt for rt in response_times if rt > 1000])
        
        if memory_usage:
            avg_memory = sum(memory_usage) / len(memory_usage)
            max_memory = max(memory_usage)
            performance_insights["average_memory_usage_percent"] = avg_memory
            performance_insights["max_memory_usage_percent"] = max_memory
            performance_insights["high_memory_incidents"] = len([mu for mu in memory_usage if mu > 80])
        
        analysis_result.performance_insights = performance_insights
    
    def _analyze_resource_logs(
        self, 
        log_entries: List[LogEntry], 
        pods: List[PodInfo], 
        analysis_result: LogAnalysisResult
    ) -> None:
        """Analyze logs per resource (pod)."""
        for pod in pods:
            pod_logs = [entry for entry in log_entries if entry.source == pod.name]
            
            if not pod_logs:
                continue
            
            pod_analysis = {
                "total_logs": len(pod_logs),
                "error_logs": len([log for log in pod_logs if log.is_error]),
                "warning_logs": len([log for log in pod_logs if log.is_warning]),
                "error_rate": (len([log for log in pod_logs if log.is_error]) / len(pod_logs)) * 100,
                "most_common_errors": {},
                "log_categories": {}
            }
            
            # Analyze error patterns
            error_messages = {}
            for log in pod_logs:
                if log.is_error:
                    msg_key = log.message[:50]  # First 50 characters
                    if msg_key not in error_messages:
                        error_messages[msg_key] = 0
                    error_messages[msg_key] += 1
            
            # Get top 3 error messages
            sorted_errors = sorted(error_messages.items(), key=lambda x: x[1], reverse=True)
            pod_analysis["most_common_errors"] = dict(sorted_errors[:3])
            
            # Analyze log categories
            category_counts = {}
            for log in pod_logs:
                category = log.category.value
                if category not in category_counts:
                    category_counts[category] = 0
                category_counts[category] += 1
            
            pod_analysis["log_categories"] = category_counts
            
            analysis_result.resource_analysis[pod.name] = pod_analysis
    
    def _generate_analysis_recommendations(self, analysis_result: LogAnalysisResult) -> None:
        """Generate recommendations based on analysis results."""
        # Critical issues
        critical_anomalies = [a for a in analysis_result.anomalies if a.severity == "critical"]
        high_anomalies = [a for a in analysis_result.anomalies if a.severity == "high"]
        
        if critical_anomalies:
            analysis_result.critical_issues.append(
                f"CRITICAL: {len(critical_anomalies)} critical anomalies detected requiring immediate attention"
            )
        
        if high_anomalies:
            analysis_result.critical_issues.append(
                f"HIGH: {len(high_anomalies)} high-severity issues requiring prompt resolution"
            )
        
        # Error rate recommendations
        if analysis_result.total_entries > 0:
            error_rate = (analysis_result.error_entries / analysis_result.total_entries) * 100
            if error_rate > 10:
                analysis_result.critical_issues.append(
                    f"High error rate detected: {error_rate:.1f}% - investigate deployment health"
                )
        
        # Optimization opportunities
        if "performance" in analysis_result.patterns_matched:
            analysis_result.optimization_opportunities.append(
                "Performance issues detected - consider resource scaling or optimization"
            )
        
        if analysis_result.performance_insights.get("slow_requests", 0) > 10:
            analysis_result.optimization_opportunities.append(
                "Multiple slow requests detected - optimize application performance"
            )
        
        # Monitoring recommendations
        if len(analysis_result.anomalies) > 0:
            analysis_result.monitoring_recommendations.append(
                "Set up automated alerting for detected anomaly patterns"
            )
        
        if analysis_result.error_entries > 0:
            analysis_result.monitoring_recommendations.append(
                "Implement error rate monitoring with appropriate thresholds"
            )
    
    def _initialize_log_patterns(self) -> List[LogPattern]:
        """Initialize predefined log patterns."""
        patterns = []
        
        # Error patterns
        patterns.append(LogPattern(
            pattern_id="connection_refused",
            name="Connection Refused",
            regex=re.compile(r"connection refused|connection reset|connection timeout", re.IGNORECASE),
            category=LogCategory.NETWORK,
            severity=8.0,
            description="Network connection issues detected",
            is_error_pattern=True,
            recommended_actions=["Check network connectivity", "Verify service endpoints"]
        ))
        
        patterns.append(LogPattern(
            pattern_id="out_of_memory",
            name="Out of Memory",
            regex=re.compile(r"out of memory|memory exhausted|heap space", re.IGNORECASE),
            category=LogCategory.SYSTEM,
            severity=9.0,
            description="Memory exhaustion detected",
            is_error_pattern=True,
            recommended_actions=["Increase memory limits", "Optimize memory usage"],
            escalation_required=True
        ))
        
        # Performance patterns
        patterns.append(LogPattern(
            pattern_id="slow_query",
            name="Slow Query",
            regex=re.compile(r"slow query|query timeout|database timeout", re.IGNORECASE),
            category=LogCategory.PERFORMANCE,
            severity=6.0,
            description="Database performance issues detected",
            is_performance_pattern=True,
            recommended_actions=["Optimize database queries", "Check database performance"]
        ))
        
        # Security patterns
        patterns.append(LogPattern(
            pattern_id="unauthorized_access",
            name="Unauthorized Access",
            regex=re.compile(r"unauthorized|forbidden|access denied|authentication failed", re.IGNORECASE),
            category=LogCategory.SECURITY,
            severity=7.0,
            description="Security access issues detected",
            is_security_pattern=True,
            recommended_actions=["Review access controls", "Check authentication configuration"],
            escalation_required=True
        ))
        
        return patterns
    
    def create_log_analysis_plan(
        self,
        analysis_result: LogAnalysisResult,
        application_name: str,
        namespace: str
    ) -> K8sPlan:
        """Create log analysis and troubleshooting plan.
        
        Args:
            analysis_result: Log analysis results
            application_name: Application name
            namespace: Target namespace
            
        Returns:
            Executable K8s plan for log-based troubleshooting
        """
        plan_id = f"log_analysis_plan_{analysis_result.analysis_id}"
        
        # Build troubleshooting steps based on findings
        steps = []
        kubectl_commands = []
        
        # Log collection steps
        steps.append({
            "description": f"Collect recent logs from {application_name} pods",
            "command": f"kubectl logs -l app={application_name} -n {namespace} --tail=100",
            "risk_level": "low"
        })
        kubectl_commands.append(f"kubectl logs -l app={application_name} -n {namespace} --tail=100")
        
        # Error investigation steps
        if analysis_result.error_entries > 0:
            steps.append({
                "description": f"Filter and analyze error logs from {application_name}",
                "command": f"kubectl logs -l app={application_name} -n {namespace} | grep -i error",
                "risk_level": "low"
            })
            kubectl_commands.append(f"kubectl logs -l app={application_name} -n {namespace}")
        
        # Anomaly-specific steps
        for anomaly in analysis_result.anomalies:
            if anomaly.severity in ["critical", "high"]:
                steps.append({
                    "description": f"Investigate {anomaly.anomaly_type.value}: {anomaly.description}",
                    "command": f"kubectl get pods -l app={application_name} -n {namespace} -o wide",
                    "risk_level": "low"
                })
                kubectl_commands.append(f"kubectl get pods -l app={application_name} -n {namespace} -o wide")
        
        # Performance analysis steps
        if analysis_result.performance_insights:
            steps.append({
                "description": f"Analyze resource usage for {application_name}",
                "command": f"kubectl top pods -l app={application_name} -n {namespace}",
                "risk_level": "low"
            })
            kubectl_commands.append(f"kubectl top pods -l app={application_name} -n {namespace}")
        
        # Default troubleshooting step
        if not steps:
            steps.append({
                "description": f"General health check for {application_name}",
                "command": f"kubectl get pods,services -l app={application_name} -n {namespace}",
                "risk_level": "low"
            })
            kubectl_commands.append(f"kubectl get pods,services -l app={application_name} -n {namespace}")
        
        # Determine priority based on findings
        priority = "high" if analysis_result.critical_issues else "medium"
        if any(a.severity == "critical" for a in analysis_result.anomalies):
            priority = "high"
        
        return K8sPlan(
            plan_id=plan_id,
            plan_type=PlanType.TROUBLESHOOTING,
            title=f"Log Analysis Troubleshooting Plan - {application_name}",
            description=f"Troubleshooting plan based on log analysis results. "
                       f"Found {len(analysis_result.anomalies)} anomalies, "
                       f"{analysis_result.error_entries} errors, "
                       f"and {analysis_result.warning_entries} warnings in {analysis_result.total_entries} log entries.",
            target_resources=[application_name],
            affected_namespaces=[namespace],
            estimated_execution_time=len(steps) * 30,
            steps=steps,
            kubectl_commands=kubectl_commands,
            business_context={
                "analysis_id": analysis_result.analysis_id,
                "error_rate": f"{(analysis_result.error_entries / max(1, analysis_result.total_entries)) * 100:.1f}%",
                "anomalies_detected": len(analysis_result.anomalies),
                "critical_issues": len(analysis_result.critical_issues)
            },
            technical_context={
                "namespace": namespace,
                "total_log_entries": analysis_result.total_entries,
                "analysis_period": str(analysis_result.analyzed_period),
                "patterns_matched": list(analysis_result.patterns_matched.keys())
            },
            priority=priority
        )
    
    def get_analysis_history(self, limit: int = 10) -> List[LogAnalysisResult]:
        """Get recent log analysis history."""
        return self.recent_analyses[-limit:] if self.recent_analyses else []
    
    def get_log_analyzer_stats(self) -> Dict[str, Any]:
        """Get log analyzer statistics."""
        return {
            "logs_analyzed": self.logs_analyzed,
            "anomalies_detected": self.anomalies_detected,
            "patterns_matched": self.patterns_matched,
            "deployments_analyzed": self.deployments_analyzed,
            "analyzer_configuration": {
                "max_log_entries": self.max_log_entries,
                "analysis_window_minutes": self.analysis_window_minutes,
                "anomaly_detection_threshold": self.anomaly_detection_threshold,
                "error_rate_threshold": self.error_rate_threshold
            },
            "pattern_library": {
                "predefined_patterns": len(self.log_patterns),
                "custom_patterns": len(self.custom_patterns)
            },
            "recent_analyses": len(self.recent_analyses),
            "known_anomalies": len(self.known_anomalies)
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check of the log analyzer."""
        try:
            return {
                "status": "healthy",
                "component": "LogAnalyzer",
                "logs_analyzed": self.logs_analyzed,
                "last_check": datetime.now().isoformat(),
                "pattern_library_ready": len(self.log_patterns) > 0,
                "analysis_capabilities": {
                    "anomaly_detection": True,
                    "pattern_matching": True,
                    "performance_analysis": True,
                    "security_threat_detection": True
                },
                "configuration": {
                    "max_log_entries": self.max_log_entries,
                    "analysis_window_minutes": self.analysis_window_minutes,
                    "error_rate_threshold": self.error_rate_threshold
                },
                "ready": True
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "component": "LogAnalyzer",
                "error": str(e),
                "ready": False
            }