# Kubescape MCP Server 실용적 설계서

## 1. 시스템 아키텍처

### 1.1 배포 구조

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: kubescape-mcp-server
  namespace: kubescape-system
spec:
  replicas: 1
  selector:
    matchLabels:
      app: kubescape-mcp
  template:
    metadata:
      labels:
        app: kubescape-mcp
    spec:
      serviceAccountName: kubescape-mcp-sa
      containers:
      - name: mcp-server
        image: kubescape/mcp-server:v1.0.0
        ports:
        - containerPort: 8080
        env:
        - name: LOG_LEVEL
          value: "info"
        - name: MAX_CONCURRENT_SCANS
          value: "3"
        resources:
          requests:
            memory: "256Mi"
            cpu: "100m"
          limits:
            memory: "1Gi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8080
          initialDelaySeconds: 10
          periodSeconds: 30
        readinessProbe:
          httpGet:
            path: /ready
            port: 8080
          initialDelaySeconds: 5
          periodSeconds: 10
```

### 1.2 서비스 정의

```yaml
apiVersion: v1
kind: Service
metadata:
  name: kubescape-mcp
  namespace: kubescape-system
spec:
  type: ClusterIP
  selector:
    app: kubescape-mcp
  ports:
  - name: http
    port: 80
    targetPort: 8080
```

### 1.3 RBAC 설정

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: kubescape-mcp-sa
  namespace: kubescape-system
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: kubescape-mcp-role
rules:
- apiGroups: [""]
  resources: ["pods", "services", "configmaps", "secrets", "nodes"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["apps"]
  resources: ["deployments", "replicasets", "daemonsets", "statefulsets"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["networking.k8s.io"]
  resources: ["networkpolicies", "ingresses"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: kubescape-mcp-binding
subjects:
- kind: ServiceAccount
  name: kubescape-mcp-sa
  namespace: kubescape-system
roleRef:
  kind: ClusterRole
  name: kubescape-mcp-role
  apiGroup: rbac.authorization.k8s.io
```

## 2. 프로젝트 구조

```
kubescape-mcp-server/
├── cmd/
│   └── server/
│       └── main.go
├── internal/
│   ├── server/
│   │   └── server.go
│   ├── handlers/
│   │   ├── scan.go
│   │   ├── compliance.go
│   │   └── vulnerabilities.go
│   ├── scanner/
│   │   ├── kubescape.go
│   │   └── async.go
│   └── cache/
│       └── memory.go
├── pkg/
│   └── tools/
│       └── definitions.go
├── k8s/
│   ├── deployment.yaml
│   ├── service.yaml
│   └── rbac.yaml
├── Dockerfile
├── Makefile
├── go.mod
└── README.md
```

## 3. MCP 도구 정의

```go
// pkg/tools/definitions.go
package tools

import "github.com/mark3labs/mcp-go/mcp"

func GetToolDefinitions() []mcp.Tool {
    return []mcp.Tool{
        {
            Name:        "scan_security",
            Description: "클러스터 또는 특정 리소스의 보안 스캔 수행",
            InputSchema: mcp.ToolInputSchema{
                Type: "object",
                Properties: map[string]interface{}{
                    "target": map[string]interface{}{
                        "type":        "string",
                        "description": "스캔 대상: cluster, namespace:<name>, workload:<type>/<name>",
                        "default":     "cluster",
                    },
                    "framework": map[string]interface{}{
                        "type":        "string",
                        "description": "보안 프레임워크: nsa, mitre, cis",
                        "default":     "nsa",
                    },
                },
            },
        },
        {
            Name:        "check_compliance",
            Description: "컴플라이언스 체크 수행",
            InputSchema: mcp.ToolInputSchema{
                Type: "object",
                Properties: map[string]interface{}{
                    "framework": map[string]interface{}{
                        "type":        "string",
                        "description": "컴플라이언스 프레임워크: nsa, mitre, cis, pci-dss",
                        "required":    true,
                    },
                    "namespace": map[string]interface{}{
                        "type":        "string",
                        "description": "특정 네임스페이스 (선택사항)",
                    },
                },
            },
        },
        {
            Name:        "scan_vulnerabilities",
            Description: "컨테이너 이미지 취약점 스캔",
            InputSchema: mcp.ToolInputSchema{
                Type: "object",
                Properties: map[string]interface{}{
                    "namespace": map[string]interface{}{
                        "type":        "string",
                        "description": "스캔할 네임스페이스",
                        "required":    true,
                    },
                    "severity": map[string]interface{}{
                        "type":        "string",
                        "description": "최소 심각도: low, medium, high, critical",
                        "default":     "medium",
                    },
                },
            },
        },
    }
}
```

