# Phase 3.3: 사용자 경험 검증

## 🎯 목표 및 우선순위

**목표**: 직관적인 인터페이스 검증, 학습 곡선 최소화, 실제 사용자 만족도 측정 및 개선  
**우선순위**: 높음 (사용자 채택률 결정)  
**예상 소요시간**: 3-4시간  
**전제조건**: Phase 3.1, 3.2 완료 (E2E 테스트 + 성능 검증 통과)

---

## 📋 현재 상황 분석

### ✅ 완료된 작업 (Phase 1-3.2)
- 전체 시스템 기능 동작 검증
- E2E 테스트 6가지 시나리오 통과
- 성능 목표 달성 (평균 응답 시간 <3초)

### 🔄 사용자 경험 현황
1. **기능적 완성도 확보**
   - 모든 핵심 기능 동작 확인
   - 에러 처리 및 복구 시스템 완성

2. **사용자 관점 검증 필요**
   - 실제 사용 편의성 미측정
   - 학습 곡선 및 채택 장벽 미확인
   - 사용자 만족도 정량적 평가 부족

3. **개선 기회 식별 필요**
   - 사용 패턴 분석을 통한 최적화 포인트
   - 개인화된 사용자 경험 제공 방안

---

## 🛠️ 구체적 작업 내용

### 작업 1: 사용성 분석 시스템 구축

#### 1.1 사용자 행동 분석기

> **참조**: `common_interfaces_and_patterns.md` > "사용성 분석 공통 패턴" 섹션

**사용성 메트릭 수집**:
```python
@dataclass
class UsabilityMetrics:
    """사용성 메트릭 데이터"""
    session_duration: float = 0.0
    queries_per_session: int = 0
    help_requests: int = 0
    error_recovery_attempts: List[float] = field(default_factory=list)
    query_complexity_progression: List[int] = field(default_factory=list)
    user_satisfaction_signals: List[str] = field(default_factory=list)
    feature_usage_pattern: Dict[str, int] = field(default_factory=dict)

class UsabilityAnalyzer:
    """사용성 분석 엔진"""
    
    def __init__(self):
        self.metrics = UsabilityMetrics()
        self.session_start = datetime.now()
        self.last_error_time = None
        self.user_skill_level = "beginner"  # beginner, intermediate, advanced
        
    def analyze_query_complexity(self, query: str) -> int:
        """쿼리 복잡도 분석 (1-10 점수)"""
        # 키워드별 복잡도 점수 계산 로직
        # 기본(1-2점) → 필터링(+2점) → 분석(+3점) → 다중리소스(+2점)
        # 쿼리 길이 보정: 50자 이상(+1점), 100자 이상(+1점)
        return self._calculate_complexity_score(query)
    
    def record_user_interaction(self, query: str, response: str, response_time: float):
        """사용자 상호작용 기록 및 분석"""
        # 기본 메트릭 업데이트: 쿼리 수, 복잡도, 도움말 요청
        # 만족도 신호 분석: 긍정/부정 패턴 추출
        # 기능 사용 패턴 추적: 리소스별 사용 빈도
        # 에러 복구 시간 측정: 에러 발생~해결 시간
        # 사용자 숙련도 업데이트: 최근 쿼리 복잡도 기반
    
    def _is_help_request(self, query: str) -> bool:
        """도움말 요청 여부 판단 - 키워드 기반 감지"""
        return any(indicator in query.lower() for indicator in ['help', '도움', '방법', '?'])
    
    def _extract_satisfaction_signals(self, query: str, response: str) -> List[str]:
        """만족도 신호 추출 - 긍정/부정 패턴 분석"""
        # 긍정: 성공적 상세 응답, 도움 가이드 제공, 적극적 질문
        # 부정: 에러 경험, 불충분한 응답
        return self._analyze_satisfaction_patterns(query, response)
    
    def _identify_feature_usage(self, query: str) -> Optional[str]:
        """기능 사용 패턴 식별 - 5개 주요 기능 분류"""
        # resource_inquiry, troubleshooting, performance_analysis, 
        # deployment_management, system_administration
        return self._classify_query_feature(query)
    
    def _update_user_skill_level(self):
        """사용자 숙련도 레벨 업데이트 - 최근 5개 쿼리 복잡도 기반"""
        # 평균 복잡도 7+ → advanced, 4+ → intermediate, 나머지 → beginner
    
    def calculate_usability_score(self) -> Dict[str, Any]:
        """종합 사용성 점수 계산"""
        
        if self.metrics.queries_per_session == 0:
            return {"error": "No interaction data available"}
        
        # 5가지 핵심 점수 계산
        learning_score = self._calculate_learning_progression()        # 25% 가중치
        independence_score = self._calculate_independence_level()      # 20% 가중치
        efficiency_score = self._calculate_session_efficiency()       # 15% 가중치
        satisfaction_score = self._calculate_satisfaction_level()     # 25% 가중치
        recovery_score = self._calculate_error_recovery_ability()     # 15% 가중치
        
        # 가중 평균으로 종합 점수 계산
        overall_score = (learning_score * 0.25 + independence_score * 0.20 + 
                        efficiency_score * 0.15 + satisfaction_score * 0.25 + 
                        recovery_score * 0.15)
        
        return {
            "overall_usability_score": overall_score,
            "grade": self._score_to_grade(overall_score),
            "user_skill_level": self.user_skill_level,
            "detailed_scores": {
                "learning_progression": learning_score,
                "independence_level": independence_score,
                "session_efficiency": efficiency_score,
                "satisfaction_level": satisfaction_score,
                "error_recovery": recovery_score
            },
            "session_metrics": self._generate_session_summary(),
            "recommendations": self._generate_personalized_recommendations(overall_score)
        }
    
    def _calculate_learning_progression(self) -> float:
        """학습 진행도 계산 - 초기 vs 최근 쿼리 복잡도 비교"""
        # 개선도 2+ → 90점, 1+ → 75점, 0+ → 60점, 음수 → 40점
        return self._compare_complexity_progression()
    
    def _calculate_independence_level(self) -> float:
        """자립성 수준 계산 - 도움말 요청 비율 기반"""
        # 도움말 비율 10% 이하 → 90점, 20% 이하 → 75점, 30% 이하 → 60점, 초과 → 40점
        return self._evaluate_help_dependency()
    
    def _calculate_session_efficiency(self) -> float:
        """세션 효율성 계산 - 분당 쿼리 수 기반"""
        # 분당 2+ → 90점, 1+ → 75점, 0.5+ → 60점, 이하 → 40점
        return self._measure_query_efficiency()
    
    def _calculate_satisfaction_level(self) -> float:
        """만족도 수준 계산 - 긍정/부정 신호 비율"""
        # 긍정 신호 비율을 백분율로 반환
        return self._analyze_satisfaction_ratio()
    
    def _calculate_error_recovery_ability(self) -> float:
        """에러 복구 능력 계산 - 평균 복구 시간 기반"""
        # 30초 이하 → 90점, 60초 이하 → 75점, 120초 이하 → 60점, 초과 → 40점
        return self._evaluate_recovery_speed()
    
    def _score_to_grade(self, score: float) -> str:
        """점수를 등급으로 변환"""
        # 85+ → A+, 75+ → A, 65+ → B, 55+ → C, 이하 → D
        return self._convert_score_to_letter_grade(score)
    
    def _generate_personalized_recommendations(self, score: float) -> List[str]:
        """개인화된 개선 권장사항"""
        # 점수, 사용 패턴, 숙련도, 기능 사용 빈도 기반 맞춤 권장사항 생성
        return self._create_tailored_recommendations(score)
```

