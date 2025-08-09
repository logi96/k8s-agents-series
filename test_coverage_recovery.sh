#!/bin/bash
# K8s 테스트 커버리지 복구 스크립트
# 27.99% → 2% 급락 문제 해결

echo "🔧 K8s Intelligent Operations - 테스트 커버리지 복구 시작"
echo "======================================================="

# 1. 환경 설정 확인
echo "1️⃣  Python 환경 확인..."
python --version
pytest --version

# 2. 의존성 재설치 (uv 기반)
echo "2️⃣  의존성 재설치..."
uv sync --dev

# 3. 캐시 정리
echo "3️⃣  테스트 캐시 정리..."
rm -rf .pytest_cache/
rm -rf __pycache__/
find . -name "*.pyc" -delete
find . -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true

# 4. 설정 검증
echo "4️⃣  pytest 설정 검증..."
pytest --collect-only -q | head -20

# 5. 기본 유닛 테스트만 실행 (빠른 검증)
echo "5️⃣  기본 유닛 테스트 실행..."
pytest tests/unit/shared/test_pee_cycle_manager.py::TestPEECycleState::test_pee_cycle_state_creation -v --tb=short

# 6. 커버리지 측정 (단일 파일)
echo "6️⃣  커버리지 측정 테스트..."
pytest tests/unit/shared/test_pee_cycle_manager.py::TestPEECycleState -v --cov=agents.shared.pee_cycle_manager --cov-report=term-missing

echo "✅ 복구 스크립트 완료"
echo "📊 다음 명령어로 전체 테스트 실행:"
echo "   pytest -v --cov=agents --cov=interfaces --cov=mcp_wrappers --tb=short"