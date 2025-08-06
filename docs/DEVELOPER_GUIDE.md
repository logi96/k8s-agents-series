# 🚀 K8s 지능형 운영 시스템 - 개발자 가이드

완성된 개발자 경험을 위한 종합 가이드입니다.

## 📋 목차

- [빠른 시작](#-빠른-시작)
- [CLI 사용법](#-cli-사용법)
- [API 사용법](#-api-사용법)
- [개발 도구](#-개발-도구)
- [실시간 모니터링](#-실시간-모니터링)
- [문제 해결](#-문제-해결)
- [성능 최적화](#-성능-최적화)

---

## 🚀 빠른 시작

### 1단계: 자동 환경 설정 (5분 소요)

```bash
# 프로젝트 클론
git clone https://github.com/k8s-agents-series.git
cd k8s-agents-series

# 개발 환경 자동 설정
./scripts/setup-dev.sh
```

이 스크립트는 다음을 자동으로 설정합니다:
- ✅ Python 가상환경 (.venv)
- ✅ uv 패키지 매니저 설치
- ✅ 프로젝트 의존성 설치
- ✅ VSCode 설정 파일 생성
- ✅ 환경 변수 파일 생성
- ✅ pre-commit 훅 설치

### 2단계: 시스템 검증

```bash
# 가상환경 활성화
source .venv/bin/activate

# 시스템 상태 검증
k8s-ops validate
```

### 3단계: 첫 번째 실행

```bash
# CLI 대화형 모드
k8s-ops chat

# 또는 API 서버 시작
k8s-ops-api
```

---

## 🖥️ CLI 사용법

### 기본 명령어

```bash
# 대화형 채팅 모드
k8s-ops chat

# 단발성 쿼리
k8s-ops query "클러스터 상태를 분석해줘"

# 시스템 검증
k8s-ops validate

# 데모 모드 (학습용)
k8s-ops demo
```

### 고급 명령어

```bash
# 성능 벤치마크 (60초)
k8s-ops benchmark --duration 60

# 디버깅 모드
k8s-ops debug --trace --verbose

# 실시간 메트릭 조회
k8s-ops metrics --live

# 시스템 헬스 체크
k8s-ops health

# 환경 정리
k8s-ops clean --all
```

### 네임스페이스 지정

```bash
# 특정 네임스페이스 대상
k8s-ops query "Pod 상태 확인" --namespace production

# 컨텍스트 설정
k8s-ops chat --context "cluster=prod" --namespace default
```

### 실제 사용 예시

```bash
# 1. 클러스터 전체 분석
k8s-ops query "클러스터 전체 리소스 사용률을 분석하고 최적화 권장사항 제공"

# 2. 보안 스캔
k8s-ops query "전체 네임스페이스 보안 취약점 스캔 실행"

# 3. 성능 문제 해결
k8s-ops query "CPU 사용률이 높은 Pod 찾아서 원인 분석"

# 4. 배포 최적화
k8s-ops query "현재 배포의 리소스 할당 검토 및 HPA 설정 추천"
```

---

## 🌐 API 사용법

### 서버 시작

```bash
# 기본 실행 (포트 8080)
k8s-ops-api

# 다른 포트로 실행
uvicorn interfaces.api.main:app --host 0.0.0.0 --port 8000 --reload
```

### API 문서 접근

- **Swagger UI**: http://localhost:8080/docs
- **ReDoc**: http://localhost:8080/redoc
- **OpenAPI JSON**: http://localhost:8080/openapi.json

### 핵심 엔드포인트

#### 1. 자연어 쿼리 처리

```bash
curl -X POST "http://localhost:8080/api/query" \
     -H "Content-Type: application/json" \
     -d '{
       "query": "클러스터 상태를 분석해줘",
       "namespace": "default",
       "execute": false,
       "timeout": 300
     }'
```

#### 2. 시스템 상태 조회

```bash
curl "http://localhost:8080/api/system/status"
```

#### 3. 성능 벤치마크

```bash
curl -X POST "http://localhost:8080/api/system/benchmark" \
     -H "Content-Type: application/json" \
     -d '{
       "duration": 60,
       "metrics": ["cpu", "memory", "response_time"]
     }'
```

### WebSocket 실시간 스트리밍

#### JavaScript 예시

```javascript
// 실시간 메트릭 구독
const metricsWs = new WebSocket('ws://localhost:8080/api/ws/metrics');

metricsWs.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    if (data.type === 'metrics_update') {
        console.log('CPU 사용률:', data.metrics.cpu_usage);
        console.log('메모리 사용률:', data.metrics.memory_usage);
        console.log('응답시간:', data.metrics.avg_response_time);
    }
};

// 실시간 로그 구독
const logsWs = new WebSocket('ws://localhost:8080/api/ws/logs');

logsWs.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    if (data.type === 'log_entry') {
        console.log(`[${data.entry.level}] ${data.entry.message}`);
    }
};
```

#### Python 예시

```python
import asyncio
import websockets
import json

async def monitor_metrics():
    uri = "ws://localhost:8080/api/ws/metrics"
    
    async with websockets.connect(uri) as websocket:
        async for message in websocket:
            data = json.loads(message)
            
            if data["type"] == "metrics_update":
                metrics = data["metrics"]
                print(f"CPU: {metrics['cpu_usage']:.1f}%")
                print(f"Memory: {metrics['memory_usage']:.1f}%")
                print(f"Response Time: {metrics['avg_response_time']:.1f}ms")

# 실행
asyncio.run(monitor_metrics())
```

---

## 🔧 개발 도구

### 1. 시스템 검증 도구

```bash
# 전체 시스템 검증
k8s-ops validate

# API를 통한 검증
curl "http://localhost:8080/api/system/validate"
```

**검증 항목:**
- ✅ Kubernetes API 연결
- ✅ MCP 서버 상태 (3개)
- ✅ Agent 초기화 상태
- ✅ 시스템 리소스 (메모리, 디스크)
- ✅ Python 환경 및 의존성

### 2. 디버깅 도구

```bash
# 상세 디버그 정보
k8s-ops debug --verbose --trace

# API를 통한 디버그 정보
curl "http://localhost:8080/api/debug/info"
```

**디버그 정보:**
- 🖥️ 시스템 정보 (Python 버전, PID, 작업 디렉토리)
- 🌍 환경 변수 설정
- 📦 의존성 패키지 상태
- 🔗 MCP 연결 상태

### 3. 성능 벤치마크

```bash
# CLI 벤치마크 (60초)
k8s-ops benchmark --duration 60

# API 벤치마크
curl -X POST "http://localhost:8080/api/system/benchmark" \
     -H "Content-Type: application/json" \
     -d '{"duration": 30}'
```

**측정 메트릭:**
- 📊 CPU 사용률 (평균, 최대)
- 💾 메모리 사용률 (평균, 최대)  
- ⏱️ 응답 시간 (평균, 최대)
- 🔗 활성 연결 수
- 💡 성능 개선 권장사항

### 4. 개발 환경 설정

```bash
# 개발 환경 재설정
k8s-ops setup

# API를 통한 설정
curl -X POST "http://localhost:8080/api/dev/setup"
```

---

## 📊 실시간 모니터링

### CLI 기반 모니터링

```bash
# 실시간 메트릭 조회 (30초)
k8s-ops metrics --live --duration 30

# 특정 Agent 로그
k8s-ops logs --agent ops --tail 100

# 시스템 헬스 체크
k8s-ops health
```

### WebSocket 기반 실시간 대시보드

다음 HTML 파일을 생성하여 브라우저에서 실시간 모니터링:

```html
<!DOCTYPE html>
<html>
<head>
    <title>K8s Ops 실시간 모니터링</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
</head>
<body>
    <div id="cpu-chart"></div>
    <div id="memory-chart"></div>
    <div id="logs"></div>

    <script>
        // 실시간 메트릭 차트
        const metricsWs = new WebSocket('ws://localhost:8080/api/ws/metrics');
        const cpuData = {x: [], y: []};
        const memoryData = {x: [], y: []};
        
        metricsWs.onmessage = (event) => {
            const data = JSON.parse(event.data);
            
            if (data.type === 'metrics_update') {
                const timestamp = new Date(data.timestamp);
                const metrics = data.metrics;
                
                // CPU 차트 업데이트
                cpuData.x.push(timestamp);
                cpuData.y.push(metrics.cpu_usage);
                
                Plotly.redraw('cpu-chart', [{
                    x: cpuData.x.slice(-60), // 최근 60개 포인트
                    y: cpuData.y.slice(-60),
                    type: 'scatter'
                }]);
                
                // 메모리 차트 업데이트
                memoryData.x.push(timestamp);
                memoryData.y.push(metrics.memory_usage);
                
                Plotly.redraw('memory-chart', [{
                    x: memoryData.x.slice(-60),
                    y: memoryData.y.slice(-60),
                    type: 'scatter'
                }]);
            }
        };
        
        // 실시간 로그
        const logsWs = new WebSocket('ws://localhost:8080/api/ws/logs');
        const logsDiv = document.getElementById('logs');
        
        logsWs.onmessage = (event) => {
            const data = JSON.parse(event.data);
            
            if (data.type === 'log_entry') {
                const entry = data.entry;
                const logLine = `[${entry.level}] ${entry.timestamp} - ${entry.message}`;
                logsDiv.innerHTML += logLine + '<br>';
                logsDiv.scrollTop = logsDiv.scrollHeight;
            }
        };
    </script>
</body>
</html>
```

---

## 🔍 문제 해결

### 일반적인 문제와 해결책

#### 1. MCP 서버 연결 실패

```bash
# 문제 확인
k8s-ops debug --verbose

# 해결책
# 1. MCP 서버 상태 확인
curl http://localhost:8081/health  # kubernetes-mcp-server
curl http://localhost:8082/health  # kubescape-mcp-server  
curl http://localhost:8083/health  # kom-mcp-server

# 2. 서버 재시작 (개발 환경)
docker-compose restart mcp-servers
```

#### 2. kubectl 연결 문제

```bash
# Kubernetes 클러스터 연결 확인
kubectl cluster-info

# 컨텍스트 확인 및 변경
kubectl config current-context
kubectl config use-context your-cluster-context
```

#### 3. 메모리 부족

```bash
# 현재 메모리 사용률 확인
k8s-ops metrics

# 해결책
# 1. 불필요한 프로세스 종료
# 2. Agent 수 제한 (config/settings.yaml)
# 3. 배치 크기 조정
```

#### 4. 응답 시간 느림

```bash
# 성능 벤치마크 실행
k8s-ops benchmark --duration 30

# 해결책
# 1. MCP 서버 성능 최적화
# 2. Agent 병렬 처리 증가
# 3. 캐싱 활성화
```

### 로그 및 디버그

```bash
# 상세 로그 확인
k8s-ops logs --level DEBUG --tail 200

# 특정 Agent 추적
k8s-ops debug --trace --agent ops

# API 서버 로그
tail -f /var/log/k8s-ops/api.log
```

---

## ⚡ 성능 최적화

### 1. 시스템 설정 최적화

**환경 변수 튜닝 (.env.development)**

```bash
# 성능 설정
MAX_WORKERS=8              # CPU 코어 수에 맞게 조정
TIMEOUT_SECONDS=600        # 복잡한 쿼리용
BATCH_SIZE=10              # 배치 처리 크기

# 메모리 최적화
MAX_MEMORY_MB=2048         # 최대 메모리 사용량
CACHE_SIZE=1000            # 캐시 항목 수

# MCP 연결 최적화
MCP_POOL_SIZE=5            # 연결 풀 크기
MCP_TIMEOUT=30             # MCP 타임아웃
```

### 2. Agent 설정 최적화

**config/agent_config.yaml**

```yaml
master_orchestrator:
  max_concurrent_agents: 3
  timeout_seconds: 300
  
ops_agent:
  cache_enabled: true
  cache_ttl: 300
  
security_agent:
  parallel_scans: 2
  skip_low_priority: true
```

### 3. 모니터링 및 알림

```bash
# 성능 지표 수집
k8s-ops metrics --live --duration 300 > performance.log

# 임계값 모니터링
k8s-ops benchmark --duration 60 | grep -E "(CPU|Memory|Response)"
```

**성능 기준:**
- 🎯 **응답시간**: <3초 (평균), <10초 (95%)
- 🎯 **CPU 사용률**: <70% (평균), <90% (최대)
- 🎯 **메모리 사용률**: <80% (평균), <95% (최대)
- 🎯 **동시 처리**: >5개 쿼리

### 4. 배포 최적화

```bash
# 프로덕션 배포 전 검증
k8s-ops validate
k8s-ops benchmark --duration 180
k8s-ops health

# 리소스 사용량 최적화
docker stats k8s-ops-api
kubectl top pods -n k8s-ops
```

---

## 📈 Success Metrics 달성 확인

### 개발자 경험 지표

```bash
# 1. CLI 복합 쿼리 처리 (목표: 95% 성공률)
k8s-ops query "클러스터 전체 분석하고 보안 스캔 후 배포 최적화 권장사항 제공"

# 2. 환경 설정 시간 (목표: 5분 이내)
time ./scripts/setup-dev.sh

# 3. 문제 파악 시간 (목표: 1분 이내)  
k8s-ops debug --verbose

# 4. 신규 개발자 온보딩 (목표: 30분 이내)
# - setup-dev.sh 실행: 5분
# - 문서 읽기: 10분  
# - 첫 쿼리 실행: 5분
# - API 테스트: 10분
```

### 시스템 성능 지표

```bash
# API 문서 자동 생성 확인
curl "http://localhost:8080/openapi.json" | jq .

# 실시간 모니터링 동작 확인
k8s-ops metrics --live --duration 10
```

---

## 🎓 학습 리소스

### 1. 데모 모드로 학습

```bash
# 대화형 데모 (각 시나리오 설명 포함)
k8s-ops demo

# 비대화형 데모 (연속 실행)
k8s-ops demo --no-interactive
```

### 2. 실제 시나리오 연습

```bash
# 시나리오 1: 성능 문제 해결
k8s-ops query "메모리 사용률이 높은 Pod를 찾아서 원인 분석하고 해결방안 제시"

# 시나리오 2: 보안 강화
k8s-ops query "클러스터 전체 보안 취약점 스캔하고 우선순위별 해결방안 제시"

# 시나리오 3: 배포 최적화
k8s-ops query "현재 배포 설정을 분석하고 리소스 효율성 개선 방안 제시"
```

### 3. 고급 기능 활용

```bash
# WebSocket 활용한 실시간 대시보드 구축
# JavaScript/Python 예제 코드 참고

# 사용자 정의 Agent 개발
# agents/ 디렉토리 구조 참고

# MCP 서버 확장
# mcp_wrappers/ 디렉토리 참고
```

---

## 🤝 기여 가이드

개발자 경험 개선에 기여하고 싶다면:

1. **피드백 제공**: 사용 중 불편한 점이나 개선 아이디어
2. **버그 리포트**: 재현 가능한 상세한 정보와 함께
3. **기능 요청**: 구체적인 사용 사례와 함께
4. **문서 개선**: 명확하지 않은 부분이나 추가 예제

### 개발 기여 절차

```bash
# 1. 포크 및 클론
git clone https://github.com/your-username/k8s-agents-series.git

# 2. 개발 환경 설정
./scripts/setup-dev.sh

# 3. 기능 브랜치 생성
git checkout -b feature/improve-developer-experience

# 4. 개발 및 테스트
uv run pytest
k8s-ops validate

# 5. 커밋 및 PR 생성
git commit -m "feat: improve CLI user experience"
git push origin feature/improve-developer-experience
```

---

## 📞 지원 및 문의

- **GitHub Issues**: 버그 리포트 및 기능 요청
- **Discussions**: 일반적인 질문 및 토론
- **이메일**: support@k8s-ops.dev
- **문서**: 이 가이드 및 API 문서 (/docs 엔드포인트)

---

**즐거운 K8s 운영 자동화 개발 되세요! 🚀**