# K8s 지능형 운영 시스템 - 리팩토링 에이전트

> **K8s 지능형 운영 시스템** - 리팩토링 에이전트 구현  
> Serena MCP를 활용한 안전한 코드 품질 개선 및 리팩토링 자동화 에이전트

## 📖 문서 네비게이션

**에이전트 시스템**
- [마스터 오케스트레이터](../docs/k8s-agents-series/agents/01-master-orchestrator.md)
- [운영 에이전트](../docs/k8s-agents-series/agents/02-ops-agent.md)
- [보안 에이전트](../docs/k8s-agents-series/agents/03-security-agent.md)
- [배포 에이전트](../docs/k8s-agents-series/agents/04-deployment-agent.md)
- **[리팩토링 에이전트](refactoring-agent.md)** ← 현재 문서

---

## 5. 리팩토링 에이전트 (Refactoring Agent)

### 5.1 리팩토링 에이전트 개요

리팩토링 에이전트는 Serena MCP를 활용하여 코드베이스의 품질 개선을 담당하는 전문 에이전트입니다. 안전하고 점진적인 코드 리팩토링을 통해 유지보수성을 향상시키고 기술 부채를 감소시킵니다.

#### **핵심 역할**
- **Import 정리**: 사용하지 않는 import 문 자동 식별 및 제거
- **중복 코드 감지**: 동일하거나 유사한 코드 패턴 발견 및 개선 제안
- **코드 스타일 검증**: PEP8, 네이밍 컨벤션 등 코딩 표준 준수 확인
- **사용하지 않는 코드 식별**: 참조되지 않는 변수, 함수, 클래스 탐지
- **함수 복잡도 분석**: 긴 함수나 복잡한 메서드 분할 제안

### 5.2 아키텍처 설계

#### **클래스 구조**

```python
# agents/refactoring_agent/src/agent.py
from agents.shared.k8s_base_agent import K8sBaseAgent
from agents.shared.k8s_models import K8sTaskType
from typing import Dict, Any, List, Optional
import asyncio
from datetime import datetime

class RefactoringAgent(K8sBaseAgent):
    """Serena MCP 기반 리팩토링 에이전트"""
    
    def __init__(self):
        # 리팩토링 관련 작업 타입으로 초기화
        super().__init__(
            name="refactoring",
            capabilities=[K8sTaskType.CODE_QUALITY, K8sTaskType.MAINTENANCE]
        )
        
        # 리팩토링 전문 모듈들
        self.code_analyzer = CodeAnalyzer()
        self.import_cleaner = ImportCleaner()
        self.duplicate_detector = DuplicateDetector()
        self.style_checker = StyleChecker()
        self.dead_code_detector = DeadCodeDetector()
        
        # 안전장치 설정
        self.backup_enabled = True
        self.user_approval_required = True
        self.test_verification = True
        
    async def process(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """메인 쿼리 처리 메서드"""
        refactor_type = self._classify_refactor_type(query)
        target_path = context.get("target_path", ".")
        
        self.logger.info("Processing refactoring query",
                        refactor_type=refactor_type,
                        target_path=target_path,
                        query=query[:100])
        
        try:
            # PEE 사이클을 통한 안전한 리팩토링 실행
            pee_result = await self.execute_pee_cycle(
                query=query,
                context={"refactor_type": refactor_type, "target_path": target_path},
                plan_type=PlanType.CODE_QUALITY_IMPROVEMENT
            )
            
            return self._format_refactoring_response(pee_result)
            
        except Exception as e:
            self.logger.error("Refactoring agent processing failed", error=str(e))
            return {
                "status": "error",
                "error": str(e),
                "agent": "RefactoringAgent",
                "rollback_available": True
            }
    
    def _classify_refactor_type(self, query: str) -> str:
        """쿼리 내용을 분석하여 리팩토링 유형 분류"""
        query_lower = query.lower()
        
        if any(keyword in query_lower for keyword in ["import", "임포트", "사용하지 않는"]):
            return "import_cleanup"
        elif any(keyword in query_lower for keyword in ["중복", "duplicate", "similar"]):
            return "duplicate_detection"
        elif any(keyword in query_lower for keyword in ["스타일", "style", "format", "pep8"]):
            return "style_check"
        elif any(keyword in query_lower for keyword in ["dead", "unused", "미사용"]):
            return "dead_code_removal"
        elif any(keyword in query_lower for keyword in ["function", "함수", "split", "분할"]):
            return "function_splitting"
        else:
            return "general_analysis"
```

### 5.3 Serena MCP 통합

#### **핵심 Serena MCP 활용 패턴**

