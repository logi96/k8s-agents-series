# PEE Cycle Migration Plan - Part 2: Implementation & Deployment 🛠️

> **전제조건**: Part 1의 분석 및 아키텍처 설계 완료  
> **구현 기간**: 15일 (3주간)  
> **핵심 목표**: MCP 기반 PLAN + Flash LLM EVALUATE + 자율적 EXECUTE 완전 구현

---

## 🎯 **Part 2 구현 목표 및 성공 기준**

### **PLAN**: 기존 가짜 에이전트를 PEE 사이클 기반 진정한 에이전트로 완전 전환
### **GOAL**: OpsAgent PEE 완성 → SecurityAgent/DeploymentAgent 템플릿 제공
### **METRIC**: PEE 사이클 성공률 95%+, MCP 통합 100%, Flash LLM 평가 3초 이내, 자율 해결률 90%+

---

## 📅 **15일 구현 일정 - 3주간 Sprint**

### **Week 1 (Day 1-5): PEE 엔진 및 MCP 통합**

#### **Day 1-2: PEE 엔진 기반 구조 구축**
```yaml
PEE_엔진_구현:
  ✅ 완료체크: [ ] agents/shared/pee_engine.py 생성
    - PEEEngine 클래스: 핵심 Plan-Evaluate-Execute 사이클
    - async def execute_pee_cycle(query, agent, max_retries=3)
    - 재시도 로직 및 실패 처리 메커니즘
  
  ✅ 완료체크: [ ] agents/shared/pee_models.py 생성
    - PEEPlan, EvaluationResult, ExecutionResult 데이터 모델
    - 직렬화/역직렬화 지원 (JSON)
    - 검증 로직 포함 (pydantic 활용)
  
  ✅ 완료체크: [ ] 기존 K8sBaseAgent 확장
    - agents/shared/k8s_base_agent.py 수정
    - process() 메서드를 PEE 엔진 사용으로 변경
    - PEE 단계별 추상 메서드 추가

파일_변경사항:
  신규_생성: agents/shared/pee_engine.py, pee_models.py
  수정_필요: agents/shared/k8s_base_agent.py
  테스트: tests/unit/shared/test_pee_engine.py

예상_완료: Day 2 오후
중요도: 최고 (모든 에이전트의 기반)
```

#### **Day 3-4: MCP State Collector 완전 구현**
```yaml
MCP_통합_시스템:
  ✅ 완료체크: [ ] agents/shared/mcp_state_collector.py 생성
    - MCPStateCollector 클래스 구현
    - 6개 MCP 서버 병렬 호출 (3초 timeout)
    - 실패 처리 및 부분 데이터 활용 로직
  
  ✅ 완료체크: [ ] agents/shared/cluster_state.py 생성
    - ClusterState 데이터 모델
    - 메트릭, 리소스, 헬스, 에러, 보안, 배포 상태 통합
    - 시계열 데이터 처리 및 트렌드 분석
  
  ✅ 완료체크: [ ] MCP 클라이언트 래퍼 구현
    - mcp_wrappers/*/client.py 파일들 개선
    - 표준화된 인터페이스 및 에러 처리
    - 캐싱 및 재시도 로직 추가

기존_MCP_활용:
  kubernetes_mcp: 리소스 현황, 파드 상태, 네임스페이스 정보
  prometheus_mcp: CPU/Memory/Network 메트릭, 알림 상태 (Phase 2 계획)
  kom_mcp: 클러스터 헬스, 노드 상태, 오퍼레이터 상태
  fluentbit_mcp: 로그 패턴, 에러 분석, 트러블슈팅 정보 (Phase 3 계획)
  kubescape_mcp: 포괄적 보안 스캔, 다중 컴플라이언스 프레임워크 (NSA, MITRE, CIS, PCI-DSS)
  kubernetes_mcp: 배포 상태, 리소스 관리, 스케일링 작업

테스트_시나리오:
  ✅ 완료체크: [ ] 6개 MCP 서버 동시 호출 성공률 95%+
  ✅ 완료체크: [ ] 부분 실패 시 graceful degradation
  ✅ 완료체크: [ ] 응답 시간 3초 이내 달성

예상_완료: Day 4 오후
```

