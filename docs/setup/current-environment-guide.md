# K8s Agents Series - 현재 환경 설정 가이드

> **현재 상태**: Phase 5 완료 (Agent 개발환경 준비 완료)  
> **작성일**: 2025-08-04  
> **대상**: 운영자, 개발자, 향후 진행 시 참고용

## 📋 목차

1. [환경 개요](#환경-개요)
2. [Docker Desktop Kubernetes 설정](#docker-desktop-kubernetes-설정)
3. [kubectl 구성](#kubectl-구성)
4. [MCP 서버 설정](#mcp-서버-설정)
5. [프로젝트 네임스페이스 및 워크로드](#프로젝트-네임스페이스-및-워크로드)
6. [상태 확인 명령어](#상태-확인-명령어)
7. [문제 해결 가이드](#문제-해결-가이드)
8. [향후 관리 포인트](#향후-관리-포인트)

---

## 환경 개요

### 🎯 현재 완료된 Phase
- ✅ **Phase 0**: Docker Desktop 환경 완전 정리
- ✅ **Phase 1**: Docker Desktop K8s 깨끗한 활성화 및 클러스터 초기화
- ✅ **Phase 2**: 프로젝트 전용 네임스페이스 구성
- ✅ **Phase 3**: 테스트용 기본 워크로드 배포
- ✅ **Phase 4**: kubernetes-mcp-server 설치 및 구성
- ✅ **Phase 5**: Agent 개발환경 준비 및 기본 설정

### 📊 시스템 구성 요약

```yaml
Kubernetes 클러스터:
  플랫폼: Docker Desktop (로컬)
  컨텍스트: docker-desktop
  제어 평면: https://127.0.0.1:51520
  상태: 정상 동작

프로젝트 네임스페이스:
  개발: k8s-ops-dev (기본 네임스페이스)
  테스트: k8s-ops-test
  모니터링: k8s-ops-monitoring

MCP 서버:
  타입: Node.js 기반 mcp-server-kubernetes
  버전: v2.7.0
  위치: ./third-party/mcp-server-kubernetes/
  보안: 취약점 해결 완료 (npm audit fix)
  도구: 21개 kubectl 래핑 도구 지원
  통신: JSON-RPC 프로토콜

Python 프로젝트:
  Python: 3.11+
  패키지 매니저: uv
  주요 의존성: fastapi, kubernetes, pydantic
  테스트: pytest, mypy, ruff 품질 검증 완료
```

---

## Docker Desktop Kubernetes 설정

### 현재 상태
- **플랫폼**: Docker Desktop for Mac
- **K8s 버전**: Docker Desktop 내장 K8s
- **접근 URL**: `https://127.0.0.1:51520`
- **DNS**: CoreDNS 정상 동작

### 활성화 확인
```bash
# 클러스터 상태 확인
kubectl cluster-info

# 예상 출력:
# Kubernetes control plane is running at https://127.0.0.1:51520
# CoreDNS is running at https://127.0.0.1:51520/api/v1/namespaces/kube-system/services/kube-dns:dns/proxy
```

### Docker Desktop 재시작 시 필요 작업
1. Docker Desktop 앱에서 Settings → Kubernetes → Enable Kubernetes 체크
2. Apply & Restart 클릭
3. 클러스터 활성화 대기 (2-3분)

---

## kubectl 구성

### 현재 컨텍스트 설정
```bash
# 현재 활성 컨텍스트
kubectl config current-context
# 출력: docker-desktop

# 기본 네임스페이스
kubectl config view --minify -o jsonpath='{..namespace}'
# 출력: k8s-ops-dev
```

### 사용 가능한 컨텍스트
```bash
kubectl config get-contexts
# CURRENT   NAME             CLUSTER          AUTHINFO         NAMESPACE
# *         docker-desktop   docker-desktop   docker-desktop   k8s-ops-dev
```

### 컨텍스트 관리
```bash
# docker-desktop 컨텍스트로 전환 (필요시)
kubectl config use-context docker-desktop

# 기본 네임스페이스를 k8s-ops-dev로 설정
kubectl config set-context docker-desktop --namespace=k8s-ops-dev
```

---

## MCP 서버 설정

### 서버 정보
- **위치**: `./third-party/mcp-server-kubernetes/`
- **버전**: v2.7.0
- **Node.js**: v17.5.0 (`/Users/tw.kim/.nvm/versions/node/v17.5.0/bin/node`)
- **보안 상태**: 취약점 해결 완료

### 구성 파일
**위치**: `config/mcp-servers.json`
```json
{
  "kubernetes-mcp-server": {
    "command": "/Users/tw.kim/.nvm/versions/node/v17.5.0/bin/node",
    "args": ["./third-party/mcp-server-kubernetes/dist/index.js"],
    "env": {
      "KUBECONFIG": "/Users/tw.kim/.kube/config"
    },
    "description": "Kubernetes MCP server for cluster operations (v2.7.0 - security fixed)",
    "version": "2.7.0",
    "security_status": "vulnerabilities_fixed"
  }
}
```

### 빌드 상태 확인
```bash
# 빌드된 파일 확인
ls -la third-party/mcp-server-kubernetes/dist/
# index.js 파일이 실행 가능해야 함 (-rwxr-xr-x)
```

### MCP 서버 재빌드 (필요시)
```bash
cd third-party/mcp-server-kubernetes
npm run build
cd ../..
```

### 지원되는 도구 (21개)
- `kubectl_get`, `kubectl_describe`, `kubectl_apply`, `kubectl_delete`
- `kubectl_create`, `kubectl_logs`, `kubectl_scale`, `kubectl_patch`
- `kubectl_rollout`, `kubectl_context`, `explain_resource`  
- `install_helm_chart`, `upgrade_helm_chart`, `uninstall_helm_chart`
- `port_forward`, `stop_port_forward`, `exec_in_pod`
- `list_api_resources`, `kubectl_generic`, `ping`, `cleanup`

---

## 프로젝트 네임스페이스 및 워크로드

### 네임스페이스 구성
```bash
# 프로젝트 네임스페이스 확인
kubectl get namespaces k8s-ops-dev k8s-ops-test k8s-ops-monitoring

# 리소스 쿼타 확인
kubectl describe quota -n k8s-ops-dev
kubectl describe quota -n k8s-ops-test  
kubectl describe quota -n k8s-ops-monitoring
```

### 현재 배포된 워크로드

#### k8s-ops-dev 네임스페이스
```yaml
Deployment: redis-test
  Replicas: 1/1 Running
  Service: redis-service (ClusterIP: 10.96.165.136:6379)
```

#### k8s-ops-test 네임스페이스  
```yaml
Deployment: test-app (busybox)
  Replicas: 1/1 Running
  Service: nginx-test-service (ClusterIP: 10.96.82.107:80)
```

#### k8s-ops-monitoring 네임스페이스
```yaml
Deployment: monitoring-agent
  Replicas: 1/1 Running  
  Service: monitoring-service (ClusterIP: 10.96.208.154:8080)
```

---

## 상태 확인 명령어

### 🔍 종합 상태 점검
```bash
# 1. 클러스터 연결 확인
kubectl cluster-info

# 2. 현재 컨텍스트 확인  
kubectl config current-context

# 3. 프로젝트 워크로드 상태
kubectl get pods,deployments,services -n k8s-ops-dev
kubectl get pods,deployments,services -n k8s-ops-test
kubectl get pods,deployments,services -n k8s-ops-monitoring

# 4. MCP 서버 빌드 상태
ls -la third-party/mcp-server-kubernetes/dist/index.js

# 5. Node.js 버전 확인
/Users/tw.kim/.nvm/versions/node/v17.5.0/bin/node --version
```

### 🚀 MCP 통합 테스트
```bash
# Agent ↔ MCP 서버 통합 테스트 실행
python tests/integration/test_mcp_agent_integration.py

# 예상 결과: 모든 테스트 통과, Phase 5 준비 완료
```

---

## 문제 해결 가이드

### ❌ Kubernetes 클러스터 연결 실패
**증상**: `kubectl cluster-info` 실행 시 connection refused

**해결책**:
1. Docker Desktop 재시작
2. Docker Desktop → Settings → Kubernetes → Reset Kubernetes Cluster
3. Enable Kubernetes 체크 후 Apply & Restart

### ❌ MCP 서버 실행 실패  
**증상**: `python tests/integration/test_mcp_agent_integration.py` 실행 시 연결 실패

**해결책**:
```bash
# 1. Node.js 경로 확인
which node
/Users/tw.kim/.nvm/versions/node/v17.5.0/bin/node --version

# 2. MCP 서버 재빌드
cd third-party/mcp-server-kubernetes
npm run build

# 3. 실행 권한 확인
chmod +x dist/index.js
```

### ❌ 네임스페이스 리소스 부족
**증상**: Pod 생성 시 리소스 쿼터 초과

**해결책**:
```bash
# 리소스 쿼타 확인
kubectl describe quota -n [NAMESPACE]

# 불필요한 리소스 정리
kubectl delete pod [POD_NAME] -n [NAMESPACE]
```

### ❌ 컨텍스트 설정 문제
**증상**: 다른 클러스터로 연결됨

**해결책**:
```bash
# docker-desktop 컨텍스트로 전환
kubectl config use-context docker-desktop

# 기본 네임스페이스 재설정  
kubectl config set-context docker-desktop --namespace=k8s-ops-dev
```

---

## 향후 관리 포인트

### 🔄 정기 유지보수

#### 주간 점검
```bash
# 1. 클러스터 상태 확인
kubectl get nodes
kubectl get pods --all-namespaces

# 2. MCP 서버 통합 테스트
python tests/integration/test_mcp_agent_integration.py

# 3. 리소스 사용량 확인
kubectl top nodes
kubectl top pods --all-namespaces
```

#### 월간 점검
- Docker Desktop 업데이트 확인
- MCP 서버 보안 업데이트 확인
- 불필요한 리소스 정리

### 🚀 Phase 6 전환 준비사항

#### 진행 전 필수 확인
1. ✅ 모든 워크로드 Running 상태
2. ✅ MCP 서버 정상 동작
3. ✅ 통합 테스트 통과
4. ✅ Agent 개발환경 준비 완료

#### Phase 6에서 예상되는 변경사항
- Agent 연동 테스트 시나리오 추가
- 새로운 테스트 워크로드 배포 가능
- Agent 간 통신 테스트

### 📝 백업 및 복원

#### 설정 백업
```bash
# kubectl 설정 백업
cp ~/.kube/config ~/.kube/config.backup

# MCP 서버 설정 백업  
cp config/mcp-servers.json config/mcp-servers.json.backup
```

#### 환경 재구성 (필요시)
1. Docker Desktop K8s 초기화
2. 네임스페이스 재생성: `kubectl apply -f config/namespaces.yaml`
3. 테스트 워크로드 재배포: Phase 3 단계 재실행
4. MCP 서버 재빌드: `cd third-party/mcp-server-kubernetes && npm run build`

### ⚠️ 주의사항

1. **Docker Desktop 설정 변경 시**: 반드시 Kubernetes 재활성화 필요
2. **Node.js 버전 변경 시**: MCP 서버 설정에서 경로 업데이트 필요
3. **컨텍스트 전환 시**: 기본 네임스페이스 설정 확인 필요
4. **MCP 서버 수정 시**: 반드시 `npm run build` 후 테스트 실행

---

## 📞 지원 및 문의

### 문제 발생 시 수집할 정보
```bash
# 시스템 정보 수집
kubectl version --client
kubectl cluster-info
kubectl get nodes
kubectl get pods --all-namespaces
docker version
/Users/tw.kim/.nvm/versions/node/v17.5.0/bin/node --version
```

### 로그 수집
```bash  
# Docker Desktop 로그: Docker Desktop → Troubleshoot → Get support logs
# kubectl 로그: kubectl logs [POD_NAME] -n [NAMESPACE]
# MCP 통합 테스트 로그: python tests/integration/test_mcp_agent_integration.py
```

---

**마지막 업데이트**: 2025-08-04  
**다음 단계**: Phase 6 - Agent 연동 테스트 시나리오 준비 및 검증