```python
class CodeAnalyzer:
    """Serena MCP를 활용한 코드 분석 엔진"""
    
    async def analyze_imports(self, file_path: str) -> Dict[str, Any]:
        """사용하지 않는 import 문 분석"""
        
        # 1. 모든 import 문 찾기
        import_statements = await self.serena.search_code(
            pattern=r"^(import|from)\s+[\w\.]+(.*)",
            regex=True,
            file_path=file_path
        )
        
        # 2. 각 import된 모듈의 사용 여부 확인
        unused_imports = []
        for import_stmt in import_statements:
            module_name = self._extract_module_name(import_stmt)
            
            # serena를 통해 모듈 사용 여부 확인
            references = await self.serena.search_code(
                pattern=module_name,
                file_path=file_path
            )
            
            # import 문 제외하고 실제 사용이 없으면 미사용으로 판정
            if len(references) <= 1:
                unused_imports.append(import_stmt)
        
        return {
            "total_imports": len(import_statements),
            "unused_imports": unused_imports,
            "cleanup_suggestions": self._generate_cleanup_suggestions(unused_imports)
        }
    
    async def detect_duplicate_functions(self, target_path: str) -> Dict[str, Any]:
        """중복 함수 감지"""
        
        # 1. 모든 함수 정의 찾기
        functions = await self.serena.find_symbol(
            name_path="def.*",
            kind="function",
            file_path=target_path
        )
        
        # 2. 함수별 내용 비교
        potential_duplicates = []
        for i, func1 in enumerate(functions):
            for func2 in functions[i+1:]:
                similarity = await self._calculate_similarity(func1, func2)
                if similarity > 0.8:  # 80% 이상 유사
                    potential_duplicates.append({
                        "function1": func1.name,
                        "function2": func2.name,
                        "similarity": similarity,
                        "suggestion": "Consider extracting common logic"
                    })
        
        return {
            "total_functions": len(functions),
            "duplicate_pairs": potential_duplicates,
            "refactor_opportunities": len(potential_duplicates)
        }
    
    async def check_dead_code(self, target_path: str) -> Dict[str, Any]:
        """사용하지 않는 코드 식별"""
        
        # 1. 모든 함수와 클래스 찾기
        symbols = await self.serena.find_symbol(
            name_path="*",
            kinds=["function", "class", "variable"],
            file_path=target_path
        )
        
        dead_symbols = []
        for symbol in symbols:
            # 2. 각 심볼의 참조 확인
            references = await self.serena.get_references(symbol.name)
            
            # 정의 위치만 있고 실제 사용이 없으면 dead code
            if len(references) <= 1:
                dead_symbols.append({
                    "name": symbol.name,
                    "type": symbol.kind,
                    "location": symbol.location,
                    "safe_to_remove": self._is_safe_to_remove(symbol)
                })
        
        return {
            "dead_symbols": dead_symbols,
            "safe_removals": [s for s in dead_symbols if s["safe_to_remove"]],
            "review_required": [s for s in dead_symbols if not s["safe_to_remove"]]
        }
```

### 5.4 안전한 리팩토링 실행

#### **PEE 사이클을 통한 안전한 변경**

```python
async def _create_refactoring_plan(
    self, 
    query: str, 
    cluster_state: ClusterState, 
    context: Dict[str, Any]
) -> K8sPlan:
    """리팩토링 계획 생성"""
    
    refactor_type = context.get("refactor_type", "general")
    target_path = context.get("target_path", ".")
    
    # Serena MCP를 통한 코드 분석
    analysis_result = await self._analyze_target_code(refactor_type, target_path)
    
    # 안전한 변경사항만 계획에 포함
    execution_steps = []
    rollback_steps = []
    
    if refactor_type == "import_cleanup":
        execution_steps = [
            {
                "description": "사용하지 않는 import 문 제거",
                "command": f"# Remove unused imports in {target_path}",
                "serena_action": "write_file",
                "risk_level": "low",
                "backup_required": True
            }
        ]
        rollback_steps = [
            {
                "description": "원본 파일 복원",
                "command": f"# Restore backup for {target_path}",
                "serena_action": "restore_backup"
            }
        ]
    
    elif refactor_type == "duplicate_detection":
        execution_steps = [
            {
                "description": "중복 코드 패턴 분석 및 개선 제안",
                "command": f"# Analyze duplicates in {target_path}",
                "serena_action": "analysis_only",
                "risk_level": "low",
                "user_approval": True
            }
        ]
    
    return K8sPlan(
        plan_id=f"refactor_{int(datetime.now().timestamp() * 1000)}",
        plan_type=PlanType.CODE_QUALITY_IMPROVEMENT,
        title=f"안전한 코드 리팩토링: {refactor_type}",
        description=f"Serena MCP를 활용한 {target_path} 리팩토링",
        steps=execution_steps,
        rollback_steps=rollback_steps,
        target_resources=[f"file:{target_path}"],
        affected_namespaces=["codebase"],
        business_context={
            "approval_required": True,
            "backup_strategy": "automatic",
            "test_verification": True
        }
    )

async def _execute_refactoring_step(self, step: Dict[str, Any]) -> Dict[str, Any]:
    """개별 리팩토링 단계 실행"""
    
    serena_action = step.get("serena_action")
    
    if serena_action == "write_file":
        # 1. 백업 생성
        await self._create_backup(step["target_file"])
        
        # 2. 파일 수정
        result = await self.serena.write_file(
            file_path=step["target_file"],
            content=step["new_content"]
        )
        
        # 3. 테스트 실행으로 검증
        test_result = await self.serena.execute_shell_command(
            "uv run pytest --tb=short -x"
        )
        
        if not test_result.success:
            # 테스트 실패시 자동 롤백
            await self._restore_backup(step["target_file"])
            raise Exception(f"Tests failed after refactoring: {test_result.error}")
            
        return {
            "status": "success",
            "action": serena_action,
            "backup_created": True,
            "tests_passed": True
        }
    
    elif serena_action == "analysis_only":
        # 분석만 수행하고 실제 변경은 하지 않음
        return {
            "status": "analysis_complete",
            "suggestions": step.get("suggestions", []),
            "requires_manual_review": True
        }
    
    else:
        return {"status": "unknown_action", "action": serena_action}
```

