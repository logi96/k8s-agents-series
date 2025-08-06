# Kubescape MCP Server Phase 2 구현 계획 - 실시간 스캔 도구 완성

## 🧠 Phase 2 Hard Think 체크리스트 (필수)

### 깊이 있는 Phase 2 설계 분석
- [🔄] **kubescape 스캔 엔진 심층 분석**: 기존 kubescape CLI 스캔 워크플로우 완전 이해
- [🔄] **MCP + kubescape 통합 복잡성 분석**: stdio MCP 서버에서 비동기 스캔 실행 방법론
- [🔄] **계획된 3개 도구 기술적 실현 가능성**: NSA/MITRE/CIS 프레임워크별 스캔 구현
- [🔄] **테스트 프레임워크 설계 깊이 분석**: 실제 클러스터 없이도 MCP 동작 검증 방법

### Phase 2 핵심 도전과제 식별
- **비동기 처리**: stdio MCP 서버에서 장시간 스캔 처리 방법
- **프레임워크 통합**: kubescape의 기존 프레임워크를 MCP 도구로 노출
- **에러 처리**: 스캔 실패 시 적절한 MCP 응답 및 복구 전략
- **성능 최적화**: 대규모 클러스터 스캔 시 메모리 및 시간 관리
- **테스트 격리**: 프로덕션에 영향 없는 안전한 테스트 환경

---

## 🎯 Phase 2 목표 및 성공 기준

### **Phase 2 핵심 목표**
1. **📋 계획된 3개 MCP 도구 100% 구현**
   - `scan_security`: 실시간 보안 프레임워크 스캔 (NSA, MITRE, CIS)
   - `check_compliance`: 컴플라이언스 프레임워크 검증 자동화
   - `scan_vulnerabilities`: 네임스페이스별 라이브 취약점 스캔

2. **🔌 kubescape 스캔 엔진 완전 통합**
   - kubescape CLI 스캔 기능을 MCP 도구로 래핑
   - 기존 5개 매니페스트 조회 도구와 조화로운 통합
   - 스캔 결과를 매니페스트 저장 및 MCP 응답으로 이중 활용

3. **🧪 MCP 동작 테스트 자동화 프레임워크**
   - 단위 테스트: 개별 MCP 도구 기능 검증
   - 통합 테스트: kubescape 엔진과의 연동 검증
   - E2E 테스트: 실제 클러스터 대상 전체 워크플로우 검증

### **성공 기준**
- ✅ **기능 완성도**: 3개 도구 모두 실제 kubescape 스캔 수행
- ✅ **품질 보증**: 테스트 커버리지 85% 이상, 모든 프레임워크 지원
- ✅ **성능 기준**: 소규모 클러스터 스캔 < 30초, 대규모 < 5분
- ✅ **안정성**: 스캔 실패율 < 5%, 메모리 누수 없음
- ✅ **호환성**: 기존 5개 도구와 충돌 없음, MCP 프로토콜 완전 준수

---

## 🏗️ Phase 2 구현 아키텍처

### **기존 구조 기반 확장 전략**
```
third-party/kubescope_mcp/kubescape/cmd/mcpserver/
├── mcpserver.go                    # 기존: 5개 매니페스트 도구
├── storage.go                      # kubescape storage API 연동
├── scanning_tools.go               # 신규: 3개 실시간 스캔 도구
├── framework_manager.go            # 신규: NSA/MITRE/CIS 프레임워크 관리
├── scan_executor.go                # 신규: kubescape CLI 실행 래퍼
└── result_processor.go             # 신규: 스캔 결과 -> MCP 응답 변환
```

### **kubescape 스캔 엔진 통합 패턴**
```go
// 기존 kubescape CLI 스캔을 MCP 도구로 래핑
func (ks *KubescapeMcpserver) executeScan(framework, target string) (*ScanResult, error) {
    // 1. kubescape CLI 명령어 구성
    cmd := exec.Command("kubescape", "scan", 
        "--framework", framework,
        "--format", "json",
        "--output", tempFile,
        target)
    
    // 2. 실행 및 결과 파싱
    output, err := cmd.CombinedOutput()
    if err != nil {
        return nil, fmt.Errorf("scan failed: %w", err)
    }
    
    // 3. 결과를 storage API에 저장 (기존 매니페스트와 통합)
    manifest := convertToManifest(output)
    ks.ksClient.WorkloadConfigurationScans(namespace).Create(ctx, manifest, metav1.CreateOptions{})
    
    // 4. MCP 응답 형태로 변환
    return formatMCPResponse(output), nil
}
```