### 작업 2: 개인화된 사용자 경험 시스템

#### 2.1 적응형 온보딩 시스템

**스마트 온보딩**:
```python
class AdaptiveOnboardingSystem:
    """적응형 온보딩 시스템"""
    
    def __init__(self, usability_analyzer: UsabilityAnalyzer):
        self.analyzer = usability_analyzer
        self.shown_tips = set()
        
    def get_contextual_onboarding(self, user_query: str) -> Optional[str]:
        """상황별 온보딩 메시지"""
        user_level = self.analyzer.user_skill_level
        query_complexity = self.analyzer.analyze_query_complexity(user_query)
        
        # 숙련도별 맞춤 가이드 제공
        return self._provide_level_appropriate_guidance(user_level, user_query, query_complexity)
    
    def _get_beginner_guidance(self, query: str, complexity: int) -> Optional[str]:
        """초보자 가이드"""
        # 복잡 쿼리 경고: 단계별 질문 권장
        # 기본 명령어 소개: 노드/Pod/네임스페이스 조회 안내
        return self._generate_beginner_tips(query, complexity)
    
    def _get_intermediate_tips(self, query: str) -> Optional[str]:
        """중급자 효율성 팁"""
        # 구체적 질문 권장: 네임스페이스/리소스명 특정
        # 효율적 패턴 제안: 빠른 답변을 위한 쿼리 최적화
        return self._suggest_efficiency_improvements(query)
    
    def _get_advanced_features(self, query: str) -> Optional[str]:
        """고급 기능 소개"""
        # 고급 분석 기능: 트렌드/최적화/예측 분석
        # 자동화 도구: 문제 진단/해결 자동화
        return self._introduce_advanced_capabilities(query)

class PersonalizedLearningSystem:
    """개인화된 학습 시스템"""
    
    def __init__(self, usability_analyzer: UsabilityAnalyzer):
        self.analyzer = usability_analyzer
        
    def generate_learning_path(self) -> Dict[str, Any]:
        """개인화된 학습 경로 생성"""
        user_level = self.analyzer.user_skill_level
        
        # 숙련도별 맞춤 학습 경로 생성
        learning_path = {
            "current_level": user_level,
            "recommended_next_steps": self._get_level_appropriate_steps(user_level),
            "practice_exercises": self._get_practice_exercises(user_level),
            "advanced_challenges": self._get_advanced_challenges(user_level)
        }
        
        return learning_path
```