## 4. 서버 구현

### 4.1 메인 서버

```go
// cmd/server/main.go
package main

import (
    "context"
    "log"
    "net/http"
    "os"
    "os/signal"
    "syscall"
    "time"
    
    "github.com/kubescape/kubescape-mcp-server/internal/server"
)

func main() {
    ctx, cancel := context.WithCancel(context.Background())
    defer cancel()
    
    // 시그널 핸들링
    sigChan := make(chan os.Signal, 1)
    signal.Notify(sigChan, syscall.SIGINT, syscall.SIGTERM)
    
    // 서버 생성
    srv, err := server.New()
    if err != nil {
        log.Fatalf("Failed to create server: %v", err)
    }
    
    // 서버 시작
    go func() {
        if err := srv.Start(ctx); err != nil && err != http.ErrServerClosed {
            log.Fatalf("Server failed: %v", err)
        }
    }()
    
    // 종료 대기
    <-sigChan
    log.Println("Shutting down server...")
    
    shutdownCtx, shutdownCancel := context.WithTimeout(context.Background(), 30*time.Second)
    defer shutdownCancel()
    
    if err := srv.Shutdown(shutdownCtx); err != nil {
        log.Printf("Server shutdown error: %v", err)
    }
}
```

### 4.2 서버 구조체

```go
// internal/server/server.go
package server

import (
    "context"
    "encoding/json"
    "fmt"
    "net/http"
    "sync"
    
    "github.com/gorilla/mux"
    "github.com/mark3labs/mcp-go/server"
    
    "github.com/kubescape/kubescape-mcp-server/internal/handlers"
    "github.com/kubescape/kubescape-mcp-server/internal/scanner"
    "github.com/kubescape/kubescape-mcp-server/pkg/tools"
)

type Server struct {
    httpServer   *http.Server
    mcpServer    *server.MCPServer
    scanHandler  *handlers.ScanHandler
    asyncJobs    sync.Map
    maxScans     int
    activeScans  int32
    mu           sync.Mutex
}

func New() (*Server, error) {
    // MCP 서버 초기화
    mcpServer := server.NewMCPServer(
        "Kubescape MCP Server",
        "1.0.0",
    )
    
    // Kubescape 스캐너 초기화
    ks, err := scanner.NewKubescapeScanner()
    if err != nil {
        return nil, fmt.Errorf("failed to init scanner: %w", err)
    }
    
    s := &Server{
        mcpServer:   mcpServer,
        scanHandler: handlers.NewScanHandler(ks),
        maxScans:    3, // 동시 스캔 제한
    }
    
    // 도구 등록
    s.registerTools()
    
    // HTTP 라우터 설정
    router := mux.NewRouter()
    router.HandleFunc("/health", s.healthCheck).Methods("GET")
    router.HandleFunc("/ready", s.readyCheck).Methods("GET")
    router.HandleFunc("/mcp", s.handleMCP).Methods("POST")
    router.HandleFunc("/jobs/{id}", s.getJobStatus).Methods("GET")
    
    s.httpServer = &http.Server{
        Addr:    ":8080",
        Handler: router,
    }
    
    return s, nil
}

func (s *Server) registerTools() {
    tools := tools.GetToolDefinitions()
    
    s.mcpServer.AddTool(tools[0], s.handleSecurityScan)
    s.mcpServer.AddTool(tools[1], s.handleComplianceCheck)
    s.mcpServer.AddTool(tools[2], s.handleVulnerabilityScan)
}

func (s *Server) Start(ctx context.Context) error {
    return s.httpServer.ListenAndServe()
}

func (s *Server) Shutdown(ctx context.Context) error {
    return s.httpServer.Shutdown(ctx)
}
```