---

## 📅 Phase 2 구현 일정 (2주)

### **Week 1: 핵심 스캔 도구 구현 (5일)**

#### **Day 1-2: kubescape CLI 통합 기반 구축**
**Hard Think 필요사항**: kubescape CLI의 모든 스캔 옵션과 출력 형식 완전 분석

```go
// scanning_tools.go 핵심 구조
type ScanExecutor struct {
    kubescapePath string
    tempDir       string
    timeout       time.Duration
}

type ScanResult struct {
    Framework       string                 `json:"framework"`
    Target         string                 `json:"target"`
    RiskScore      float64               `json:"risk_score"`
    PassedControls int                   `json:"passed_controls"`
    FailedControls int                   `json:"failed_controls"`
    Controls       []ControlResult       `json:"controls"`
    Recommendations []string             `json:"recommendations"`
    ScanDuration   time.Duration         `json:"scan_duration"`
}
```

#### **Day 3: scan_security 도구 구현**
```go
func (ks *KubescapeMcpserver) HandleScanSecurity(ctx context.Context, request mcp.CallToolRequest) (*mcp.CallToolResult, error) {
    params := request.Params.Arguments.(map[string]interface{})
    
    // 파라미터 추출 및 검증
    target := getStringParam(params, "target", "cluster")
    framework := getStringParam(params, "framework", "nsa")
    
    // Hard Think: 대규모 클러스터 스캔은 비동기 처리 필수
    if target == "cluster" {
        return ks.startAsyncScan(ctx, "security", framework, target)
    }
    
    // 소규모 스캔은 동기 처리
    result, err := ks.scanExecutor.ExecuteSecurityScan(framework, target)
    if err != nil {
        return &mcp.CallToolResult{
            Content: []mcp.Content{
                mcp.TextContent{
                    Type: "text",
                    Text: fmt.Sprintf("Security scan failed: %v", err),
                },
            },
            IsError: true,
        }, nil
    }
    
    // 결과를 JSON으로 직렬화하여 반환
    resultJSON, _ := json.Marshal(result)
    return &mcp.CallToolResult{
        Content: []mcp.Content{
            mcp.TextContent{
                Type: "text",
                Text: string(resultJSON),
            },
        },
    }, nil
}
```

#### **Day 4: check_compliance 도구 구현**
```go
func (ks *KubescapeMcpserver) HandleCheckCompliance(ctx context.Context, request mcp.CallToolRequest) (*mcp.CallToolResult, error) {
    params := request.Params.Arguments.(map[string]interface{})
    
    framework := getStringParam(params, "framework", "")
    if framework == "" {
        return &mcp.CallToolResult{
            Content: []mcp.Content{
                mcp.TextContent{
                    Type: "text", 
                    Text: `{"error": "framework parameter is required"}`,
                },
            },
            IsError: true,
        }, nil
    }
    
    namespace := getStringParam(params, "namespace", "")
    target := "cluster"
    if namespace != "" {
        target = fmt.Sprintf("namespace:%s", namespace)
    }
    
    // 컴플라이언스 체크 실행
    result, err := ks.scanExecutor.ExecuteComplianceCheck(framework, target)
    if err != nil {
        return createErrorResponse(err), nil
    }
    
    resultJSON, _ := json.Marshal(result)
    return &mcp.CallToolResult{
        Content: []mcp.Content{
            mcp.TextContent{
                Type: "text",
                Text: string(resultJSON),
            },
        },
    }, nil
}
```