#### **Day 5: Flash LLM Evaluator 구현**
```yaml
Flash_LLM_평가_시스템:
  ✅ 완료체크: [ ] agents/shared/flash_llm_evaluator.py 생성
    - FlashLLMEvaluator 클래스
    - Gemini Flash, Claude Haiku 멀티 제공자 지원
    - 자동 fallback 및 로드 밸런싱
  
  ✅ 완료체크: [ ] 평가 프롬프트 템플릿 시스템
    - agents/shared/evaluation_prompts.py
    - K8s 도메인별 평가 기준 템플릿
    - 상황별 가중치 및 임계값 설정
  
  ✅ 완료체크: [ ] 평가 결과 파싱 및 검증
    - EvaluationResult 파싱 로직
    - 점수 기반 승인/거부 결정
    - 애매한 결과 처리 (재평가 트리거)

성능_기준:
  ✅ 완료체크: [ ] 평균 평가 시간 3초 이하
  ✅ 완료체크: [ ] 평가 일관성 90%+ (동일 계획 반복 시)
  ✅ 완료체크: [ ] 제공자 간 자동 전환 1초 이내

예상_완료: Day 5 오후
```

---

### **Week 2 (Day 6-10): OpsAgent PEE 완전 구현**

#### **Day 6-7: OpsAgent PEE 기반 재구현**
```yaml
K8sOpsAgent_완전_재구현:
  ✅ 완료체크: [ ] agents/ops_agent/k8s_ops_agent.py 완전 새로 구현
    - K8sBaseAgent 상속하여 PEE 사이클 활용
    - K8sTaskType.PERFORMANCE, COST_OPTIMIZATION, SCALING 지원
    - MCP 기반 실시간 분석 능력
  
  도메인별_플래너_구현:
    ✅ 완료체크: [ ] agents/ops_agent/performance_planner.py
      - MCP 데이터 기반 성능 병목 식별
      - CPU/Memory/Network 최적화 계획 수립
      - 예측 분석 및 용량 계획 포함
    
    ✅ 완료체크: [ ] agents/ops_agent/cost_optimizer.py
      - 리소스 사용률 분석 및 rightsizing
      - 유휴 리소스 식별 및 정리 권장
      - ROI 계산 및 비용 절감 예측
    
    ✅ 완료체크: [ ] agents/ops_agent/scaling_advisor.py
      - HPA/VPA 설정 자동 생성
      - 클러스터 오토스케일링 권장
      - 부하 패턴 분석 및 예측

실제_비즈니스_로직:
  성능_분석: CPU/Memory 사용률, 응답시간, 처리량 분석
  병목_식별: 네트워크, 스토리지, 컴퓨팅 리소스 병목 탐지
  최적화_권장: 구체적이고 실행 가능한 최적화 방안 제시
  비용_분석: 리소스 비용 효율성 분석 및 절감 방안

예상_완료: Day 7 오후
```

#### **Day 8-9: PEE 사이클 통합 및 테스트**
```yaml
PEE_사이클_완전_통합:
  ✅ 완료체크: [ ] OpsAgent PLAN 단계 구현
    - _create_performance_plan(query, cluster_state)
    - _create_cost_optimization_plan(query, cluster_state)
    - _create_scaling_plan(query, cluster_state)
    - MCP 데이터 기반 구체적 계획 수립
  
  ✅ 완료체크: [ ] OpsAgent EVALUATE 단계 구현
    - _evaluate_performance_plan(plan)
    - _evaluate_cost_plan(plan)
    - _evaluate_scaling_plan(plan)
    - Flash LLM 기반 안전성/효과성 평가
  
  ✅ 완료체크: [ ] OpsAgent EXECUTE 단계 구현
    - _execute_kubectl_operations(plan)
    - _execute_scaling_operations(plan)
    - _monitor_execution_progress(plan)
    - 실패 시 롤백 및 재시도 로직

실제_실행_도구_연동:
  kubectl: 리소스 조정, 스케일링, 설정 변경
  helm: 차트 업데이트, 값 변경
  prometheus: 메트릭 쿼리, 알림 규칙 설정
  custom: 사용자 정의 스크립트 실행

테스트_시나리오:
  ✅ 완료체크: [ ] 성능 최적화 E2E 테스트 (CPU 과부하 시나리오)
  ✅ 완료체크: [ ] 비용 최적화 E2E 테스트 (리소스 낭비 식별)
  ✅ 완료체크: [ ] 스케일링 E2E 테스트 (HPA 설정 자동화)
  ✅ 완료체크: [ ] 실패 시나리오 테스트 (네트워크 장애, 권한 부족)

예상_완료: Day 9 오후
```