## 5. 스캔 핸들러

```go
// internal/handlers/scan.go
package handlers

import (
    "context"
    "fmt"
    "sync/atomic"
    
    "github.com/kubescape/kubescape-mcp-server/internal/scanner"
)

type ScanHandler struct {
    scanner      *scanner.KubescapeScanner
    activeScans  *int32
    maxScans     int
}

func NewScanHandler(scanner *scanner.KubescapeScanner) *ScanHandler {
    activeScans := int32(0)
    return &ScanHandler{
        scanner:     scanner,
        activeScans: &activeScans,
        maxScans:    3,
    }
}

func (h *ScanHandler) HandleSecurityScan(ctx context.Context, params map[string]interface{}) (interface{}, error) {
    // 동시 스캔 제한 확인
    current := atomic.LoadInt32(h.activeScans)
    if current >= int32(h.maxScans) {
        return map[string]interface{}{
            "error": "스캔 용량 초과",
            "message": fmt.Sprintf("현재 %d개의 스캔이 진행 중입니다. 잠시 후 다시 시도해주세요.", current),
        }, nil
    }
    
    target := params["target"].(string)
    framework := params["framework"].(string)
    
    // 클러스터 전체 스캔은 비동기로
    if target == "cluster" {
        return h.startAsyncScan(ctx, params)
    }
    
    // 작은 스캔은 동기로
    atomic.AddInt32(h.activeScans, 1)
    defer atomic.AddInt32(h.activeScans, -1)
    
    result, err := h.scanner.Scan(ctx, scanner.ScanRequest{
        Target:    target,
        Framework: framework,
    })
    
    if err != nil {
        return map[string]interface{}{
            "error": err.Error(),
        }, nil
    }
    
    return h.formatResult(result), nil
}

func (h *ScanHandler) startAsyncScan(ctx context.Context, params map[string]interface{}) (interface{}, error) {
    jobID := generateJobID()
    
    go func() {
        atomic.AddInt32(h.activeScans, 1)
        defer atomic.AddInt32(h.activeScans, -1)
        
        result, err := h.scanner.Scan(ctx, scanner.ScanRequest{
            Target:    params["target"].(string),
            Framework: params["framework"].(string),
        })
        
        // 결과 저장 (실제 구현에서는 적절한 저장소 사용)
        jobResults.Store(jobID, map[string]interface{}{
            "status": "completed",
            "result": result,
            "error":  err,
        })
    }()
    
    return map[string]interface{}{
        "job_id": jobID,
        "status": "started",
        "message": "대규모 스캔이 백그라운드에서 시작되었습니다.",
    }, nil
}

func (h *ScanHandler) formatResult(result *scanner.ScanResult) map[string]interface{} {
    return map[string]interface{}{
        "summary": map[string]interface{}{
            "total_resources": result.TotalResources,
            "failed_resources": result.FailedResources,
            "risk_score": result.RiskScore,
        },
        "top_issues": result.TopIssues,
        "recommendations": result.Recommendations,
    }
}
```

## 6. Kubescape 통합