### 작업 3: ChatSession 사용성 통합

#### 3.1 ChatSession에 사용성 분석 통합

**ChatSession 확장**:
```python
class ChatSession:
    def __init__(self, timeout_minutes: int = 30) -> None:
        # 기존 코드...
        self.usability_analyzer = UsabilityAnalyzer()
        self.onboarding_system = AdaptiveOnboardingSystem(self.usability_analyzer)
        self.learning_system = PersonalizedLearningSystem(self.usability_analyzer)
        self.usability_tracking_enabled = True
        
    async def process_user_input(self, user_input: str) -> str:
        """사용자 입력 처리 - 사용성 분석 통합"""
        
        # 사용성 특수 명령어 처리
        if user_input.strip().lower() == "/usability":
            return self._generate_usability_report()
            
        if user_input.strip().lower() == "/learning-path":
            return self._generate_personalized_learning_path()
            
        if user_input.strip().lower() == "/skill-level":
            return f"🎯 현재 숙련도: {self.usability_analyzer.user_skill_level}\n💡 더 자세한 분석은 /usability 명령어를 사용하세요"
        
        # 일반 입력 처리
        start_time = time.time()
        
        try:
            # 기존 처리 로직
            response = await self._process_regular_input(user_input)
            response_time = time.time() - start_time
            
            # 사용성 데이터 기록
            if self.usability_tracking_enabled:
                self.usability_analyzer.record_user_interaction(
                    user_input, response, response_time
                )
            
            # 상황별 온보딩 메시지 추가
            onboarding_message = self.onboarding_system.get_contextual_onboarding(user_input)
            if onboarding_message:
                response += f"\n\n{onboarding_message}"
            
            return response
            
        except Exception as e:
            error_response = f"처리 중 오류가 발생했습니다: {str(e)}"
            
            # 에러도 사용성 데이터에 기록
            if self.usability_tracking_enabled:
                response_time = time.time() - start_time
                self.usability_analyzer.record_user_interaction(
                    user_input, error_response, response_time
                )
            
            return error_response
    
    def _generate_usability_report(self) -> str:
        """사용성 분석 보고서 생성"""
        analysis = self.usability_analyzer.calculate_usability_score()
        
        if "error" in analysis:
            return f"⚠️ {analysis['error']}\n더 많은 상호작용 후에 분석이 가능합니다."
        
        from rich.panel import Panel
        from rich.table import Table
        
        # 점수 테이블 생성
        table = Table(title="📊 사용성 분석 결과")
        table.add_column("평가 항목", style="cyan")
        table.add_column("점수", style="green")
        table.add_column("등급", style="yellow")
        
        scores = analysis["detailed_scores"]
        score_items = [
            ("학습 진행도", scores["learning_progression"]),
            ("자립성 수준", scores["independence_level"]),
            ("세션 효율성", scores["session_efficiency"]),
            ("만족도 수준", scores["satisfaction_level"]),
            ("에러 복구 능력", scores["error_recovery"])
        ]
        
        for item_name, score in score_items:
            grade = self.usability_analyzer._score_to_grade(score).split()[0]
            table.add_row(item_name, f"{score:.1f}점", grade)
        
        # 종합 정보
        report_content = f"""
{str(table)}

🏆 종합 사용성 등급: {analysis['grade']} ({analysis['overall_usability_score']:.1f}점)
🎯 현재 숙련도: {analysis['user_skill_level']}

📈 세션 요약:
  • 총 사용 시간: {analysis['session_metrics']['duration_minutes']:.1f}분
  • 처리한 쿼리: {analysis['session_metrics']['total_queries']}개
  • 도움말 요청: {analysis['session_metrics']['help_requests']}회
  • 평균 쿼리 복잡도: {analysis['session_metrics']['average_complexity']:.1f}점

💡 개인화된 권장사항:"""
        
        for i, recommendation in enumerate(analysis['recommendations'], 1):
            report_content += f"\n  {i}. {recommendation}"
        
        panel = Panel.fit(
            report_content,
            title="사용성 분석 보고서",
            border_style="blue"
        )
        
        return str(panel)
    
    def _generate_personalized_learning_path(self) -> str:
        """개인화된 학습 경로 생성"""
        learning_path = self.learning_system.generate_learning_path()
        
        from rich.panel import Panel
        
        content = f"""
🎯 현재 수준: {learning_path['current_level']}

📚 추천 학습 단계:"""
        
        for i, step in enumerate(learning_path['recommended_next_steps'], 1):
            content += f"\n  {i}. {step}"
        
        if learning_path['practice_exercises']:
            content += "\n\n🏋️ 연습 과제:"
            for i, exercise in enumerate(learning_path['practice_exercises'], 1):
                content += f"\n  {i}. {exercise}"
        
        if learning_path['advanced_challenges']:
            content += "\n\n🚀 고급 도전 과제:"
            for i, challenge in enumerate(learning_path['advanced_challenges'], 1):
                content += f"\n  {i}. {challenge}"
        
        content += "\n\n💡 학습 진행 상황은 /usability 명령어로 확인하세요"
        
        panel = Panel.fit(
            content,
            title="개인화된 학습 경로",
            border_style="green"
        )
        
        return str(panel)
```