#### **Day 10: K8sMasterOrchestrator PEE 통합**
```yaml
마스터_오케스트레이터_PEE_통합:
  ✅ 완료체크: [ ] agents/master/k8s_orchestrator.py 수정
    - register_k8s_agent() 메서드로 PEE 에이전트 등록
    - process_k8s_query()에서 PEE 사이클 지원
    - 혼합 쿼리 시 여러 PEE 에이전트 조율
  
  ✅ 완료체크: [ ] PEE 결과 통합 로직
    - _synthesize_pee_responses() 메서드
    - 여러 에이전트의 PEE 결과 일관성 보장
    - 충돌하는 권장사항 해결 로직
  
  ✅ 완료체크: [ ] 사용자 인터페이스 업데이트
    - interfaces/cli/main.py PEE 진행 상황 표시
    - interfaces/api/main.py PEE 단계별 API 엔드포인트
    - 실시간 진행 상황 및 결과 스트리밍

통합_테스트:
  ✅ 완료체크: [ ] CLI를 통한 성능 최적화 전체 플로우
  ✅ 완료체크: [ ] API를 통한 비용 분석 전체 플로우
  ✅ 완료체크: [ ] 혼합 쿼리 처리 ("성능과 비용을 동시에 최적화")

예상_완료: Day 10 오후
```

---

### **Week 3 (Day 11-15): 성능 최적화 및 운영 준비**

#### **Day 11-12: 성능 최적화 및 모니터링**
```yaml
시스템_성능_최적화:
  ✅ 완료체크: [ ] PEE 사이클 성능 튜닝
    - MCP 호출 병렬화 및 캐싱 최적화
    - Flash LLM 응답 캐싱 (유사 쿼리 재사용)
    - 계획 템플릿 기반 빠른 생성
  
  ✅ 완료체크: [ ] 메모리 및 CPU 최적화
    - 대용량 클러스터 데이터 스트리밍 처리
    - LLM 응답 메모리 효율적 파싱
    - 백그라운드 캐시 정리 작업
  
  ✅ 완료체크: [ ] 에러 처리 및 복구 로직 강화
    - 부분 실패 시 graceful degradation
    - 자동 재시도 및 circuit breaker 패턴
    - 사용자 친화적 에러 메시지

모니터링_시스템_구축:
  ✅ 완료체크: [ ] PEE 사이클 전용 메트릭
    - pee_cycle_duration_seconds{phase="plan|evaluate|execute"}
    - pee_success_rate_percent{agent="ops|security|deployment"}
    - mcp_collection_duration_seconds{server="kubernetes|prometheus|..."}
    - flash_llm_evaluation_duration_seconds{provider="gemini|claude"}
  
  ✅ 완료체크: [ ] Grafana 대시보드 구축
    - monitoring/dashboards/pee_cycle_dashboard.json
    - 실시간 PEE 사이클 성능 모니터링
    - MCP 서버 상태 및 응답 시간
    - Flash LLM 성능 및 비용 추적

예상_완료: Day 12 오후
```

#### **Day 13-14: 테스트 자동화 및 검증**
```yaml
종합_테스트_시스템:
  ✅ 완료체크: [ ] PEE 사이클 단위 테스트
    - tests/unit/shared/test_pee_engine.py
    - tests/unit/shared/test_mcp_state_collector.py
    - tests/unit/shared/test_flash_llm_evaluator.py
    - 90% 코드 커버리지 달성
  
  ✅ 완료체크: [ ] OpsAgent PEE 통합 테스트
    - tests/integration/test_ops_agent_pee_cycle.py
    - 실제 K8s 클러스터 대상 테스트
    - MCP 서버 실제 연동 테스트
  
  ✅ 완료체크: [ ] 성능 벤치마크 테스트
    - tests/performance/test_pee_performance.py
    - 동시 사용자 100명 처리 능력
    - 메모리 누수 및 장기 안정성 테스트

실제_시나리오_테스트:
  ✅ 완료체크: [ ] 시나리오 1: CPU 과부하 클러스터 최적화
    - 현재 상태: CPU 90%, Memory 70%
    - 기대 결과: 리소스 조정으로 CPU 60% 이하 달성
    - 검증: PEE 사이클 완전 자율 실행
  
  ✅ 완료체크: [ ] 시나리오 2: 비용 최적화 (과할당 리소스)
    - 현재 상태: 20개 파드 CPU 요청량 > 실제 사용량 50%
    - 기대 결과: rightsizing으로 30% 비용 절감
    - 검증: 안전한 리소스 조정 및 성능 유지
  
  ✅ 완료체크: [ ] 시나리오 3: 복합 문제 해결
    - 현재 상태: 성능 문제 + 비용 문제 + 스케일링 필요
    - 기대 결과: 우선순위 기반 단계적 해결
    - 검증: 혼합 계획의 안전한 실행

예상_완료: Day 14 오후
```

