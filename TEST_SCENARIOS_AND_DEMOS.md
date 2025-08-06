# K8s Intelligent Operations System - 테스트 시나리오 및 데모

## 📋 개요

이 문서는 K8s Intelligent Operations System의 핵심 기능을 체험할 수 있는 테스트 시나리오와 실제 데모를 제공합니다. 설치 후 즉시 시스템의 동작을 확인하고 주요 기능을 테스트할 수 있습니다.

## 🎯 테스트 목표

- **설치 검증**: 패키지가 올바르게 설치되었는지 확인
- **기본 기능**: CLI와 API 서버의 핵심 기능 동작 확인
- **사용자 경험**: 실제 사용 시나리오에서의 반응성 테스트
- **안정성**: 다양한 입력과 상황에서의 안정성 검증

## 🚀 기본 설치 검증 시나리오

### 시나리오 1: 패키지 설치 확인

**목표**: 패키지가 올바르게 설치되고 명령어가 인식되는지 확인

```bash
# 1. 설치 확인
pip show k8s-intelligent-ops

# 2. CLI 명령어 확인
k8s-ops --help

# 3. API 서버 명령어 확인
k8s-ops-api --help

# 4. 버전 정보 확인
python -c "import interfaces.cli.main; print('CLI module imported successfully')"
python -c "import interfaces.api.main; print('API module imported successfully')"
```

**예상 결과**:
- ✅ 패키지 정보가 올바르게 표시됨
- ✅ 도움말이 한국어/영어로 표시됨
- ✅ 모든 명령어가 인식됨
- ✅ 모듈 import 성공

### 시나리오 2: CLI 기본 기능 테스트

**목표**: CLI의 핵심 명령어들이 정상적으로 동작하는지 확인

```bash
# 1. 도움말 시스템 테스트
k8s-ops --help
k8s-ops chat --help
k8s-ops analyze --help
k8s-ops optimize --help
k8s-ops scan --help
k8s-ops troubleshoot --help

# 2. 기본 명령어 실행 테스트
k8s-ops analyze pods
k8s-ops scan cluster
k8s-ops optimize --help

# 3. 에러 처리 테스트
k8s-ops nonexistent-command 2>&1 | head -5
```

**예상 결과**:
- ✅ 모든 도움말이 올바르게 표시
- ✅ Rich 포맷팅이 적용된 출력
- ✅ 잘못된 명령어에 대한 적절한 에러 메시지

## 🎮 대화형 채팅 모드 데모

### 데모 1: 기본 채팅 기능

**목표**: 대화형 채팅 모드의 기본 기능 확인

```bash
# 채팅 모드 시작
k8s-ops chat

# 다음 명령어들을 순서대로 입력:
```

**입력 시퀀스**:
```
help
/help
?
history
/history
/clear
exit
```

**예상 동작**:
- ✅ 채팅 모드 시작 메시지 표시
- ✅ 각 명령어에 대한 적절한 응답
- ✅ 도움말 명령어들이 올바르게 인식됨
- ✅ 히스토리 관리 기능 동작
- ✅ 안전한 종료

### 데모 2: 빈 입력 및 특수 케이스 처리

```bash
k8s-ops chat

# 다음을 테스트:
# - 빈 입력 (Enter만 누름)
# - 공백만 입력
# - 매우 긴 입력
# - 특수 문자 입력
# - Ctrl+C로 중단
```

**예상 동작**:
- ✅ 빈 입력에 대한 적절한 안내 메시지
- ✅ 특수 문자 입력 처리
- ✅ Ctrl+C 시 안전한 종료

## 🖥️ API 서버 데모

### 데모 3: API 서버 기본 기능

**목표**: API 서버의 기본 엔드포인트 동작 확인

