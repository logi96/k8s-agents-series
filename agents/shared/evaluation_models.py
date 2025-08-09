"""Evaluation Models for Flash LLM Evaluator.

Data models and structures used by the Flash LLM Evaluator 
for intelligent plan evaluation in the PEE cycle.

Phase 1.2: Core component for Plan-Evaluate-Execute decision making.
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Union


class EvaluationDimension(Enum):
    """Evaluation dimensions for plan assessment."""
    SAFETY = "safety"
    EFFECTIVENESS = "effectiveness"
    TIMING = "timing"
    IMPACT = "impact"
    COST = "cost"
    COMPLEXITY = "complexity"


class ApprovalStatus(Enum):
    """Plan approval status after evaluation."""
    APPROVED = "approved"
    REJECTED = "rejected"
    CONDITIONAL = "conditional"
    NEEDS_REVISION = "needs_revision"
    REQUIRES_HUMAN = "requires_human"


class RiskLevel(Enum):
    """Risk level assessment."""
    VERY_LOW = "very_low"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TaskComplexity(Enum):
    """Task complexity levels for evaluation."""
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"
    CRITICAL = "critical"


class PlanType(Enum):
    """Types of plans that can be evaluated."""
    PERFORMANCE_OPTIMIZATION = "performance_optimization"
    COST_OPTIMIZATION = "cost_optimization"
    SECURITY_REMEDIATION = "security_remediation"
    DEPLOYMENT = "deployment"
    SCALING = "scaling"
    MAINTENANCE = "maintenance"
    EMERGENCY_RESPONSE = "emergency_response"
    ROLLBACK = "rollback"
    TROUBLESHOOTING = "troubleshooting"
    LOG_ANALYSIS = "log_analysis"
    GENERAL = "general"
    OPERATIONS = "operations"  # Added: Used by OpsAgent fallback plans


@dataclass
class EvaluationCriteria:
    """Criteria for evaluation of a specific plan type."""
    plan_type: PlanType
    safety_weight: float = 0.4
    effectiveness_weight: float = 0.3
    timing_weight: float = 0.2
    impact_weight: float = 0.1
    minimum_approval_score: float = 7.0
    
    # Risk thresholds
    max_acceptable_risk: RiskLevel = RiskLevel.MEDIUM
    require_human_approval_above: RiskLevel = RiskLevel.HIGH
    
    # Time constraints
    max_execution_time_minutes: Optional[int] = None
    peak_time_penalty: float = 0.5  # Score reduction during peak hours
    
    # Business rules
    allow_production_changes: bool = True
    require_rollback_plan: bool = False
    max_affected_resources: Optional[int] = None


@dataclass
class DimensionScore:
    """Score for individual evaluation dimension."""
    dimension: EvaluationDimension
    score: float  # 0-10 scale
    rationale: str
    confidence: float  # 0-1 scale
    risk_factors: List[str] = field(default_factory=list)
    mitigation_suggestions: List[str] = field(default_factory=list)


@dataclass
class K8sPlan:
    """Kubernetes operation plan to be evaluated."""
    plan_id: str
    plan_type: PlanType
    title: str
    description: str
    
    # Plan details
    target_resources: List[str] = field(default_factory=list)
    affected_namespaces: List[str] = field(default_factory=list)
    estimated_execution_time: int = 0  # minutes
    
    # Steps and commands
    steps: List[Dict[str, Any]] = field(default_factory=list)
    kubectl_commands: List[str] = field(default_factory=list)
    rollback_steps: List[Dict[str, Any]] = field(default_factory=list)
    
    # Context and constraints
    business_context: Dict[str, Any] = field(default_factory=dict)
    technical_context: Dict[str, Any] = field(default_factory=dict)
    time_constraints: Dict[str, Any] = field(default_factory=dict)
    
    # Metadata
    created_by: str = "agent"
    created_at: datetime = field(default_factory=datetime.now)
    priority: str = "medium"
    environment: str = "production"


@dataclass
class EvaluationContext:
    """Context information for plan evaluation."""
    current_time: datetime
    cluster_state_summary: Dict[str, Any]
    is_peak_time: bool = False
    is_maintenance_window: bool = False
    recent_changes: List[str] = field(default_factory=list)
    active_incidents: List[str] = field(default_factory=list)
    
    # Business context
    business_hours: bool = True
    sla_requirements: Dict[str, Any] = field(default_factory=dict)
    compliance_requirements: List[str] = field(default_factory=list)
    
    # Technical context
    cluster_health_score: float = 100.0
    resource_utilization: Dict[str, float] = field(default_factory=dict)
    error_rate: float = 0.0
    
    # Historical context
    similar_plan_history: List[Dict[str, Any]] = field(default_factory=list)
    recent_failures: List[str] = field(default_factory=list)


@dataclass
class EvaluationResult:
    """Result of Flash LLM plan evaluation."""
    plan_id: str
    evaluation_id: str
    timestamp: datetime
    
    # Overall assessment
    approval_status: ApprovalStatus
    overall_score: float  # 0-10 scale
    confidence_level: float  # 0-1 scale
    risk_level: RiskLevel
    
    # Dimension scores
    dimension_scores: List[DimensionScore] = field(default_factory=list)
    
    # Decision rationale
    approval_rationale: str = ""
    rejection_reasons: List[str] = field(default_factory=list)
    conditions: List[str] = field(default_factory=list)
    
    # Recommendations
    improvements: List[str] = field(default_factory=list)
    alternative_approaches: List[str] = field(default_factory=list)
    required_preconditions: List[str] = field(default_factory=list)
    
    # Execution guidance
    recommended_timing: Optional[str] = None
    monitoring_requirements: List[str] = field(default_factory=list)
    rollback_triggers: List[str] = field(default_factory=list)
    
    # Metadata
    evaluator_model: str = ""
    evaluation_duration_ms: float = 0.0
    tokens_used: int = 0
    model_version: str = ""

    def is_approved(self) -> bool:
        """Check if plan is approved for execution."""
        return self.approval_status == ApprovalStatus.APPROVED

    def requires_human_approval(self) -> bool:
        """Check if plan requires human approval."""
        return (
            self.approval_status == ApprovalStatus.REQUIRES_HUMAN or
            self.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]
        )

    def get_summary(self) -> Dict[str, Any]:
        """Get summary of evaluation result."""
        return {
            "plan_id": self.plan_id,
            "approval_status": self.approval_status.value,
            "overall_score": f"{self.overall_score:.1f}/10",
            "risk_level": self.risk_level.value,
            "confidence": f"{self.confidence_level * 100:.1f}%",
            "evaluation_time_ms": f"{self.evaluation_duration_ms:.1f}",
            "approved": self.is_approved(),
            "requires_human": self.requires_human_approval(),
            "key_concerns": self.rejection_reasons[:3],
            "conditions": self.conditions[:3],
            "improvements": self.improvements[:3]
        }


@dataclass
class LLMProvider:
    """Configuration for an LLM provider."""
    name: str
    model_name: str
    api_key_env: str
    endpoint: Optional[str] = None
    
    # Performance characteristics
    avg_response_time_ms: float = 2000.0
    max_tokens: int = 1000
    temperature: float = 0.1
    
    # Cost and limits
    cost_per_1k_tokens: float = 0.001
    requests_per_minute: int = 60
    
    # Quality metrics
    accuracy_score: float = 0.9
    consistency_score: float = 0.85
    
    # Status
    is_available: bool = True
    last_health_check: Optional[datetime] = None
    error_rate: float = 0.0


@dataclass
class EvaluationPrompt:
    """Structured prompt for LLM evaluation."""
    system_prompt: str
    evaluation_prompt: str
    output_format: str
    max_tokens: int = 800
    temperature: float = 0.1
    
    def format_prompt(
        self, 
        plan: K8sPlan, 
        context: EvaluationContext,
        criteria: EvaluationCriteria
    ) -> str:
        """Format the complete evaluation prompt."""
        return f"""
{self.system_prompt}