#### **Day 15: 배포 준비 및 문서화**
```yaml
운영_배포_준비:
  ✅ 완료체크: [ ] 프로덕션 설정 최적화
    - config/production.yaml PEE 사이클 설정
    - MCP 서버 연결 풀 및 타임아웃 설정
    - Flash LLM API 키 및 제한 설정
  
  ✅ 완료체크: [ ] 헬스체크 및 readiness 확인
    - /health/pee-engine 엔드포인트
    - /health/mcp-connections 엔드포인트
    - /health/flash-llm 엔드포인트
  
  ✅ 완료체크: [ ] 롤백 계획 및 안전장치
    - PEE 모드 비활성화 기능 (fallback to simple routing)
    - 데이터베이스 백업 및 복구 절차
    - 점진적 트래픽 전환 계획

사용자_문서_완성:
  ✅ 완료체크: [ ] docs/user-guides/pee-cycle-usage.md
    - PEE 사이클 기반 쿼리 작성 방법
    - 계획/평가/실행 단계별 이해
    - 실패 시 대응 방법 및 재시도 가이드
  
  ✅ 완료체크: [ ] docs/operation-manual/pee-system-ops.md
    - PEE 시스템 모니터링 방법
    - 성능 튜닝 및 문제 해결
    - MCP 서버 관리 및 Flash LLM 설정

개발자_문서_완성:
  ✅ 완료체크: [ ] docs/dev-docs/pee-agent-development.md
    - 새로운 PEE 에이전트 개발 가이드
    - SecurityAgent, DeploymentAgent 개발 템플릿
    - PEE 사이클 확장 및 커스터마이징

예상_완료: Day 15 오후
```

---

## 🔧 **핵심 파일별 구체적 변경사항**

### **1. PEE 엔진 구현 (신규 생성)**
```python
# agents/shared/pee_engine.py
class PEEEngine:
    """Plan-Evaluate-Execute 사이클 엔진"""
    
    def __init__(self, mcp_collector: MCPStateCollector, evaluator: FlashLLMEvaluator):
        self.mcp_collector = mcp_collector
        self.evaluator = evaluator
        self.max_retries = 3
        self.logger = logging.getLogger("pee.engine")
    
    async def execute_pee_cycle(
        self, 
        query: str, 
        agent: "K8sBaseAgent", 
        context: Dict[str, Any] = None
    ) -> PEEResult:
        """PEE 사이클 메인 로직"""
        
        for attempt in range(self.max_retries):
            try:
                # PLAN Phase: MCP 기반 실시간 계획 수립
                cluster_state = await self.mcp_collector.get_comprehensive_state()
                plan = await agent._create_domain_plan(query, cluster_state, attempt)
                
                # EVALUATE Phase: Flash LLM 기반 평가
                evaluation = await self.evaluator.evaluate_plan(plan, cluster_state)
                
                if evaluation.approved:
                    # EXECUTE Phase: 승인된 계획 실행
                    result = await agent._execute_plan(plan, cluster_state)
                    
                    if result.success:
                        return PEEResult(
                            status="success",
                            plan=plan,
                            evaluation=evaluation,
                            execution=result,
                            attempts=attempt + 1
                        )
                    else:
                        # 실행 실패 시 재계획
                        self.logger.warning(f"Execution failed, retrying: {result.error}")
                        continue
                else:
                    # 평가 거부 시 재계획
                    self.logger.info(f"Plan rejected, retrying: {evaluation.reason}")
                    continue
                    
            except Exception as e:
                self.logger.error(f"PEE cycle attempt {attempt + 1} failed: {str(e)}")
                if attempt == self.max_retries - 1:
                    raise PEECycleFailure(f"Failed after {self.max_retries} attempts: {str(e)}")
                continue
        
        raise PEECycleFailure(f"PEE cycle failed after {self.max_retries} attempts")
```

