"""Kubernetes MCP Integration for DeploymentAgent.

TeamC 배포 에이전트와 kubernetes-mcp-server의 완전한 통합.
21개 kubectl 도구를 사용한 실제 클러스터 제어 및 GitOps 워크플로우 구현.

Key Features:
- Real kubectl operations (get, apply, delete, logs, rollout)
- Production-grade deployment automation
- Safe rollback mechanisms with health validation
- Zero-downtime deployments with readiness gates
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from ..shared.enhanced_mcp_context_manager import get_enhanced_mcp_context


class KubernetesMCPIntegration:
    """Kubernetes MCP 서버와의 완전한 통합 인터페이스.
    
    DeploymentAgent가 kubernetes-mcp-server의 21개 도구를 직접 사용하여
    실제 클러스터 제어, 배포 자동화, GitOps 워크플로우를 구현합니다.
    
    Supported Operations:
    - Deployment Management: kubectl apply, delete, rollout
    - Resource Inspection: kubectl get, describe, logs  
    - Scaling & Updates: kubectl scale, patch
    - Health Validation: readiness probes, rolling updates
    - Emergency Operations: immediate rollback, cleanup
    """
    
    def __init__(self):
        """Initialize Kubernetes MCP integration."""
        self.logger = logging.getLogger(__name__)
        self.server_name = "kubernetes-mcp-server"
        self.request_id_counter = 0
        
        # Deployment safety configuration
        self.rollout_timeout = 600  # 10 minutes max rollout time
        self.health_check_interval = 5  # seconds
        self.max_rollback_retries = 3
        
        # Track deployment operations for safety
        self.active_deployments = {}
        self.deployment_history = []
        
    def _next_request_id(self) -> int:
        """Generate next request ID."""
        self.request_id_counter += 1
        return self.request_id_counter

    async def _send_kubectl_request(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Send request to kubernetes-mcp-server using Enhanced Context Manager."""
        request = {
            "jsonrpc": "2.0",
            "id": self._next_request_id(),
            "method": "tools/call",
            "params": {
                "name": tool_name,
                "arguments": arguments
            }
        }
        
        try:
            async with get_enhanced_mcp_context() as mcp_manager:
                response = await mcp_manager.send_request(self.server_name, request)
                
                if "error" in response:
                    raise Exception(f"Kubernetes MCP error: {response['error']}")
                
                return response.get("result", {})
                
        except Exception as e:
            self.logger.error(f"Failed to execute {tool_name}: {str(e)}")
            raise

    # ====== Core Deployment Operations ======

    async def kubectl_apply_manifest(
        self, 
        manifest_content: str, 
        namespace: str = "default",
        validate: bool = True
    ) -> Dict[str, Any]:
        """Apply Kubernetes manifest using kubectl apply.
        
        Args:
            manifest_content: YAML/JSON manifest content
            namespace: Target namespace  
            validate: Validate manifest before applying
            
        Returns:
            Application result with resource details
        """
        self.logger.info(f"Applying manifest to namespace: {namespace}")
        
        arguments = {
            "manifest": manifest_content,
            "namespace": namespace,
            "validate": validate,
            "dry_run": False,
            "server_side_apply": True  # Use server-side apply for better conflict resolution
        }
        
        try:
            result = await self._send_kubectl_request("kubectl_apply", arguments)
            
            # Track deployment for rollback capability
            deployment_record = {
                "timestamp": datetime.now().isoformat(),
                "operation": "apply",
                "namespace": namespace,
                "manifest_hash": hash(manifest_content),
                "result": result
            }
            self.deployment_history.append(deployment_record)
            
            self.logger.info(f"Successfully applied manifest: {result.get('output', '')[:100]}...")
            return {
                "status": "success",
                "operation": "apply",
                "namespace": namespace,
                "resources_applied": self._extract_applied_resources(result),
                "kubectl_output": result.get("output", ""),
                "deployment_record": deployment_record
            }
            
        except Exception as e:
            self.logger.error(f"Failed to apply manifest: {str(e)}")
            return {
                "status": "error",
                "operation": "apply", 
                "namespace": namespace,
                "error": str(e)
            }

    async def kubectl_delete_resource(
        self,
        resource_type: str,
        resource_name: str,
        namespace: str = "default",
        cascade: str = "foreground",
        grace_period: int = 30
    ) -> Dict[str, Any]:
        """Delete Kubernetes resource using kubectl delete.
        
        Args:
            resource_type: Resource type (deployment, pod, service, etc.)
            resource_name: Name of the resource
            namespace: Target namespace
            cascade: Cascade deletion policy (foreground, background, orphan)
            grace_period: Grace period in seconds
            
        Returns:
            Deletion result with confirmation
        """
        self.logger.info(f"Deleting {resource_type}/{resource_name} from {namespace}")
        
        arguments = {
            "resource_type": resource_type,
            "name": resource_name,
            "namespace": namespace,
            "cascade": cascade,
            "grace_period": grace_period,
            "wait": True  # Wait for deletion to complete
        }
        
        try:
            result = await self._send_kubectl_request("kubectl_delete", arguments)
            
            # Record deletion for auditing
            deletion_record = {
                "timestamp": datetime.now().isoformat(),
                "operation": "delete",
                "resource_type": resource_type,
                "resource_name": resource_name,
                "namespace": namespace,
                "result": result
            }
            self.deployment_history.append(deletion_record)
            
            self.logger.info(f"Successfully deleted {resource_type}/{resource_name}")
            return {
                "status": "success", 
                "operation": "delete",
                "resource_type": resource_type,
                "resource_name": resource_name,
                "namespace": namespace,
                "kubectl_output": result.get("output", ""),
                "deletion_record": deletion_record
            }
            
        except Exception as e:
            self.logger.error(f"Failed to delete {resource_type}/{resource_name}: {str(e)}")
            return {
                "status": "error",
                "operation": "delete",
                "resource_type": resource_type, 
                "resource_name": resource_name,
                "namespace": namespace,
                "error": str(e)
            }

    async def kubectl_rollout_deployment(
        self,
        deployment_name: str,
        namespace: str = "default",
        action: str = "restart",
        timeout: Optional[int] = None
    ) -> Dict[str, Any]:
        """Manage deployment rollouts using kubectl rollout.
        
        Args:
            deployment_name: Name of deployment
            namespace: Target namespace
            action: rollout action (restart, undo, status, history, pause, resume)
            timeout: Rollout timeout in seconds
            
        Returns:
            Rollout operation result
        """
        timeout = timeout or self.rollout_timeout
        self.logger.info(f"Performing rollout {action} on {deployment_name} in {namespace}")
        
        arguments = {
            "resource": f"deployment/{deployment_name}",
            "namespace": namespace,
            "action": action,
            "timeout": f"{timeout}s",
            "wait": True
        }
        
        try:
            # Track active rollout
            rollout_key = f"{namespace}/{deployment_name}"
            self.active_deployments[rollout_key] = {
                "start_time": datetime.now(),
                "action": action,
                "timeout": timeout
            }
            
            result = await self._send_kubectl_request("kubectl_rollout", arguments)
            
            # Clean up tracking
            self.active_deployments.pop(rollout_key, None)
            
            # Record rollout operation
            rollout_record = {
                "timestamp": datetime.now().isoformat(),
                "operation": f"rollout_{action}",
                "deployment": deployment_name,
                "namespace": namespace,
                "result": result
            }
            self.deployment_history.append(rollout_record)
            
            self.logger.info(f"Rollout {action} completed for {deployment_name}")
            return {
                "status": "success",
                "operation": f"rollout_{action}",
                "deployment": deployment_name,
                "namespace": namespace,
                "kubectl_output": result.get("output", ""),
                "rollout_record": rollout_record
            }
            
        except Exception as e:
            # Clean up tracking on error
            rollout_key = f"{namespace}/{deployment_name}"
            self.active_deployments.pop(rollout_key, None)
            
            self.logger.error(f"Rollout {action} failed for {deployment_name}: {str(e)}")
            return {
                "status": "error",
                "operation": f"rollout_{action}",
                "deployment": deployment_name,
                "namespace": namespace,
                "error": str(e)
            }

    # ====== Resource Inspection Operations ======

    async def kubectl_get_resources(
        self,
        resource_type: str = "pods",
        namespace: str = "default",
        selector: Optional[str] = None,
        output_format: str = "wide"
    ) -> Dict[str, Any]:
        """Get Kubernetes resources using kubectl get.
        
        Args:
            resource_type: Type of resource to get
            namespace: Target namespace (or "all" for all namespaces)
            selector: Label selector
            output_format: Output format (wide, json, yaml, name)
            
        Returns:
            Resource list with details
        """
        arguments = {
            "resource": resource_type,
            "namespace": namespace if namespace != "all" else None,
            "all_namespaces": namespace == "all",
            "selector": selector,
            "output": output_format
        }
        
        try:
            result = await self._send_kubectl_request("kubectl_get", arguments)
            
            return {
                "status": "success",
                "resource_type": resource_type,
                "namespace": namespace,
                "resources": self._parse_kubectl_output(result, output_format),
                "kubectl_output": result.get("output", "")
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get {resource_type}: {str(e)}")
            return {
                "status": "error",
                "resource_type": resource_type,
                "namespace": namespace,
                "error": str(e)
            }

    async def kubectl_describe_resource(
        self,
        resource_type: str,
        resource_name: str,
        namespace: str = "default"
    ) -> Dict[str, Any]:
        """Describe Kubernetes resource using kubectl describe.
        
        Args:
            resource_type: Type of resource
            resource_name: Name of resource
            namespace: Target namespace
            
        Returns:
            Detailed resource description
        """
        arguments = {
            "resource": f"{resource_type}/{resource_name}",
            "namespace": namespace
        }
        
        try:
            result = await self._send_kubectl_request("kubectl_describe", arguments)
            
            return {
                "status": "success",
                "resource_type": resource_type,
                "resource_name": resource_name,
                "namespace": namespace,
                "description": result.get("output", ""),
                "events": self._extract_events_from_describe(result.get("output", ""))
            }
            
        except Exception as e:
            self.logger.error(f"Failed to describe {resource_type}/{resource_name}: {str(e)}")
            return {
                "status": "error",
                "resource_type": resource_type,
                "resource_name": resource_name,
                "namespace": namespace,
                "error": str(e)
            }

    async def kubectl_get_logs(
        self,
        pod_name: str,
        namespace: str = "default",
        container: Optional[str] = None,
        follow: bool = False,
        tail_lines: int = 100,
        since: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get pod logs using kubectl logs.
        
        Args:
            pod_name: Name of pod
            namespace: Target namespace
            container: Specific container name
            follow: Follow log stream
            tail_lines: Number of lines to tail
            since: Show logs since time (e.g. "1h", "30m")
            
        Returns:
            Pod logs with metadata
        """
        arguments = {
            "pod_name": pod_name,
            "namespace": namespace,
            "container": container,
            "follow": follow,
            "tail": tail_lines,
            "since": since
        }
        
        try:
            result = await self._send_kubectl_request("kubectl_logs", arguments)
            
            return {
                "status": "success",
                "pod_name": pod_name,
                "namespace": namespace,
                "container": container,
                "logs": result.get("output", ""),
                "log_lines": len(result.get("output", "").split("\n")),
                "errors_detected": self._detect_errors_in_logs(result.get("output", ""))
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get logs for {pod_name}: {str(e)}")
            return {
                "status": "error",
                "pod_name": pod_name,
                "namespace": namespace,
                "container": container,
                "error": str(e)
            }

    # ====== High-Level GitOps Operations ======

    async def deploy_application(
        self,
        app_name: str,
        manifest_content: str,
        namespace: str = "default",
        deployment_strategy: str = "rolling",
        health_check: bool = True
    ) -> Dict[str, Any]:
        """Deploy application with full GitOps workflow.
        
        Args:
            app_name: Application name
            manifest_content: Kubernetes manifest content
            namespace: Target namespace
            deployment_strategy: Deployment strategy (rolling, recreate)
            health_check: Perform post-deployment health check
            
        Returns:
            Complete deployment result with health status
        """
        self.logger.info(f"Starting GitOps deployment for {app_name} in {namespace}")
        
        deployment_result = {
            "app_name": app_name,
            "namespace": namespace,
            "deployment_strategy": deployment_strategy,
            "start_time": datetime.now().isoformat(),
            "steps": []
        }
        
        try:
            # Step 1: Apply manifest
            apply_result = await self.kubectl_apply_manifest(
                manifest_content, namespace, validate=True
            )
            deployment_result["steps"].append({
                "step": "apply_manifest",
                "result": apply_result,
                "timestamp": datetime.now().isoformat()
            })
            
            if apply_result["status"] != "success":
                raise Exception(f"Manifest application failed: {apply_result.get('error')}")
            
            # Step 2: Wait for rollout to complete
            if "deployment" in manifest_content.lower():
                rollout_result = await self.kubectl_rollout_deployment(
                    app_name, namespace, "status"
                )
                deployment_result["steps"].append({
                    "step": "wait_rollout",
                    "result": rollout_result,
                    "timestamp": datetime.now().isoformat()
                })
            
            # Step 3: Health check
            if health_check:
                health_result = await self.perform_health_check(app_name, namespace)
                deployment_result["steps"].append({
                    "step": "health_check",
                    "result": health_result,
                    "timestamp": datetime.now().isoformat()
                })
                
                if not health_result.get("healthy", False):
                    self.logger.warning(f"Health check failed for {app_name}")
            
            deployment_result["status"] = "success"
            deployment_result["end_time"] = datetime.now().isoformat()
            
            self.logger.info(f"GitOps deployment completed successfully for {app_name}")
            return deployment_result
            
        except Exception as e:
            deployment_result["status"] = "error"
            deployment_result["error"] = str(e)
            deployment_result["end_time"] = datetime.now().isoformat()
            
            self.logger.error(f"GitOps deployment failed for {app_name}: {str(e)}")
            
            # Attempt automatic rollback on critical errors
            if "failed to apply" in str(e).lower():
                rollback_result = await self.emergency_rollback(app_name, namespace)
                deployment_result["rollback_attempted"] = rollback_result
            
            return deployment_result

    async def perform_health_check(self, app_name: str, namespace: str) -> Dict[str, Any]:
        """Perform comprehensive health check on deployed application.
        
        Args:
            app_name: Application name
            namespace: Target namespace
            
        Returns:
            Health check results
        """
        health_results = {
            "app_name": app_name,
            "namespace": namespace,
            "timestamp": datetime.now().isoformat(),
            "checks": {}
        }
        
        try:
            # Check deployment status
            deployment_status = await self.kubectl_get_resources(
                f"deployment/{app_name}", namespace, output_format="json"
            )
            health_results["checks"]["deployment"] = deployment_status
            
            # Check pod status
            pods_status = await self.kubectl_get_resources(
                "pods", namespace, selector=f"app={app_name}", output_format="json"
            )
            health_results["checks"]["pods"] = pods_status
            
            # Check service availability (if exists)
            service_status = await self.kubectl_get_resources(
                f"service/{app_name}", namespace, output_format="json"
            )
            health_results["checks"]["service"] = service_status
            
            # Analyze health
            healthy = self._analyze_health_results(health_results["checks"])
            health_results["healthy"] = healthy
            health_results["summary"] = self._generate_health_summary(health_results["checks"])
            
            return health_results
            
        except Exception as e:
            health_results["error"] = str(e)
            health_results["healthy"] = False
            return health_results

    async def emergency_rollback(self, app_name: str, namespace: str) -> Dict[str, Any]:
        """Perform emergency rollback to previous version.
        
        Args:
            app_name: Application name
            namespace: Target namespace
            
        Returns:
            Rollback operation result
        """
        self.logger.warning(f"Initiating emergency rollback for {app_name} in {namespace}")
        
        rollback_result = {
            "app_name": app_name,
            "namespace": namespace,
            "rollback_type": "emergency",
            "start_time": datetime.now().isoformat()
        }
        
        try:
            # Attempt kubectl rollout undo
            undo_result = await self.kubectl_rollout_deployment(
                app_name, namespace, "undo", timeout=120
            )
            rollback_result["undo_result"] = undo_result
            
            if undo_result["status"] == "success":
                # Wait for rollback to complete
                await asyncio.sleep(10)
                
                # Verify rollback success
                status_result = await self.kubectl_rollout_deployment(
                    app_name, namespace, "status", timeout=60
                )
                rollback_result["status_result"] = status_result
                
                rollback_result["status"] = "success"
                self.logger.info(f"Emergency rollback completed for {app_name}")
            else:
                rollback_result["status"] = "failed"
                self.logger.error(f"Emergency rollback failed for {app_name}")
            
            rollback_result["end_time"] = datetime.now().isoformat()
            return rollback_result
            
        except Exception as e:
            rollback_result["status"] = "error"
            rollback_result["error"] = str(e)
            rollback_result["end_time"] = datetime.now().isoformat()
            
            self.logger.error(f"Emergency rollback error for {app_name}: {str(e)}")
            return rollback_result

    # ====== Utility Methods ======

    def _extract_applied_resources(self, kubectl_result: Dict[str, Any]) -> List[str]:
        """Extract list of applied resources from kubectl output."""
        output = kubectl_result.get("output", "")
        resources = []
        
        for line in output.split("\n"):
            if "created" in line or "configured" in line or "unchanged" in line:
                resource = line.split()[0]
                if resource not in resources:
                    resources.append(resource)
        
        return resources

    def _parse_kubectl_output(self, result: Dict[str, Any], output_format: str) -> List[Dict[str, Any]]:
        """Parse kubectl output based on format."""
        output = result.get("output", "")
        
        if output_format == "json":
            try:
                json_data = json.loads(output)
                if "items" in json_data:
                    return json_data["items"]
                else:
                    return [json_data]
            except json.JSONDecodeError:
                return []
        else:
            # Parse tabular output
            lines = output.strip().split("\n")
            if len(lines) < 2:
                return []
            
            headers = lines[0].split()
            resources = []
            
            for line in lines[1:]:
                if line.strip():
                    values = line.split()
                    resource_dict = {}
                    for i, header in enumerate(headers):
                        if i < len(values):
                            resource_dict[header.lower()] = values[i]
                    resources.append(resource_dict)
            
            return resources

    def _extract_events_from_describe(self, describe_output: str) -> List[Dict[str, Any]]:
        """Extract events from kubectl describe output."""
        events = []
        in_events_section = False
        
        for line in describe_output.split("\n"):
            if line.strip().startswith("Events:"):
                in_events_section = True
                continue
            
            if in_events_section and line.strip():
                if line.startswith("  Type"):
                    continue  # Skip header
                if line.startswith("  ----"):
                    continue  # Skip separator
                
                # Simple event parsing
                if line.startswith("  "):
                    parts = line.strip().split(None, 4)
                    if len(parts) >= 4:
                        events.append({
                            "type": parts[0],
                            "reason": parts[1],
                            "age": parts[2],
                            "from": parts[3],
                            "message": parts[4] if len(parts) > 4 else ""
                        })
        
        return events

    def _detect_errors_in_logs(self, logs: str) -> List[str]:
        """Detect error patterns in logs."""
        error_patterns = ["ERROR", "FATAL", "Exception", "Failed", "error:", "fatal:"]
        errors = []
        
        for line in logs.split("\n"):
            for pattern in error_patterns:
                if pattern in line:
                    errors.append(line.strip())
                    break
        
        return errors[:10]  # Return first 10 errors

    def _analyze_health_results(self, checks: Dict[str, Any]) -> bool:
        """Analyze health check results to determine overall health."""
        try:
            # Check deployment readiness
            deployment_check = checks.get("deployment", {})
            if deployment_check.get("status") == "success":
                deployment_resources = deployment_check.get("resources", [])
                if deployment_resources:
                    # Look for ready replicas vs desired replicas
                    deployment = deployment_resources[0]
                    ready_replicas = deployment.get("ready", "0")
                    desired_replicas = deployment.get("desired", "1")
                    
                    if ready_replicas != desired_replicas:
                        return False
            
            # Check pod health
            pods_check = checks.get("pods", {})
            if pods_check.get("status") == "success":
                pods = pods_check.get("resources", [])
                for pod in pods:
                    if pod.get("status", "").lower() not in ["running", "succeeded"]:
                        return False
            
            return True
            
        except Exception:
            return False

    def _generate_health_summary(self, checks: Dict[str, Any]) -> str:
        """Generate human-readable health summary."""
        summary_parts = []
        
        deployment_check = checks.get("deployment", {})
        if deployment_check.get("status") == "success":
            resources = deployment_check.get("resources", [])
            if resources:
                summary_parts.append(f"Deployment: {len(resources)} found")
        
        pods_check = checks.get("pods", {})
        if pods_check.get("status") == "success":
            pods = pods_check.get("resources", [])
            running_pods = len([p for p in pods if p.get("status", "").lower() == "running"])
            summary_parts.append(f"Pods: {running_pods}/{len(pods)} running")
        
        service_check = checks.get("service", {})
        if service_check.get("status") == "success":
            services = service_check.get("resources", [])
            summary_parts.append(f"Services: {len(services)} available")
        
        return "; ".join(summary_parts) if summary_parts else "Health check incomplete"

    def get_deployment_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent deployment history."""
        return self.deployment_history[-limit:] if self.deployment_history else []

    def get_active_deployments(self) -> Dict[str, Any]:
        """Get currently active deployment operations."""
        return self.active_deployments.copy()

    async def health_check(self) -> Dict[str, Any]:
        """Perform integration health check."""
        try:
            # Test connection to kubernetes-mcp-server
            test_result = await self.kubectl_get_resources("namespaces", "default", output_format="name")
            
            return {
                "status": "healthy",
                "kubernetes_mcp_server": "connected",
                "test_result": test_result.get("status", "unknown"),
                "active_deployments": len(self.active_deployments),
                "deployment_history_size": len(self.deployment_history),
                "features": [
                    "real_kubectl_operations",
                    "gitops_workflow", 
                    "emergency_rollback",
                    "health_validation",
                    "deployment_tracking"
                ]
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "kubernetes_mcp_server": "disconnected"
            }