#### **Day 5: scan_vulnerabilities 도구 구현**
```go
func (ks *KubescapeMcpserver) HandleScanVulnerabilities(ctx context.Context, request mcp.CallToolRequest) (*mcp.CallToolResult, error) {
    params := request.Params.Arguments.(map[string]interface{})
    
    namespace := getStringParam(params, "namespace", "")
    if namespace == "" {
        return createErrorResponse(fmt.Errorf("namespace parameter is required")), nil
    }
    
    severity := getStringParam(params, "severity", "medium")
    
    // 취약점 스캔 실행 (이미지 레벨)
    target := fmt.Sprintf("namespace:%s", namespace)
    result, err := ks.scanExecutor.ExecuteVulnerabilityScan(target, severity)
    if err != nil {
        return createErrorResponse(err), nil
    }
    
    // 결과를 기존 vulnerability manifest 형식과 통합
    ks.storeVulnerabilityResults(namespace, result)
    
    resultJSON, _ := json.Marshal(result)
    return &mcp.CallToolResult{
        Content: []mcp.Content{
            mcp.TextContent{
                Type: "text",
                Text: string(resultJSON),
            },
        },
    }, nil
}
```

### **Week 2: 테스트 프레임워크 및 품질 보증 (5일)**

#### **Day 6-7: MCP 테스트 자동화 프레임워크**

**단위 테스트 프레임워크**
```go
// tests/unit/mcp_tools_test.go
func TestScanSecurityTool(t *testing.T) {
    // Mock kubescape executor
    mockExecutor := &MockScanExecutor{
        results: map[string]*ScanResult{
            "nsa-cluster": {
                Framework: "nsa",
                RiskScore: 3.2,
                PassedControls: 45,
                FailedControls: 5,
            },
        },
    }
    
    server := &KubescapeMcpserver{
        scanExecutor: mockExecutor,
    }
    
    // MCP 도구 호출 테스트
    request := mcp.CallToolRequest{
        Params: mcp.CallToolParams{
            Arguments: map[string]interface{}{
                "target": "cluster",
                "framework": "nsa",
            },
        },
    }
    
    result, err := server.HandleScanSecurity(context.Background(), request)
    assert.NoError(t, err)
    assert.False(t, result.IsError)
    
    // 결과 검증
    var scanResult ScanResult
    err = json.Unmarshal([]byte(result.Content[0].(mcp.TextContent).Text), &scanResult)
    assert.NoError(t, err)
    assert.Equal(t, "nsa", scanResult.Framework)
    assert.Equal(t, float64(3.2), scanResult.RiskScore)
}
```

**통합 테스트 프레임워크**
```go
// tests/integration/kubescape_integration_test.go
func TestKubescapeIntegration(t *testing.T) {
    if testing.Short() {
        t.Skip("Skipping integration test in short mode")
    }
    
    // 실제 kubescape 바이너리 존재 확인
    _, err := exec.LookPath("kubescape")
    if err != nil {
        t.Skip("kubescape binary not found")
    }
    
    // 테스트용 임시 매니페스트 생성
    testManifest := createTestPodManifest(t)
    
    server := createTestMCPServer(t)
    
    // scan_security 통합 테스트
    result := callMCPTool(t, server, "scan_security", map[string]interface{}{
        "target": fmt.Sprintf("file:%s", testManifest),
        "framework": "nsa",
    })
    
    assert.False(t, result.IsError)
    validateScanResult(t, result)
}
```

**E2E 테스트 프레임워크**
```bash
#!/bin/bash
# tests/e2e/mcp_e2e_test.sh

echo "=== Kubescape MCP E2E Test Suite ==="

# 1. MCP 서버 시작
echo "Starting MCP server..."
./bin/kubescape mcpserver &
MCP_PID=$!
sleep 3

# 2. 3개 새 도구 테스트
echo "Testing scan_security tool..."
TEST_RESULT=$(echo '{
  "jsonrpc": "2.0",
  "method": "tools/call",
  "params": {
    "name": "scan_security",
    "arguments": {"target": "cluster", "framework": "nsa"}
  },
  "id": "test-1"
}' | nc localhost 8080)

if [[ "$TEST_RESULT" != *"risk_score"* ]]; then
    echo "❌ scan_security E2E test failed"
    kill $MCP_PID
    exit 1
fi

echo "Testing check_compliance tool..."
TEST_RESULT=$(echo '{
  "jsonrpc": "2.0", 
  "method": "tools/call",
  "params": {
    "name": "check_compliance",
    "arguments": {"framework": "cis", "namespace": "default"}
  },
  "id": "test-2"  
}' | nc localhost 8080)

if [[ "$TEST_RESULT" != *"compliance_score"* ]]; then
    echo "❌ check_compliance E2E test failed"
    kill $MCP_PID
    exit 1
fi

echo "Testing scan_vulnerabilities tool..."
TEST_RESULT=$(echo '{
  "jsonrpc": "2.0",
  "method": "tools/call", 
  "params": {
    "name": "scan_vulnerabilities",
    "arguments": {"namespace": "kube-system", "severity": "high"}
  },
  "id": "test-3"
}' | nc localhost 8080)

if [[ "$TEST_RESULT" != *"vulnerable_images"* ]]; then
    echo "❌ scan_vulnerabilities E2E test failed"
    kill $MCP_PID
    exit 1
fi

kill $MCP_PID
echo "✅ All E2E tests passed!"
```