```bash
# 1. API 서버 시작 (백그라운드)
k8s-ops-api &
API_PID=$!

# 잠시 대기 (서버 시작 시간)
sleep 2

# 2. 기본 엔드포인트 테스트
echo "=== Root Endpoint ==="
curl -s http://127.0.0.1:8080/ | jq '.' || curl -s http://127.0.0.1:8080/

echo -e "\n=== Health Check ==="
curl -s http://127.0.0.1:8080/health | jq '.' || curl -s http://127.0.0.1:8080/health

echo -e "\n=== API Info ==="
curl -s http://127.0.0.1:8080/api/info | jq '.' || curl -s http://127.0.0.1:8080/api/info

# 3. HTTP 메서드 테스트
echo -e "\n=== OPTIONS Request ==="
curl -s -X OPTIONS http://127.0.0.1:8080/ -I

# 4. 존재하지 않는 엔드포인트 테스트
echo -e "\n=== 404 Test ==="
curl -s http://127.0.0.1:8080/nonexistent -I | head -3

# 5. 서버 종료
kill $API_PID 2>/dev/null
echo -e "\n=== API Server Test Complete ==="
```

**예상 결과**:
```json
// Root Endpoint
{"message": "K8s Intelligent Operations API Server"}

// Health Check
{"status": "healthy"}

// API Info
{
  "name": "K8s Intelligent Operations API",
  "version": "0.1.0",
  "description": "Kubernetes Intelligent Operations Assistant API Server"
}
```

### 데모 4: API 서버 에러 처리

```bash
# 1. 포트 충돌 테스트
k8s-ops-api --port 8080 &
sleep 1
k8s-ops-api --port 8080  # 같은 포트로 두 번째 시작 (에러 발생 예상)

# 2. 잘못된 포트 테스트
k8s-ops-api --port 99999  # 유효하지 않은 포트

# 3. 서버 시작/중지 안정성
k8s-ops-api &
API_PID=$!
sleep 1
kill -INT $API_PID  # Ctrl+C 시뮬레이션
wait $API_PID
echo "Exit code: $?"
```

## 🔧 고급 기능 테스트 시나리오

### 시나리오 3: Rich 포맷팅 확인

**목표**: CLI 출력의 Rich 포맷팅 기능 확인

```bash
# 1. 분석 결과 테이블 표시
k8s-ops analyze pods

# 2. 스캔 결과 패널 표시
k8s-ops scan critical

# 3. 진행 상황 표시
k8s-ops analyze full-report

# 4. 트리 구조 표시
k8s-ops analyze hierarchy
```

**확인 사항**:
- ✅ 컬러풀한 테이블 출력
- ✅ 진행 상태바 표시
- ✅ 패널과 박스 형태의 출력
- ✅ 계층 구조 트리 표시

### 시나리오 4: 명령어 옵션 테스트

```bash
# 1. 네임스페이스 옵션 테스트
k8s-ops analyze --namespace kube-system
k8s-ops scan --namespace default

# 2. 확인 옵션 테스트
k8s-ops optimize cluster --confirm

# 3. 대화형 옵션 테스트
k8s-ops troubleshoot --interactive

# 4. Verbose 옵션 테스트
k8s-ops chat --verbose
```

## 🧪 스트레스 테스트 시나리오

### 시나리오 5: 동시성 테스트

**목표**: 여러 프로세스 동시 실행 안정성 확인

```bash
# 1. 여러 CLI 명령 동시 실행
k8s-ops analyze &
k8s-ops scan &
k8s-ops optimize --help &
wait

# 2. API 서버 동시 요청
k8s-ops-api &
API_PID=$!
sleep 2

# 동시 요청 발송
for i in {1..10}; do
  curl -s http://127.0.0.1:8080/health &
done
wait

# 서버 종료
kill $API_PID
```

### 시나리오 6: 메모리 및 성능 테스트

```bash
# 1. 메모리 사용량 체크
echo "=== Memory Usage Test ==="
python -c "
import psutil, os
import interfaces.cli.main
import interfaces.api.main

process = psutil.Process(os.getpid())
print(f'Memory usage: {process.memory_info().rss / 1024 / 1024:.1f} MB')
print('Modules loaded successfully')
"

# 2. 응답 시간 테스트
echo "=== Response Time Test ==="
time k8s-ops --help > /dev/null
time k8s-ops analyze --help > /dev/null
```

## 📊 자동화된 테스트 스크립트

### 전체 테스트 실행 스크립트