### **2. MCP State Collector (신규 생성)**
```python
# agents/shared/mcp_state_collector.py
class MCPStateCollector:
    """실시간 클러스터 상태 수집"""
    
    def __init__(self):
        # 6개 MCP 클라이언트 초기화
        self.kubernetes_client = KubernetesClient()
        self.prometheus_client = PrometheusClient()
        self.kom_client = KOMClient()
        self.fluentbit_client = FluentbitClient()
        self.kubescape_client = KubescapeClient()
        self.argocd_client = ArgoCDClient()
        
        self.timeout = 3.0  # 3초 timeout
        self.cache_ttl = 30  # 30초 캐시
        self.cache = {}
    
    async def get_comprehensive_state(self) -> ClusterState:
        """모든 MCP 서버에서 병렬로 상태 수집"""
        
        # 캐시 확인
        cache_key = "cluster_state"
        if cache_key in self.cache:
            cached_time, cached_data = self.cache[cache_key]
            if time.time() - cached_time < self.cache_ttl:
                return cached_data
        
        # 병렬 MCP 호출
        tasks = [
            self._safe_mcp_call("kubernetes", self.kubernetes_client.get_cluster_overview),
            self._safe_mcp_call("prometheus", self.prometheus_client.get_key_metrics),
            self._safe_mcp_call("kom", self.kom_client.get_cluster_health),
            self._safe_mcp_call("fluentbit", self.fluentbit_client.get_error_summary),
            self._safe_mcp_call("kubescape", self.kubescape_client.get_security_compliance_summary),
            self._safe_mcp_call("argocd", self.argocd_client.get_deployment_overview)
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 결과 통합 (부분 실패 허용)
        cluster_state = ClusterState(
            timestamp=datetime.now(),
            kubernetes_data=results[0] if not isinstance(results[0], Exception) else None,
            prometheus_data=results[1] if not isinstance(results[1], Exception) else None,
            kom_data=results[2] if not isinstance(results[2], Exception) else None,
            fluentbit_data=results[3] if not isinstance(results[3], Exception) else None,
            kubescape_data=results[4] if not isinstance(results[4], Exception) else None,
            argocd_data=results[5] if not isinstance(results[5], Exception) else None
        )
        
        # 캐시 저장
        self.cache[cache_key] = (time.time(), cluster_state)
        
        return cluster_state
    
    async def _safe_mcp_call(self, name: str, func: Callable) -> Any:
        """안전한 MCP 호출 (timeout 및 에러 처리)"""
        try:
            return await asyncio.wait_for(func(), timeout=self.timeout)
        except asyncio.TimeoutError:
            logger.warning(f"MCP call to {name} timed out")
            return None
        except Exception as e:
            logger.error(f"MCP call to {name} failed: {str(e)}")
            return None
```

### **3. Flash LLM Evaluator (신규 생성)**
```python
# agents/shared/flash_llm_evaluator.py
class FlashLLMEvaluator:
    """Flash LLM 기반 계획 평가"""
    
    def __init__(self):
        # 다중 제공자 설정
        self.providers = {
            "gemini": GeminiFlashClient(),
            "claude": ClaudeHaikuClient()
        }
        self.primary_provider = "gemini"
        self.fallback_provider = "claude"
        self.timeout = 3.0
    
    async def evaluate_plan(self, plan: K8sPlan, context: ClusterState) -> EvaluationResult:
        """계획 평가"""
        
        # 평가 프롬프트 생성
        prompt = self._create_evaluation_prompt(plan, context)
        
        # Primary provider 시도
        try:
            result = await self._call_llm(self.primary_provider, prompt)
            return self._parse_evaluation_result(result)
        except Exception as e:
            logger.warning(f"Primary LLM failed: {e}, trying fallback")
            
            # Fallback provider 시도
            try:
                result = await self._call_llm(self.fallback_provider, prompt)
                return self._parse_evaluation_result(result)
            except Exception as e2:
                logger.error(f"All LLM providers failed: {e2}")
                # 기본 규칙 기반 평가로 fallback
                return self._rule_based_evaluation(plan, context)
    
    def _create_evaluation_prompt(self, plan: K8sPlan, context: ClusterState) -> str:
        """K8s 전용 평가 프롬프트"""
        return f"""
        Kubernetes 운영 계획을 평가하세요.
        
        현재 클러스터 상태:
        - CPU 사용률: {context.get_cpu_usage_percent()}%
        - Memory 사용률: {context.get_memory_usage_percent()}%
        - 문제 파드 수: {len(context.get_problematic_pods())}
        - 최근 에러 수: {len(context.get_recent_errors())}
        - 피크 시간 여부: {context.is_peak_time()}
        
        제안된 계획:
        제목: {plan.title}
        설명: {plan.description}
        단계: {len(plan.steps)}개
        예상 소요시간: {plan.estimated_duration}분
        
        평가 기준 (각 0-10점):
        1. 안전성: 서비스 중단 위험도 (낮을수록 높은 점수)
        2. 효과성: 문제 해결 가능성 (높을수록 높은 점수)
        3. 타이밍: 실행 시점의 적절성 (적절할수록 높은 점수)
        4. 영향도: 시스템 영향 범위 (제한적일수록 높은 점수)
        
        응답 형식:
        {{
            "safety": 8,
            "effectiveness": 9,
            "timing": 7,
            "impact": 8,
            "total_score": 32,
            "approved": true,
            "reason": "모든 기준을 만족하며 안전한 실행이 가능합니다.",
            "recommendations": ["단계별 실행으로 안전성 확보", "모니터링 강화 필요"]
        }}
        
        종합 점수 28점(70%) 이상이면 승인, 미만이면 거부하세요.
        """
    
    async def _call_llm(self, provider: str, prompt: str) -> str:
        """LLM 호출"""
        client = self.providers[provider]
        return await asyncio.wait_for(
            client.generate(
                prompt=prompt,
                max_tokens=1000,
                temperature=0.1  # 일관된 평가
            ),
            timeout=self.timeout
        )
```