PLAN TO EVALUATE:
Title: {plan.title}
Type: {plan.plan_type.value}
Description: {plan.description}
Target Resources: {', '.join(plan.target_resources) if plan.target_resources else 'None specified'}
Affected Namespaces: {', '.join(plan.affected_namespaces) if plan.affected_namespaces else 'default'}
Estimated Time: {plan.estimated_execution_time} minutes
Priority: {plan.priority}
Environment: {plan.environment}

STEPS:
{self._format_steps(plan.steps)}

KUBECTL COMMANDS:
{self._format_commands(plan.kubectl_commands)}

ROLLBACK PLAN:
{self._format_steps(plan.rollback_steps) if plan.rollback_steps else 'No rollback plan specified'}

CURRENT CONTEXT:
Time: {context.current_time.strftime('%Y-%m-%d %H:%M:%S')}
Peak Time: {'Yes' if context.is_peak_time else 'No'}
Maintenance Window: {'Yes' if context.is_maintenance_window else 'No'}
Business Hours: {'Yes' if context.business_hours else 'No'}
Cluster Health: {context.cluster_health_score:.1f}%
Error Rate: {context.error_rate:.2f}%
Active Incidents: {len(context.active_incidents)}
Recent Changes: {len(context.recent_changes)}

CLUSTER STATE SUMMARY:
{self._format_cluster_state(context.cluster_state_summary)}

EVALUATION CRITERIA:
Plan Type: {criteria.plan_type.value}
Minimum Score Required: {criteria.minimum_approval_score}/10
Max Acceptable Risk: {criteria.max_acceptable_risk.value}
Allow Production Changes: {'Yes' if criteria.allow_production_changes else 'No'}
Require Rollback Plan: {'Yes' if criteria.require_rollback_plan else 'No'}

{self.evaluation_prompt}