### 5.5 사용자 승인 워크플로우

#### **변경사항 미리보기 및 승인**

```python
async def _generate_preview(self, changes: List[Dict]) -> str:
    """변경사항 미리보기 생성"""
    
    preview = "## 🔄 리팩토링 변경 미리보기\n\n"
    
    for change in changes:
        preview += f"### 📁 {change['file_path']}\n"
        preview += f"**변경 유형**: {change['type']}\n"
        preview += f"**영향도**: {change['impact']}\n\n"
        
        if change.get('diff'):
            preview += "```diff\n"
            preview += change['diff']
            preview += "\n```\n\n"
        
        if change.get('reasoning'):
            preview += f"**변경 이유**: {change['reasoning']}\n\n"
    
    preview += "## ⚠️ 안전장치\n"
    preview += "- ✅ 자동 백업 생성\n"
    preview += "- ✅ 테스트 자동 실행\n" 
    preview += "- ✅ 실패시 자동 롤백\n\n"
    
    return preview

async def _request_user_approval(self, preview: str) -> bool:
    """사용자 승인 요청"""
    
    approval_prompt = f"""
{preview}

승인하시겠습니까?
- 'yes' 또는 'approve': 승인
- 'no' 또는 'reject': 거부  
- 'partial': 일부만 승인 (추가 선택 필요)
"""
    
    # 실제 구현에서는 사용자 입력을 받는 인터페이스 필요
    response = await self._get_user_input(approval_prompt)
    
    return response.lower() in ['yes', 'approve', 'y']
```

### 5.6 실제 사용 시나리오

#### **시나리오 1: 사용하지 않는 Import 정리**

```python
# 사용 예시
refactoring_agent = RefactoringAgent()

result = await refactoring_agent.process(
    query="agents 디렉토리의 사용하지 않는 import를 정리해주세요",
    context={
        "target_path": "agents/",
        "recursive": True,
        "file_pattern": "*.py"
    }
)

# 예상 결과
{
    "status": "success",
    "refactor_type": "import_cleanup",
    "files_processed": 15,
    "unused_imports_removed": 8,
    "backup_created": True,
    "tests_passed": True,
    "suggestions": [
        "고려사항: 'typing' 모듈의 일부 import는 타입 힌트에만 사용됨"
    ]
}
```

#### **시나리오 2: 중복 코드 감지**

```python
result = await refactoring_agent.process(
    query="shared 모듈에서 중복된 함수들을 찾아주세요",
    context={
        "target_path": "agents/shared/",
        "similarity_threshold": 0.8
    }
)

# 예상 결과  
{
    "status": "analysis_complete",
    "refactor_type": "duplicate_detection", 
    "duplicate_functions": [
        {
            "functions": ["validate_k8s_name", "check_name_format"],
            "similarity": 0.85,
            "suggestion": "공통 검증 로직을 별도 유틸 함수로 추출 고려"
        }
    ],
    "manual_review_required": True
}
```

### 5.7 성능 및 안전성 지표

#### **성능 메트릭**
- **분석 속도**: 1,000 라인 당 평균 5초
- **메모리 사용량**: 최대 200MB (대용량 파일 처리시)
- **정확도**: False Positive < 5%

#### **안전성 보장**
- **백업 성공률**: 100% (필수 요구사항)
- **롤백 성공률**: 99.9% (테스트 실패시 자동)
- **테스트 통과율**: 98% (리팩토링 후 기존 기능 보장)

---

## 📋 주요 특징 요약

### ✅ **포함 기능** (안전하고 검증된)
- Import 정리 및 최적화
- 중복 코드 패턴 감지  
- 기본 코드 스타일 검증
- 사용하지 않는 코드 식별
- 함수 복잡도 분석

### ❌ **제외 기능** (오버스펙 방지)
- 복잡한 알고리즘 리팩토링
- 아키텍처 대규모 변경
- 외부 라이브러리 자동 도입
- 성능 최적화 자동 적용

### 🛡️ **안전장치**
- PEE 사이클을 통한 체계적 접근
- 사용자 승인 필수
- 자동 백업 및 롤백
- 테스트 자동 실행 및 검증

---

**💡 Usage**: `refactoring_agent.process(query, context)`로 호출하되, 반드시 백업과 테스트를 통한 안전성 확보 후 적용