---

## 🧪 사용자 경험 테스트 시나리오

### 시나리오 1: 신규 사용자 온보딩 테스트

**테스트 절차**:
```
1. 새로운 CLI 세션 시작
2. 기본적인 질문들 순차 실행:
   - "안녕하세요"
   - "뭘 할 수 있나요?"
   - "노드 상태는?"
   - "더 복잡한 분석을 해주세요"
3. 각 단계에서 적절한 온보딩 메시지 확인
4. /usability로 학습 진행도 확인
```

### 시나리오 2: 숙련도 레벨 진화 테스트

**테스트 절차**:
```
1. 간단한 쿼리부터 시작 (복잡도 1-3)
2. 점진적으로 복잡한 쿼리 시도 (복잡도 4-7)
3. 고급 분석 쿼리 실행 (복잡도 8-10)
4. /skill-level로 숙련도 변화 확인
5. /learning-path로 개인화된 학습 경로 확인
```

### 시나리오 3: 사용성 개선 효과 측정

**측정 항목**:
- 도움말 요청 빈도 감소
- 에러 복구 시간 단축
- 세션당 쿼리 수 증가
- 쿼리 복잡도 향상

---

## ✅ 성공 기준

### 필수 성공 기준
- [ ] **사용성 점수 ≥ 70점**: 전체 사용성 평가 B등급 이상
- [ ] **학습 곡선 개선**: 복잡도 점진적 증가 패턴 확인
- [ ] **도움말 의존도 ≤ 20%**: 자립적 사용 능력 향상
- [ ] **에러 복구 시간 ≤ 60초**: 평균 문제 해결 시간

### 추가 성공 기준
- [ ] **개인화 효과**: 사용자별 맞춤 권장사항 제공
- [ ] **학습 효과 측정**: 세션 간 숙련도 향상 확인
- [ ] **만족도 신호 증가**: 긍정적 상호작용 패턴 개선
- [ ] **기능 사용 다양화**: 다양한 기능 영역 활용

---

## 📊 완료 후 다음 단계

Phase 3.3 완료 후:
- **사용자 피드백 수집**: 실제 사용자 테스트 및 개선사항 도출
- **지속적 사용성 모니터링**: 프로덕션 환경에서의 사용 패턴 분석
- **AI 기반 개인화**: 머신러닝을 활용한 고도화된 개인화

**기대 효과**:
- 사용자 만족도 90% 이상
- 학습 시간 50% 단축
- 사용자 이탈률 70% 감소

---

## 📝 작업 완료 체크리스트

### 사용성 분석 시스템
- [ ] `interfaces/cli/usability_analyzer.py` 구현
- [ ] 사용자 행동 분석 및 메트릭 수집 시스템
- [ ] 쿼리 복잡도 분석 알고리즘 구현
- [ ] 5가지 사용성 점수 계산 로직 구현

### 개인화 시스템
- [ ] 적응형 온보딩 시스템 구현
- [ ] 개인화된 학습 경로 생성 시스템  
- [ ] 사용자 숙련도별 맞춤 가이드 제공
- [ ] 상황별 팁 및 권장사항 시스템

### ChatSession 통합
- [ ] ChatSession에 사용성 분석 통합
- [ ] 3가지 사용성 특수 명령어 구현 (/usability, /learning-path, /skill-level)
- [ ] 실시간 온보딩 메시지 통합
- [ ] 사용성 보고서 Rich 포맷팅 구현

### 사용자 경험 검증
- [ ] 3가지 사용자 경험 테스트 시나리오 실행
- [ ] 필수 성공 기준 4가지 모두 달성
- [ ] 개인화 효과 및 학습 효과 측정
- [ ] 사용성 개선 전후 비교 분석

**완료 예상일**: 이 계획 기준 3-4시간 내 완료 가능