{self.output_format}
"""

    def _format_steps(self, steps: List[Dict[str, Any]]) -> str:
        """Format plan steps for prompt."""
        if not steps:
            return "No steps specified"
        
        formatted = []
        for i, step in enumerate(steps, 1):
            description = step.get('description', 'No description')
            command = step.get('command', '')
            risk = step.get('risk_level', 'unknown')
            formatted.append(f"{i}. {description}")
            if command:
                formatted.append(f"   Command: {command}")
            formatted.append(f"   Risk: {risk}")
        
        return '\n'.join(formatted)

    def _format_commands(self, commands: List[str]) -> str:
        """Format kubectl commands for prompt."""
        if not commands:
            return "No kubectl commands specified"
        
        return '\n'.join(f"  {cmd}" for cmd in commands)

    def _format_cluster_state(self, state: Dict[str, Any]) -> str:
        """Format cluster state for prompt."""
        if not state:
            return "No cluster state information available"
        
        formatted = []
        for key, value in state.items():
            formatted.append(f"  {key}: {value}")
        
        return '\n'.join(formatted)


# Predefined evaluation criteria for different plan types
EVALUATION_CRITERIA_TEMPLATES = {
    PlanType.PERFORMANCE_OPTIMIZATION: EvaluationCriteria(
        plan_type=PlanType.PERFORMANCE_OPTIMIZATION,
        safety_weight=0.3,
        effectiveness_weight=0.4,
        timing_weight=0.2,
        impact_weight=0.1,
        minimum_approval_score=6.5,
        max_acceptable_risk=RiskLevel.MEDIUM,
        allow_production_changes=True,
        require_rollback_plan=False,
        max_execution_time_minutes=30
    ),
    
    PlanType.SECURITY_REMEDIATION: EvaluationCriteria(
        plan_type=PlanType.SECURITY_REMEDIATION,
        safety_weight=0.5,
        effectiveness_weight=0.3,
        timing_weight=0.1,
        impact_weight=0.1,
        minimum_approval_score=7.5,
        max_acceptable_risk=RiskLevel.LOW,
        require_human_approval_above=RiskLevel.MEDIUM,
        allow_production_changes=True,
        require_rollback_plan=True,
        max_execution_time_minutes=60
    ),
    
    PlanType.DEPLOYMENT: EvaluationCriteria(
        plan_type=PlanType.DEPLOYMENT,
        safety_weight=0.4,
        effectiveness_weight=0.3,
        timing_weight=0.2,
        impact_weight=0.1,
        minimum_approval_score=7.0,
        max_acceptable_risk=RiskLevel.MEDIUM,
        allow_production_changes=True,
        require_rollback_plan=True,
        max_execution_time_minutes=45
    ),
    
    PlanType.EMERGENCY_RESPONSE: EvaluationCriteria(
        plan_type=PlanType.EMERGENCY_RESPONSE,
        safety_weight=0.2,
        effectiveness_weight=0.5,
        timing_weight=0.3,
        impact_weight=0.0,
        minimum_approval_score=6.0,
        max_acceptable_risk=RiskLevel.HIGH,
        allow_production_changes=True,
        require_rollback_plan=False,
        max_execution_time_minutes=15,
        peak_time_penalty=0.0  # No penalty during emergencies
    ),
    
    PlanType.ROLLBACK: EvaluationCriteria(
        plan_type=PlanType.ROLLBACK,
        safety_weight=0.5,
        effectiveness_weight=0.4,
        timing_weight=0.1,
        impact_weight=0.0,
        minimum_approval_score=5.0,  # Lower threshold for rollbacks
        max_acceptable_risk=RiskLevel.HIGH,
        allow_production_changes=True,
        require_rollback_plan=False,
        max_execution_time_minutes=10,
        peak_time_penalty=0.0  # No penalty for rollbacks
    ),
    
    PlanType.TROUBLESHOOTING: EvaluationCriteria(
        plan_type=PlanType.TROUBLESHOOTING,
        safety_weight=0.4,
        effectiveness_weight=0.3,
        timing_weight=0.2,
        impact_weight=0.1,
        minimum_approval_score=6.0,
        max_acceptable_risk=RiskLevel.MEDIUM,
        allow_production_changes=False,  # Read-only by default
        require_rollback_plan=False,
        max_execution_time_minutes=30
    ),
    
    PlanType.LOG_ANALYSIS: EvaluationCriteria(
        plan_type=PlanType.LOG_ANALYSIS,
        safety_weight=0.1,
        effectiveness_weight=0.6,
        timing_weight=0.2,
        impact_weight=0.1,
        minimum_approval_score=5.5,
        max_acceptable_risk=RiskLevel.LOW,
        allow_production_changes=False,  # Read-only analysis
        require_rollback_plan=False,
        max_execution_time_minutes=20
    )
}


def get_evaluation_criteria(plan_type: PlanType) -> EvaluationCriteria:
    """Get evaluation criteria for a specific plan type."""
    return EVALUATION_CRITERIA_TEMPLATES.get(
        plan_type, 
        EVALUATION_CRITERIA_TEMPLATES[PlanType.PERFORMANCE_OPTIMIZATION]
    )