#### **Day 8-9: 품질 보증 및 성능 최적화**

**성능 테스트**
```go
func BenchmarkScanSecurity(b *testing.B) {
    server := createBenchmarkServer(b)
    
    request := mcp.CallToolRequest{
        Params: mcp.CallToolParams{
            Arguments: map[string]interface{}{
                "target": "namespace:default",
                "framework": "nsa",
            },
        },
    }
    
    b.ResetTimer()
    for i := 0; i < b.N; i++ {
        _, err := server.HandleScanSecurity(context.Background(), request)
        if err != nil {
            b.Fatalf("Benchmark failed: %v", err)
        }
    }
}
```

**메모리 누수 테스트**
```bash
#!/bin/bash
# scripts/memory_leak_test.sh

echo "=== Memory Leak Test ==="
./bin/kubescape mcpserver &
MCP_PID=$!

# 초기 메모리 사용량
INITIAL_MEMORY=$(ps -p $MCP_PID -o rss= | tr -d ' ')

# 100회 반복 스캔
for i in {1..100}; do
    echo "Scan iteration $i..."
    echo '{
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "scan_security", 
            "arguments": {"target": "namespace:default", "framework": "nsa"}
        },
        "id": "memory-test-'$i'"
    }' | nc localhost 8080 > /dev/null
done

# 최종 메모리 사용량
FINAL_MEMORY=$(ps -p $MCP_PID -o rss= | tr -d ' ')
MEMORY_INCREASE=$((FINAL_MEMORY - INITIAL_MEMORY))

echo "Memory: Initial=${INITIAL_MEMORY}KB, Final=${FINAL_MEMORY}KB, Increase=${MEMORY_INCREASE}KB"

if [ $MEMORY_INCREASE -gt 102400 ]; then  # 100MB 제한
    echo "❌ Memory leak detected: ${MEMORY_INCREASE}KB increase"
    kill $MCP_PID
    exit 1
fi

kill $MCP_PID
echo "✅ Memory leak test passed"
```

#### **Day 10: 최종 통합 및 배포 준비**

**최종 품질 게이트**
```bash
#!/bin/bash
# scripts/phase2_final_gate.sh

echo "=== Phase 2 Final Quality Gate ==="

# 1. 모든 8개 도구 정상 동작 확인 (기존 5개 + 신규 3개)
echo "Testing all 8 MCP tools..."
./scripts/test_all_tools.sh
if [ $? -ne 0 ]; then
    echo "❌ MCP tools test failed"
    exit 1
fi

# 2. 테스트 커버리지 85% 이상
echo "Checking test coverage..."
COVERAGE=$(go test -cover ./... | grep "total" | awk '{print $3}' | sed 's/%//')
if (( $(echo "$COVERAGE < 85" | bc -l) )); then
    echo "❌ Coverage too low: $COVERAGE%"
    exit 1
fi

# 3. 모든 프레임워크 지원 확인
echo "Testing framework support..."
for framework in "nsa" "mitre" "cis" "pci-dss"; do
    RESULT=$(echo '{
        "jsonrpc": "2.0",
        "method": "tools/call",
        "params": {
            "name": "scan_security",
            "arguments": {"target": "namespace:default", "framework": "'$framework'"}
        },
        "id": "framework-test-'$framework'"
    }' | ./bin/kubescape mcpserver)
    
    if [[ "$RESULT" == *"error"* ]]; then
        echo "❌ Framework $framework not supported"
        exit 1
    fi
done

# 4. 성능 기준 확인
echo "Performance benchmark..."
SCAN_TIME=$(time (echo '{
    "jsonrpc": "2.0",
    "method": "tools/call", 
    "params": {
        "name": "scan_security",
        "arguments": {"target": "namespace:default", "framework": "nsa"}
    },
    "id": "perf-test"
}' | ./bin/kubescape mcpserver) 2>&1 | grep real | awk '{print $2}')

# 30초 이내 완료 확인
if [[ ! "$SCAN_TIME" =~ ^0m([0-2][0-9]|30)\..*s$ ]]; then
    echo "❌ Scan too slow: $SCAN_TIME"
    exit 1
fi

echo "✅ Phase 2 Final Quality Gate PASSED!"
echo "📋 Phase 2 Complete Summary:"
echo "  - Original 3 planned tools: ✅ Implemented"
echo "  - Total MCP tools: 8 (5 existing + 3 new)"
echo "  - Framework support: NSA, MITRE, CIS, PCI-DSS"
echo "  - Test coverage: ${COVERAGE}%"
echo "  - Scan performance: ${SCAN_TIME}"
echo "  - Memory stability: ✅ No leaks detected"
```