### **4. OpsAgent PEE 구현 (완전 재작성)**
```python
# agents/ops_agent/k8s_ops_agent.py
class K8sOpsAgent(K8sBaseAgent):
    """PEE 사이클 기반 성능 최적화 에이전트"""
    
    def __init__(self):
        super().__init__(
            name="k8s_ops_agent",
            k8s_capabilities=[
                K8sTaskType.PERFORMANCE,
                K8sTaskType.COST_OPTIMIZATION,
                K8sTaskType.SCALING
            ]
        )
        
        # 도메인별 플래너 초기화
        self.performance_planner = PerformancePlanner()
        self.cost_optimizer = CostOptimizer()
        self.scaling_advisor = ScalingAdvisor()
    
    async def _create_domain_plan(
        self, 
        query: str, 
        cluster_state: ClusterState, 
        attempt: int = 0
    ) -> K8sPlan:
        """도메인별 계획 수립"""
        
        # 쿼리 분석으로 작업 유형 결정
        if "성능" in query or "performance" in query.lower():
            return await self.performance_planner.create_plan(query, cluster_state, attempt)
        elif "비용" in query or "cost" in query.lower():
            return await self.cost_optimizer.create_plan(query, cluster_state, attempt)
        elif "스케일" in query or "scale" in query.lower():
            return await self.scaling_advisor.create_plan(query, cluster_state, attempt)
        else:
            # 일반적인 최적화 계획
            return await self._create_general_optimization_plan(query, cluster_state, attempt)
    
    async def _execute_plan(self, plan: K8sPlan, context: ClusterState) -> ExecutionResult:
        """계획 실행"""
        
        execution_result = ExecutionResult(
            plan_id=plan.id,
            start_time=datetime.now(),
            steps_completed=0,
            total_steps=len(plan.steps)
        )
        
        try:
            for i, step in enumerate(plan.steps):
                # 단계별 실행
                step_result = await self._execute_step(step, context)
                
                if step_result.success:
                    execution_result.steps_completed += 1
                    execution_result.results.append(step_result)
                else:
                    # 실패 시 롤백 및 중단
                    await self._rollback_steps(execution_result.results)
                    execution_result.success = False
                    execution_result.error = f"Step {i+1} failed: {step_result.error}"
                    return execution_result
            
            # 모든 단계 성공
            execution_result.success = True
            execution_result.end_time = datetime.now()
            
            # 실행 결과 검증
            verification_result = await self._verify_execution_results(plan, context)
            execution_result.verification = verification_result
            
            return execution_result
            
        except Exception as e:
            execution_result.success = False
            execution_result.error = str(e)
            execution_result.end_time = datetime.now()
            return execution_result
    
    async def _execute_step(self, step: ExecutionStep, context: ClusterState) -> StepResult:
        """개별 단계 실행"""
        
        if step.type == "kubectl":
            return await self._execute_kubectl_step(step)
        elif step.type == "helm":
            return await self._execute_helm_step(step)
        elif step.type == "custom":
            return await self._execute_custom_step(step)
        else:
            return StepResult(
                success=False,
                error=f"Unknown step type: {step.type}"
            )
```

---

## 🧪 **테스트 전략 및 시나리오**