```go
// internal/scanner/kubescape.go
package scanner

import (
    "context"
    "fmt"
    
    "github.com/kubescape/kubescape/v3/core/cautils"
    "github.com/kubescape/kubescape/v3/core/core"
)

type KubescapeScanner struct {
    cache *MemoryCache
}

type ScanRequest struct {
    Target    string
    Framework string
    Namespace string
}

type ScanResult struct {
    TotalResources   int
    FailedResources  int
    RiskScore        float64
    TopIssues        []string
    Recommendations  []string
}

func NewKubescapeScanner() (*KubescapeScanner, error) {
    return &KubescapeScanner{
        cache: NewMemoryCache(30 * time.Minute),
    }, nil
}

func (ks *KubescapeScanner) Scan(ctx context.Context, req ScanRequest) (*ScanResult, error) {
    // 캐시 확인
    cacheKey := fmt.Sprintf("%s-%s", req.Target, req.Framework)
    if cached, found := ks.cache.Get(cacheKey); found {
        return cached.(*ScanResult), nil
    }
    
    // Kubescape 스캔 실행
    scanInfo := &cautils.ScanInfo{
        PolicyIdentifier: []cautils.PolicyIdentifier{
            {
                Kind: "framework",
                Name: req.Framework,
            },
        },
        ScanType: "cluster",
    }
    
    if req.Target != "cluster" {
        scanInfo.IncludeNamespaces = []string{req.Namespace}
    }
    
    results, err := core.RunScan(ctx, scanInfo)
    if err != nil {
        return nil, fmt.Errorf("scan failed: %w", err)
    }
    
    // 결과 변환
    scanResult := ks.processScanResults(results)
    
    // 캐시 저장
    ks.cache.Set(cacheKey, scanResult)
    
    return scanResult, nil
}

func (ks *KubescapeScanner) processScanResults(results *cautils.OPASessionObj) *ScanResult {
    // 실제 Kubescape 결과 처리 로직
    return &ScanResult{
        TotalResources:  results.ResourcesCount(),
        FailedResources: results.FailedResourcesCount(),
        RiskScore:       results.GetRiskScore(),
        TopIssues:       extractTopIssues(results),
        Recommendations: generateRecommendations(results),
    }
}
```

## 7. 메모리 캐시

```go
// internal/cache/memory.go
package cache

import (
    "sync"
    "time"
)

type MemoryCache struct {
    data sync.Map
    ttl  time.Duration
}

type cacheItem struct {
    value      interface{}
    expiration time.Time
}

func NewMemoryCache(ttl time.Duration) *MemoryCache {
    cache := &MemoryCache{ttl: ttl}
    go cache.cleanup()
    return cache
}

func (c *MemoryCache) Get(key string) (interface{}, bool) {
    if item, ok := c.data.Load(key); ok {
        ci := item.(*cacheItem)
        if time.Now().Before(ci.expiration) {
            return ci.value, true
        }
        c.data.Delete(key)
    }
    return nil, false
}

func (c *MemoryCache) Set(key string, value interface{}) {
    c.data.Store(key, &cacheItem{
        value:      value,
        expiration: time.Now().Add(c.ttl),
    })
}

func (c *MemoryCache) cleanup() {
    ticker := time.NewTicker(5 * time.Minute)
    defer ticker.Stop()
    
    for range ticker.C {
        c.data.Range(func(key, value interface{}) bool {
            ci := value.(*cacheItem)
            if time.Now().After(ci.expiration) {
                c.data.Delete(key)
            }
            return true
        })
    }
}
```

## 8. Dockerfile

```dockerfile
FROM golang:1.21-alpine AS builder
WORKDIR /app
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -o mcp-server cmd/server/main.go

FROM alpine:3.18
RUN apk --no-cache add ca-certificates
COPY --from=builder /app/mcp-server /mcp-server
USER nobody
EXPOSE 8080
ENTRYPOINT ["/mcp-server"]
```

## 9. Makefile

```makefile
.PHONY: build test deploy clean

build:
	go build -o bin/mcp-server cmd/server/main.go

test:
	go test -v ./...

docker-build:
	docker build -t kubescape/mcp-server:latest .

docker-push:
	docker push kubescape/mcp-server:latest

deploy:
	kubectl apply -f k8s/

clean:
	kubectl delete -f k8s/
	rm -rf bin/
```

## 10. 의존성 관리

```go
// go.mod
module github.com/kubescape/kubescape-mcp-server

go 1.21

require (
    github.com/gorilla/mux v1.8.0
    github.com/mark3labs/mcp-go v0.1.0
    github.com/kubescape/kubescape/v3 v3.0.0
    k8s.io/client-go v0.28.0
)
```

## 11. 구현 일정

### Week 1: 핵심 기능
- MCP 서버 기본 구조
- Kubescape 라이브러리 통합
- 동기 스캔 구현

### Week 2: 비동기 및 캐싱
- 비동기 스캔 처리
- 메모리 캐시 구현
- 동시 실행 제한

### Week 3: 배포 및 테스트
- Kubernetes 배포
- 통합 테스트
- 문서화

이 설계는 실용적이고 구현 가능한 수준으로, 3주 내에 MVP를 완성할 수 있습니다.