---

## 🔧 kubescape 스캔 엔진 통합 상세 설계

### **kubescape CLI 래핑 전략**
kubescape의 기존 CLI 인터페이스를 최대한 활용하여 안정성 확보:

```go
// scan_executor.go - kubescape CLI 실행 래퍼
type ScanExecutor struct {
    kubescapeBinary string
    workingDir      string
    timeout         time.Duration
}

func (se *ScanExecutor) ExecuteSecurityScan(framework, target string) (*ScanResult, error) {
    // 1. 임시 출력 파일 생성
    outputFile := filepath.Join(se.workingDir, fmt.Sprintf("scan_%s_%d.json", framework, time.Now().Unix()))
    defer os.Remove(outputFile)
    
    // 2. kubescape CLI 명령어 구성
    args := []string{
        "scan",
        "--framework", framework,
        "--format", "json", 
        "--output", outputFile,
    }
    
    // target 타입에 따른 추가 인자
    switch {
    case target == "cluster":
        // 전체 클러스터 스캔
        args = append(args, "--submit")
    case strings.HasPrefix(target, "namespace:"):
        // 특정 네임스페이스 스캔
        namespace := strings.TrimPrefix(target, "namespace:")
        args = append(args, "--include-namespaces", namespace)
    case strings.HasPrefix(target, "workload:"):
        // 특정 워크로드 스캔
        workload := strings.TrimPrefix(target, "workload:")
        args = append(args, workload)
    }
    
    // 3. 명령어 실행
    ctx, cancel := context.WithTimeout(context.Background(), se.timeout)
    defer cancel()
    
    cmd := exec.CommandContext(ctx, se.kubescapeBinary, args...)
    output, err := cmd.CombinedOutput()
    
    if err != nil {
        return nil, fmt.Errorf("kubescape scan failed: %w, output: %s", err, string(output))
    }
    
    // 4. 결과 파일 파싱
    return se.parseScanOutput(outputFile)
}
```

### **프레임워크별 스캔 최적화**
각 보안 프레임워크의 특성에 맞는 최적화:

```go
// framework_manager.go
type FrameworkConfig struct {
    Name            string
    TimeoutMultiplier float64
    RequiredControls  []string
    OptionalParams   map[string]string
}

var SupportedFrameworks = map[string]FrameworkConfig{
    "nsa": {
        Name: "NSA-CISA Kubernetes Hardening Guide",
        TimeoutMultiplier: 1.0,
        RequiredControls: []string{"C-0001", "C-0002", "C-0003"},
        OptionalParams: map[string]string{
            "exclude-namespaces": "kube-system,kube-public",
        },
    },
    "mitre": {
        Name: "MITRE ATT&CK Framework",
        TimeoutMultiplier: 1.5, // MITRE 스캔이 더 오래 걸림
        RequiredControls: []string{"T1055", "T1068", "T1078"},
    },
    "cis": {
        Name: "CIS Kubernetes Benchmark",
        TimeoutMultiplier: 2.0, // CIS가 가장 상세한 스캔
        RequiredControls: []string{"1.1.1", "1.1.2", "1.2.1"},
    },
}
```