```bash
#!/bin/bash
# test_all_scenarios.sh

set -e

echo "🚀 K8s Intelligent Operations System - 전체 테스트 시작"
echo "============================================="

# 테스트 결과 로그
LOG_FILE="test_results_$(date +%Y%m%d_%H%M%S).log"
exec 1> >(tee -a "$LOG_FILE")
exec 2> >(tee -a "$LOG_FILE" >&2)

echo "📋 1. 기본 설치 확인..."
if k8s-ops --help > /dev/null 2>&1; then
    echo "✅ CLI 설치 확인 완료"
else
    echo "❌ CLI 설치 실패"
    exit 1
fi

if k8s-ops-api --help > /dev/null 2>&1; then
    echo "✅ API 서버 설치 확인 완료"
else
    echo "❌ API 서버 설치 실패"
    exit 1
fi

echo "🎮 2. CLI 기본 기능 테스트..."
k8s-ops analyze --help > /dev/null && echo "✅ analyze 명령어 OK"
k8s-ops scan --help > /dev/null && echo "✅ scan 명령어 OK"
k8s-ops optimize --help > /dev/null && echo "✅ optimize 명령어 OK"

echo "🖥️  3. API 서버 테스트..."
k8s-ops-api &
API_PID=$!
sleep 3

if curl -s http://127.0.0.1:8080/health | grep -q "healthy"; then
    echo "✅ API 서버 Health Check OK"
else
    echo "❌ API 서버 Health Check 실패"
fi

if curl -s http://127.0.0.1:8080/api/info | grep -q "K8s"; then
    echo "✅ API Info 엔드포인트 OK"
else
    echo "❌ API Info 엔드포인트 실패"
fi

kill $API_PID 2>/dev/null
wait $API_PID 2>/dev/null || true

echo "🎉 전체 테스트 완료!"
echo "📄 결과 로그: $LOG_FILE"
```

### 간단한 연기 테스트

```bash
#!/bin/bash
# demo_showcase.sh

echo "🎭 K8s Intelligent Operations System - 라이브 데모"
echo "================================================"

echo -e "\n🔧 1. CLI 도움말 시연"
k8s-ops --help

echo -e "\n📊 2. 분석 기능 시연"
k8s-ops analyze pods

echo -e "\n🔍 3. 스캔 기능 시연"
k8s-ops scan cluster

echo -e "\n🖥️  4. API 서버 시연"
echo "API 서버를 시작합니다..."
k8s-ops-api &
API_PID=$!
sleep 2

echo "Health Check 요청:"
curl -s http://127.0.0.1:8080/health | jq '.'

echo -e "\nAPI 정보 요청:"
curl -s http://127.0.0.1:8080/api/info | jq '.'

kill $API_PID 2>/dev/null
echo -e "\n✨ 데모 완료!"
```

## 📈 성공 기준

### 통과 기준
- **설치**: 모든 명령어가 인식되고 실행됨
- **CLI**: 도움말과 기본 명령어가 정상 작동
- **API**: 모든 엔드포인트가 올바른 응답 반환
- **안정성**: 에러 상황에서도 안전하게 종료
- **성능**: 명령어 응답 시간 < 2초

### 추가 확인 사항
- Rich 포맷팅이 올바르게 적용됨
- 한국어 메시지가 정확히 표시됨
- 메모리 사용량이 합리적 범위 내
- 포트 충돌 등 에러 상황 적절히 처리

## 🐛 문제 발생 시 대응

### 일반적인 문제
1. **명령어를 찾을 수 없음**: PATH 설정 또는 재설치 필요
2. **API 서버 시작 실패**: 포트 충돌 확인
3. **Rich 포맷팅 깨짐**: 터미널 호환성 확인
4. **한국어 깨짐**: 인코딩 설정 확인

### 로그 및 디버깅
```bash
# 상세 로그 활성화
export PYTHONPATH=$PWD
export LOG_LEVEL=DEBUG

# 테스트 실행
k8s-ops --help 2>&1 | tee debug.log
```

---

*이 테스트 시나리오는 실제 사용자 환경에서의 검증을 위해 설계되었습니다.*
*마지막 업데이트: 2025-08-04*