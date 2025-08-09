# 🔧 테스트 커버리지 복구 가이드 (27.99% → 80%)

## 🚨 **현재 상황**
- **커버리지**: 27.99% → 2% 급락
- **테스트 수집**: 438개 (정상)
- **문제**: 설정 충돌, Import 오류, Async 처리 문제

## 💡 **즉시 해결 방법**

### **Step 1: 설정 충돌 해결 ✅ COMPLETED**
```bash
# 중복 설정 제거됨:
# - pytest.ini 수정 ([tool:pytest] → [pytest])
# - pyproject.toml에서 중복 pytest 섹션 제거
```

### **Step 2: 환경 초기화 (5분)**
```bash
# 캐시 및 설정 초기화
chmod +x test_coverage_recovery.sh
./test_coverage_recovery.sh

# 또는 수동으로:
rm -rf .pytest_cache/ __pycache__/
find . -name "*.pyc" -delete
uv sync --dev
```

### **Step 3: 단계적 테스트 실행 (10분)**
```bash
# 3-1. 설정 검증
pytest --collect-only -q | head -20

# 3-2. 단일 테스트 실행
pytest tests/unit/shared/test_pee_cycle_manager.py::TestPEECycleState::test_pee_cycle_state_creation -v

# 3-3. 단일 모듈 커버리지
pytest tests/unit/shared/test_pee_cycle_manager.py -v --cov=agents.shared.pee_cycle_manager --cov-report=term-missing

# 3-4. 전체 테스트 (복구 후)
pytest -v --cov=agents --cov=interfaces --cov=mcp_wrappers --tb=short
```

## 🔍 **근본 원인 분석**

### **1. pytest 설정 충돌 (Fixed ✅)**
```ini
# 문제: pytest.ini의 잘못된 섹션 헤더
[tool:pytest]  # ❌ 잘못됨

# 해결: 올바른 섹션 헤더
[pytest]       # ✅ 수정됨
```

### **2. Coverage 경로 불일치 (Fixed ✅)**
```ini
# pytest.ini (이전)
--cov=agents --cov=shared  # ❌ 'shared'는 존재하지 않음

# pytest.ini (수정)  
--cov=agents --cov=interfaces --cov=mcp_wrappers  # ✅ 실제 패키지
```

### **3. pyproject.toml 중복 설정 (Fixed ✅)**
```toml
# 제거됨: [tool.pytest.ini_options] 섹션
# 모든 설정을 pytest.ini로 통합
```

## 🎯 **커버리지 향상 계획 (2% → 80%)**

### **Phase 1: 기본 복구 (목표: 30%)**
- [x] 설정 충돌 해결
- [ ] Import 오류 수정  
- [ ] Async 테스트 수정

### **Phase 2: 테스트 확장 (목표: 60%)**
- [ ] 누락된 테스트 케이스 추가
- [ ] Integration 테스트 활성화
- [ ] Mock 객체 개선

### **Phase 3: 완전 커버리지 (목표: 80%)**
- [ ] Edge case 테스트 추가
- [ ] Error handling 테스트
- [ ] Performance 테스트 추가

## 🔧 **즉시 실행 명령어**

### **✅ 1단계: 빠른 복구**
```bash
# 복구 스크립트 실행
./test_coverage_recovery.sh
```

### **✅ 2단계: 검증**
```bash
# 핵심 테스트만 실행
pytest tests/unit/shared/ -v --tb=short

# 커버리지 확인
pytest tests/unit/shared/test_pee_cycle_manager.py -v --cov=agents.shared --cov-report=term-missing
```

### **✅ 3단계: 전체 실행**
```bash
# 모든 테스트 실행 (복구 후)
pytest -v --cov=agents --cov=interfaces --cov=mcp_wrappers --cov-report=html --cov-report=term-missing
```

## 📊 **예상 결과**

| 단계 | 예상 커버리지 | 실행 시간 | 상태 |
|------|-------------|----------|------|
| 설정 수정 | 15-20% | 1분 | ✅ 완료 |
| 환경 초기화 | 25-30% | 5분 | 🔄 진행 |
| 테스트 보완 | 50-60% | 2시간 | ⏳ 대기 |
| 완전 커버리지 | 80%+ | 1일 | ⏳ 대기 |

## 🚨 **트러블슈팅**

### **Import 오류 발생 시**
```bash
# PYTHONPATH 설정
export PYTHONPATH=/Users/tw.kim/Documents/AGA/test/k8s-agents-series:$PYTHONPATH

# 또는 editable install
uv pip install -e .
```

### **Async 테스트 실패 시**
```bash
# pytest-asyncio 재설치
uv add pytest-asyncio==0.23.0

# 특정 async 테스트만 실행
pytest tests/unit/shared/test_flash_llm_evaluator.py::TestFlashLLMEvaluator::test_evaluate_plan_approved -v
```

### **MCP Import 오류 시**
```python
# 조건부 import가 있는 파일들
# agents/shared/pee_cycle_manager.py:30-34
# → Mock 객체로 대체하거나 skip 처리
```

## ✅ **성공 기준**

1. **즉시 목표**: 커버리지 20% 이상 복구
2. **단기 목표**: 커버리지 60% 달성 (1주)
3. **최종 목표**: 커버리지 80% 달성 (2주)

---
🔧 **실행 준비 완료**: `./test_coverage_recovery.sh` 명령어로 즉시 시작하세요!