### **결과 처리 및 저장 통합**
스캔 결과를 기존 매니페스트 시스템과 통합:

```go
// result_processor.go  
func (rp *ResultProcessor) ProcessScanResult(result *ScanResult, namespace string) error {
    // 1. 스캔 결과를 WorkloadConfigurationScan 매니페스트로 변환
    configScan := &v1beta1.WorkloadConfigurationScan{
        ObjectMeta: metav1.ObjectMeta{
            Name:      fmt.Sprintf("mcp-scan-%s-%d", result.Framework, time.Now().Unix()),
            Namespace: namespace,
            Labels: map[string]string{
                "kubescape.io/mcp-generated": "true",
                "kubescape.io/framework":     result.Framework,
            },
        },
        Spec: v1beta1.WorkloadConfigurationScanSpec{
            RelatedExternalResources: convertToExternalResources(result.Controls),
        },
    }
    
    // 2. storage API를 통해 저장
    _, err := rp.ksClient.WorkloadConfigurationScans(namespace).Create(
        context.Background(), configScan, metav1.CreateOptions{})
    
    if err != nil {
        return fmt.Errorf("failed to store scan result: %w", err)
    }
    
    // 3. 취약점이 발견된 경우 VulnerabilityManifest도 생성
    if result.HasVulnerabilities() {
        vulnManifest := rp.createVulnerabilityManifest(result, namespace)
        _, err = rp.ksClient.VulnerabilityManifests(namespace).Create(
            context.Background(), vulnManifest, metav1.CreateOptions{})
        
        if err != nil {
            log.Printf("Warning: failed to create vulnerability manifest: %v", err)
        }
    }
    
    return nil
}
```

---

## 🧪 MCP 테스트 전략 상세 설계

### **테스트 피라미드 구현**
```
                    E2E Tests (5%)
                   /             \
                  /               \
             Integration Tests (25%)
            /                     \
           /                       \
      Unit Tests (70%)
```

### **Mock 기반 단위 테스트**
kubescape 의존성 없이 MCP 로직만 독립적으로 테스트:

```go
// tests/mocks/mock_scan_executor.go
type MockScanExecutor struct {
    Results map[string]*ScanResult
    Errors  map[string]error
    Delays  map[string]time.Duration
}

func (m *MockScanExecutor) ExecuteSecurityScan(framework, target string) (*ScanResult, error) {
    key := fmt.Sprintf("%s-%s", framework, target)
    
    // 의도적 지연 시뮬레이션
    if delay, exists := m.Delays[key]; exists {
        time.Sleep(delay)
    }
    
    // 에러 시뮬레이션
    if err, exists := m.Errors[key]; exists {
        return nil, err
    }
    
    // 결과 반환
    if result, exists := m.Results[key]; exists {
        return result, nil
    }
    
    // 기본 성공 응답
    return &ScanResult{
        Framework: framework,
        Target: target,
        RiskScore: 2.5,
        PassedControls: 20,
        FailedControls: 5,
        ScanDuration: time.Second * 10,
    }, nil
}
```

### **Docker 기반 통합 테스트**
실제 kubescape와의 통합을 안전한 컨테이너 환경에서 테스트:

```dockerfile
# tests/docker/Dockerfile.integration
FROM quay.io/kubescape/kubescape:latest

# 테스트용 쿠버네티스 매니페스트 추가
COPY tests/fixtures/test-manifests/ /test-manifests/

# 통합 테스트를 위한 kubescape MCP 서버 바이너리
COPY bin/kubescape /usr/local/bin/kubescape-mcp

# 테스트 스크립트
COPY tests/integration/ /tests/

WORKDIR /tests
CMD ["./run_integration_tests.sh"]
```

### **성능 및 안정성 테스트**
대규모 환경에서의 동작 검증:

```go
// tests/performance/load_test.go
func TestConcurrentScans(t *testing.T) {
    const numConcurrentScans = 10
    
    server := createTestServer(t)
    
    var wg sync.WaitGroup
    errors := make(chan error, numConcurrentScans)
    
    for i := 0; i < numConcurrentScans; i++ {
        wg.Add(1)
        go func(scanID int) {
            defer wg.Done()
            
            result, err := server.HandleScanSecurity(context.Background(), mcp.CallToolRequest{
                Params: mcp.CallToolParams{
                    Arguments: map[string]interface{}{
                        "target": fmt.Sprintf("namespace:test-%d", scanID),
                        "framework": "nsa",
                    },
                },
            })
            
            if err != nil {
                errors <- err
                return
            }
            
            if result.IsError {
                errors <- fmt.Errorf("scan %d returned error", scanID)
                return
            }
        }(i)
    }
    
    wg.Wait()
    close(errors)
    
    for err := range errors {
        t.Errorf("Concurrent scan failed: %v", err)
    }
}
```

---

## 🎖️ Phase 2 성공 기준 및 검증

### **기능 검증 체크리스트**
- [ ] **scan_security 도구**
  - [ ] NSA 프레임워크 스캔 성공
  - [ ] MITRE 프레임워크 스캔 성공  
  - [ ] CIS 프레임워크 스캔 성공
  - [ ] 클러스터/네임스페이스/워크로드 타겟 지원
  - [ ] 비동기 처리 (대규모 스캔)

- [ ] **check_compliance 도구** 
  - [ ] 모든 지원 프레임워크 검증
  - [ ] 네임스페이스 필터링
  - [ ] 컴플라이언스 점수 정확 계산
  - [ ] 실패한 컨트롤 상세 정보 제공

- [ ] **scan_vulnerabilities 도구**
  - [ ] 네임스페이스별 취약점 스캔
  - [ ] 심각도별 필터링 (low/medium/high/critical)
  - [ ] 이미지 및 워크로드 취약점 모두 탐지
  - [ ] 기존 vulnerability manifest와 통합

### **품질 검증 체크리스트**
- [ ] **테스트 커버리지 85% 이상**
- [ ] **모든 MCP 도구 정상 동작 (8개 총)**
- [ ] **메모리 누수 없음 (100회 연속 실행)**
- [ ] **성능 기준 달성** (소규모 스캔 < 30초)
- [ ] **에러 처리 완벽성** (모든 실패 시나리오 대응)

### **호환성 검증 체크리스트**
- [ ] **기존 5개 도구와 충돌 없음**
- [ ] **kubescape storage API 기존 기능 유지**
- [ ] **MCP JSON-RPC 2.0 프로토콜 완전 준수**
- [ ] **Claude Code 등 MCP 클라이언트와 정상 연동**

---

## 🚀 Phase 2 완료 후 전체 시스템 현황

### **완성된 kubescape MCP 서버 스펙**
- **총 MCP 도구**: 8개 (기존 5개 + 신규 3개)
- **지원 프레임워크**: NSA, MITRE, CIS, PCI-DSS
- **프로토콜**: stdio 기반 JSON-RPC 2.0
- **클러스터 연동**: kubescape storage API + CLI 스캔
- **테스트 커버리지**: 85% 이상
- **성능**: 소규모 스캔 < 30초, 대규모 스캔 < 5분

### **실용적 사용 시나리오**
```bash
# 1. 실시간 보안 스캔
echo '{"jsonrpc":"2.0","method":"tools/call","params":{"name":"scan_security","arguments":{"target":"cluster","framework":"nsa"}},"id":"scan-1"}' | kubescape mcpserver

# 2. 컴플라이언스 체크
echo '{"jsonrpc":"2.0","method":"tools/call","params":{"name":"check_compliance","arguments":{"framework":"cis","namespace":"production"}},"id":"compliance-1"}' | kubescape mcpserver

# 3. 취약점 스캔
echo '{"jsonrpc":"2.0","method":"tools/call","params":{"name":"scan_vulnerabilities","arguments":{"namespace":"default","severity":"high"}},"id":"vuln-1"}' | kubescape mcpserver

# 4. 기존 매니페스트 조회 (Phase 1 기능 유지)
echo '{"jsonrpc":"2.0","method":"tools/call","params":{"name":"list_vulnerability_manifests","arguments":{"level":"both"}},"id":"list-1"}' | kubescape mcpserver
```

**Phase 2 완료 시 kubescape MCP 서버는 조회 + 실시간 스캔을 모두 지원하는 완전한 보안 플랫폼으로 진화합니다! 🎯**