### **PEE 사이클 테스트 매트릭스**
```yaml
단위_테스트_Coverage:
  PEE_Engine: 95%
    - 정상 사이클 완료
    - 재시도 로직 (PLAN 실패, EVALUATE 거부, EXECUTE 실패)
    - 최대 재시도 초과 시 예외 처리
    - 타임아웃 및 에러 처리
  
  MCP_State_Collector: 90%
    - 전체 MCP 서버 성공 시나리오
    - 부분 MCP 서버 실패 시나리오
    - 타임아웃 처리
    - 캐시 동작 검증
  
  Flash_LLM_Evaluator: 85%
    - 다중 제공자 정상 동작
    - Fallback 메커니즘
    - 평가 결과 파싱
    - 규칙 기반 fallback

통합_테스트_시나리오:
  시나리오_1_성능_최적화:
    상황: "CPU 사용률이 90%인 파드들을 최적화해주세요"
    기대결과:
      - PLAN: 실시간 MCP 데이터로 고 CPU 파드 식별
      - EVALUATE: Flash LLM이 리소스 조정 계획 승인
      - EXECUTE: kubectl로 리소스 리밋 조정 실행
      - 검증: CPU 사용률 70% 이하로 감소 확인
  
  시나리오_2_비용_최적화:
    상황: "과할당된 리소스를 찾아서 비용을 절감해주세요"
    기대결과:
      - PLAN: Prometheus 데이터로 리소스 사용률 분석
      - EVALUATE: 비용 절감 vs 성능 영향 균형 평가
      - EXECUTE: rightsizing 적용
      - 검증: 30% 비용 절감 달성, 성능 유지
  
  시나리오_3_복합_최적화:
    상황: "클러스터 전체적으로 성능과 비용을 동시에 최적화"
    기대결과:
      - PLAN: 다각도 분석으로 우선순위 계획 수립
      - EVALUATE: 복잡한 트레이드오프 상황 정확히 평가
      - EXECUTE: 단계적 실행으로 안전하게 적용
      - 검증: 성능 개선 + 비용 절감 동시 달성

장애_시나리오:
  MCP_서버_장애:
    - kubernetes-mcp-server 응답 없음
    - prometheus-mcp-server 타임아웃
    - 부분 MCP 데이터로 제한된 계획 수립 검증
  
  Flash_LLM_장애:
    - Gemini Flash API 장애
    - Claude Haiku로 자동 전환
    - 최종적으로 규칙 기반 평가로 fallback
  
  실행_중_장애:
    - kubectl 명령 실패
    - 권한 부족 상황
    - 네트워크 연결 문제
    - 자동 롤백 및 재시도 검증
```

---

## 📈 **성능 메트릭 및 모니터링**

### **PEE 사이클 전용 메트릭**
```yaml
핵심_성능_지표:
  pee_cycle_total_duration_seconds:
    설명: "전체 PEE 사이클 소요 시간"
    라벨: [agent_type, query_complexity, attempt_number]
    목표: 평균 15초 이하 (PLAN 5초 + EVALUATE 3초 + EXECUTE 7초)
  
  pee_cycle_phase_duration_seconds:
    설명: "PEE 각 단계별 소요 시간"
    라벨: [phase, agent_type]
    목표: PLAN ≤5초, EVALUATE ≤3초, EXECUTE ≤10초
  
  pee_cycle_success_rate:
    설명: "PEE 사이클 성공률"
    라벨: [agent_type, query_type]
    목표: 95% 이상
  
  pee_cycle_retry_count:
    설명: "PEE 재시도 횟수"
    라벨: [agent_type, failure_phase]
    목표: 평균 2.5회 이하

MCP_연동_지표:
  mcp_collection_duration_seconds:
    설명: "MCP 데이터 수집 시간"
    라벨: [mcp_server]
    목표: 3초 이하
  
  mcp_server_availability:
    설명: "MCP 서버 가용성"
    라벨: [mcp_server]
    목표: 99% 이상
  
  mcp_data_completeness_percent:
    설명: "수집된 MCP 데이터 완성도"
    라벨: [data_type]
    목표: 90% 이상

Flash_LLM_지표:
  flash_llm_evaluation_duration_seconds:
    설명: "Flash LLM 평가 시간"
    라벨: [provider, model]
    목표: 3초 이하
  
  flash_llm_evaluation_accuracy:
    설명: "Flash LLM 평가 정확도"
    라벨: [provider, complexity]
    목표: 95% 이상
  
  flash_llm_cost_per_evaluation:
    설명: "평가당 LLM 비용"
    라벨: [provider]
    목표: $0.01 이하
```

### **알림 규칙**
```yaml
# monitoring/alerts/pee_cycle_alerts.yml
groups:
  - name: pee_cycle_performance
    rules:
      - alert: PEECycleSlowResponse
        expr: pee_cycle_total_duration_seconds > 30
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: "PEE 사이클 응답 시간 지연"
          description: "{{ $labels.agent_type }} 에이전트의 응답 시간이 30초를 초과했습니다."
      
      - alert: PEECycleLowSuccessRate
        expr: rate(pee_cycle_success_rate[5m]) < 0.90
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "PEE 사이클 성공률 저하"
          description: "5분간 PEE 사이클 성공률이 90% 미만입니다."
      
      - alert: MCPServerDown
        expr: mcp_server_availability < 0.95
        for: 1m
        labels:
          severity: warning
        annotations:
          summary: "MCP 서버 장애"
          description: "{{ $labels.mcp_server }} 서버 가용성이 95% 미만입니다."
      
      - alert: FlashLLMHighLatency
        expr: flash_llm_evaluation_duration_seconds > 5
        for: 3m
        labels:
          severity: warning
        annotations:
          summary: "Flash LLM 평가 지연"
          description: "{{ $labels.provider }} Flash LLM 응답 시간이 5초를 초과했습니다."
```

---

## 🚀 **배포 전략 및 롤아웃**

### **단계적 배포 계획**
```yaml
Phase_1_Internal_Testing: # Day 11-12
  대상: 개발팀 내부 테스트
  범위: OpsAgent PEE 사이클만
  성공기준:
    - PEE 사이클 성공률 90%+
    - 응답 시간 목표 달성
    - 메모리 누수 없음
  
Phase_2_Beta_Release: # Day 13-14
  대상: 파워 유저 10명
  범위: 성능 최적화 기능만
  피드백_수집:
    - 계획 품질 만족도
    - 실행 결과 효과성
    - 사용자 경험 개선점
  
Phase_3_Limited_Production: # Day 15
  대상: 전체 사용자 20%
  범위: 모든 PEE 기능
  모니터링_강화:
    - 실시간 성능 대시보드
    - 자동 롤백 준비
    - 24/7 모니터링

Phase_4_Full_Rollout: # Week 4
  대상: 전체 사용자 100%
  범위: 모든 기능 + SecurityAgent/DeploymentAgent 템플릿
  성공_확인:
    - 사용자 만족도 95%+
    - 시스템 안정성 99.9%+
    - 비즈니스 목표 달성
```

### **롤백 및 안전 장치**
```yaml
자동_롤백_조건:
  - PEE 사이클 성공률 < 70%
  - 평균 응답 시간 > 60초
  - 에러율 > 10%
  - 메모리 사용량 > 4GB

롤백_절차:
  1. PEE 모드 즉시 비활성화
  2. 기존 단순 라우팅 모드로 전환
  3. 사용자 공지 및 상황 설명
  4. 근본 원인 분석 및 수정
  5. 재배포 준비 완료 후 재시도

안전_장치:
  - Circuit Breaker: 연속 실패 시 자동 차단
  - Rate Limiting: 과부하 방지
  - Graceful Degradation: 부분 기능 실패 시에도 서비스 유지
  - Health Check: 지속적인 시스템 상태 모니터링
```

---

## 🎯 **Part 2 최종 성공 기준**

### **기술적 성공 기준**
```yaml
✅ PEE_사이클_완성도:
  - [✅] OpsAgent PEE 완전 구현: PLAN + EVALUATE + EXECUTE
  - [✅] MCP 6개 서버 완전 통합: 100% 데이터 활용
  - [✅] Flash LLM 평가 시스템: 3초 이내 정교한 평가
  - [✅] 자율적 재시도 메커니즘: 실패 시 자동 개선

✅ 성능_목표_달성:
  - [✅] 전체 응답 시간: 15초 이하 (PLAN 5초 + EVALUATE 3초 + EXECUTE 7초)
  - [✅] PEE 사이클 성공률: 95% 이상
  - [✅] MCP 데이터 수집 완성도: 90% 이상
  - [✅] Flash LLM 평가 정확도: 95% 이상

✅ 운영_준비_완료:
  - [✅] 모니터링 시스템: 실시간 PEE 성능 추적
  - [✅] 알림 시스템: 이상 상황 즉시 감지
  - [✅] 롤백 시스템: 장애 시 자동 복구
  - [✅] 문서화: 사용자/운영자/개발자 가이드 완성
```

### **비즈니스 성공 기준**
```yaml
✅ 사용자_만족도:
  - [✅] 계획 품질: 구체적이고 실현 가능한 계획 95%
  - [✅] 실행 효과: 실제 문제 해결 효과 90%
  - [✅] 응답 속도: 사용자 기대 시간 내 응답 95%
  - [✅] 신뢰성: 일관된 고품질 서비스 제공

✅ 확장_가능성:
  - [✅] PEE 에이전트 템플릿: SecurityAgent/DeploymentAgent 즉시 적용 가능
  - [✅] 표준화된 인터페이스: 새로운 도메인 에이전트 쉽게 추가
  - [✅] 모듈화된 구조: 각 컴포넌트 독립적 업그레이드 가능
  - [✅] 학습 메커니즘: 시간이 지날수록 성능 개선
```

---

**Part 2 결론**: 15일간의 체계적인 구현을 통해 현재의 가짜 에이전트를 **진정한 자율 에이전트**로 완전히 전환합니다. MCP 실시간 정보와 Flash LLM 평가의 조합으로 **현실적이고 정교한 의사결정**이 가능한 시스템을 구축하며, 이는 K8s 운영의 **패러다임 시프트**를 가져올 것입니다.

➡️ **다음**: SecurityAgent, DeploymentAgent에 동일한 PEE 패턴 적용하여 전체 에이전트 생태계 완성