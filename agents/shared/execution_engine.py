"""Universal Execution Engine for Agent-Based Automation.

범용적인 실행 엔진으로, 권장사항을 실행 가능한 계획으로 변환하고
단계별로 안전하게 실행하는 기능을 제공합니다.

원본: K8s 지능형 운영 시스템의 OptimizationExecutor
적용 가능: 모든 도메인의 자동화 작업 실행
"""

import asyncio
import logging
from collections.abc import Callable
from datetime import datetime
from typing import Any

from .data_models import (
    ExecutionContext,
    ExecutionPlan,
    ExecutionStatus,
    ExecutionStep,
    Priority,
    Recommendation,
    TaskType,
    ToolResult,
)


class ExecutionEngine:
    """범용 실행 엔진.

    권장사항을 실행 계획으로 변환하고, 단계별로 안전하게 실행하는 엔진입니다.
    도메인에 관계없이 사용할 수 있도록 설계되었습니다.
    """

    def __init__(self, tool_executors: dict[str, Callable[..., Any]] | None = None):
        """Initialize ExecutionEngine with tool executors.

        Args:
            tool_executors: 도구별 실행 함수 딕셔너리
                           예: {"kubectl": self._execute_kubectl,
                                "docker": self._execute_docker}.
        """
        self.tool_executors = tool_executors or {}
        self.active_plans: dict[str, ExecutionContext] = {}
        self.execution_history: list[ExecutionContext] = []
        self.logger = logging.getLogger(__name__)

        # 기본 실행 함수들
        self._setup_default_executors()

    def _setup_default_executors(self) -> None:
        """기본 실행 함수들 설정."""
        self.tool_executors.update(
            {
                "shell": self._execute_shell_command,
                "python": self._execute_python_script,
                "http": self._execute_http_request,
                "file": self._execute_file_operation,
            }
        )

    async def create_execution_plan(
        self, recommendations: list[Recommendation]
    ) -> ExecutionPlan:
        """권장사항을 실행 계획으로 변환."""
        if not recommendations:
            raise ValueError("At least one recommendation is required")

        # 여러 권장사항을 하나의 실행 계획으로 통합
        all_steps = []
        plan_description = []

        for i, rec in enumerate(recommendations):
            rec_plan = rec.to_execution_plan()

            # 단계 ID에 권장사항 구분자 추가
            for step in rec_plan.steps:
                step.id = f"rec{i+1}_{step.id}"
                all_steps.append(step)

            plan_description.append(rec.title)

        # 의존성 분석 및 최적화
        optimized_steps = self._optimize_step_order(all_steps)

        plan = ExecutionPlan(
            id=f"plan_{len(self.execution_history):04d}",
            name=(
                f"Execution Plan: {', '.join(plan_description[:3])}"
                f"{'...' if len(plan_description) > 3 else ''}"
            ),
            description=(
                f"Execute {len(recommendations)} recommendations "
                f"with {len(optimized_steps)} steps"
            ),
            task_type=TaskType.GENERAL,  # 기본값으로 설정
            steps=optimized_steps,
            priority=Priority.MEDIUM,  # 기본 우선순위 사용
            estimated_duration=sum(step.timeout for step in optimized_steps),
            metadata={
                "recommendation_count": len(recommendations),
                "original_recommendations": [rec.id for rec in recommendations],
            },
        )

        return plan

    def _optimize_step_order(self, steps: list[ExecutionStep]) -> list[ExecutionStep]:
        """단계 순서 최적화 (의존성 기반)."""
        # 간단한 토폴로지 정렬 구현
        # 실제 프로젝트에서는 더 정교한 의존성 분석이 필요

        ordered_steps: list[ExecutionStep] = []
        remaining_steps = steps.copy()

        while remaining_steps:
            # 의존성이 없거나 모든 의존성이 이미 처리된 단계 찾기
            executable_steps = []
            for step in remaining_steps:
                if not step.dependencies or all(
                    dep_id in [s.id for s in ordered_steps]
                    for dep_id in step.dependencies
                ):
                    executable_steps.append(step)

            if not executable_steps:
                # 순환 의존성이 있는 경우 강제로 처리
                self.logger.warning(
                    "Possible circular dependency detected, proceeding anyway"
                )
                executable_steps = [remaining_steps[0]]

            # 우선순위가 높은 단계부터 처리
            executable_steps.sort(key=lambda s: s.timeout)  # 빠른 작업부터

            for step in executable_steps:
                ordered_steps.append(step)
                remaining_steps.remove(step)

        return ordered_steps

    async def execute_plan(
        self, plan: ExecutionPlan, auto_approve: bool = False, dry_run: bool = False
    ) -> dict[str, Any]:
        """실행 계획을 단계별로 실행."""
        context = ExecutionContext(plan)
        context.start_time = datetime.now()

        self.active_plans[plan.id] = context
        plan.status = ExecutionStatus.RUNNING

        execution_result: dict[str, Any] = {
            "plan_id": plan.id,
            "status": "running",
            "completed_steps": 0,
            "total_steps": len(plan.steps),
            "progress": 0.0,
            "results": list[dict[str, Any]](),
            "dry_run": dry_run,
        }

        try:
            for i, step in enumerate(plan.steps):
                context.current_step_index = i

                # 의존성 확인
                if not await self._check_dependencies(step, plan.steps[:i]):
                    raise Exception(f"Dependency check failed for step {step.id}")

                # 사용자 승인 확인 (dry_run이 아닌 경우)
                if (
                    not dry_run
                    and not auto_approve
                    and not await self._get_user_approval(step)
                ):
                    plan.status = ExecutionStatus.PENDING
                    execution_result["status"] = "pending_approval"
                    execution_result["pending_step"] = step.id
                    return execution_result

                # 단계 실행
                if dry_run:
                    step_result = await self._simulate_step(step)
                else:
                    step_result = await self._execute_step(step, context)

                execution_result["results"].append(step_result)

                if step.status == ExecutionStatus.FAILED:
                    if not dry_run:
                        await self._rollback_plan(context, i)
                    execution_result["status"] = "failed"
                    execution_result["error"] = step.error
                    break

                # 진행률 업데이트
                context.update_progress()
                execution_result["completed_steps"] = i + 1
                execution_result["progress"] = plan.progress

            if execution_result["completed_steps"] == len(plan.steps):
                plan.status = ExecutionStatus.COMPLETED
                execution_result["status"] = "completed"
                context.end_time = datetime.now()
                self.execution_history.append(context)

        except Exception as e:
            plan.status = ExecutionStatus.FAILED
            execution_result["status"] = "failed"
            execution_result["error"] = str(e)
            context.add_log("ERROR", f"Plan execution failed: {str(e)}")

        finally:
            if plan.id in self.active_plans:
                del self.active_plans[plan.id]

        return execution_result

    async def _execute_step(
        self, step: ExecutionStep, context: ExecutionContext
    ) -> dict[str, Any]:
        """개별 실행 단계 수행."""
        step.status = ExecutionStatus.RUNNING
        step.start_time = datetime.now()

        context.add_log("INFO", f"Starting step: {step.description}")

        try:
            # 실행 함수 결정
            executor = self._determine_executor(step.command)

            # 타임아웃 설정하여 실행
            result = await asyncio.wait_for(
                executor(step.command, context), timeout=step.timeout
            )

            # 실행 결과 검증
            validation_result = await self._validate_step_result(step, result, context)

            if validation_result["valid"]:
                step.status = ExecutionStatus.COMPLETED
                step.result = result
                context.add_log("INFO", f"Step completed successfully: {step.id}")
            else:
                step.status = ExecutionStatus.FAILED
                step.error = validation_result.get("error")
                context.add_log(
                    "ERROR", f"Step validation failed: {validation_result['error']}"
                )

        except TimeoutError:
            step.status = ExecutionStatus.FAILED
            step.error = f"Step timed out after {step.timeout} seconds"
            context.add_log("ERROR", f"Step timed out: {step.id}")

        except Exception as e:
            step.status = ExecutionStatus.FAILED
            step.error = str(e)
            context.add_log("ERROR", f"Step execution failed: {str(e)}")

            # 재시도 로직
            if step.retry_count < step.max_retries:
                step.retry_count += 1
                context.add_log(
                    "INFO", f"Retrying step {step.id} (attempt {step.retry_count})"
                )
                await asyncio.sleep(2**step.retry_count)  # 지수 백오프
                return await self._execute_step(step, context)

        finally:
            step.end_time = datetime.now()

        return {
            "step_id": step.id,
            "status": step.status.value,
            "duration": (
                (step.end_time - step.start_time).total_seconds()
                if step.end_time and step.start_time
                else 0
            ),
            "result": step.result,
            "error": step.error,
            "retry_count": step.retry_count,
        }

    def _determine_executor(self, command: str) -> Callable[..., Any]:
        """명령어에 따른 실행 함수 결정."""
        if command.startswith("http://") or command.startswith("https://"):
            return self.tool_executors["http"]
        elif command.startswith("python "):
            return self.tool_executors["python"]
        elif command.startswith("file:"):
            return self.tool_executors["file"]
        else:
            # 등록된 도구별 실행 함수 확인
            for tool_name, executor in self.tool_executors.items():
                if command.startswith(tool_name):
                    return executor

            # 기본값: shell 명령어
            return self.tool_executors["shell"]

    async def _execute_shell_command(
        self, command: str, context: ExecutionContext
    ) -> ToolResult:
        """셸 명령어 실행."""
        start_time = datetime.now()

        try:
            process = await asyncio.create_subprocess_shell(
                command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            result = ToolResult(
                tool_name="shell",
                command=command,
                status="success" if process.returncode == 0 else "error",
                output=stdout.decode() if stdout else None,
                error=stderr.decode() if stderr else None,
                exit_code=process.returncode,
                duration=(datetime.now() - start_time).total_seconds(),
            )

            return result

        except Exception as e:
            return ToolResult(
                tool_name="shell",
                command=command,
                status="error",
                error=str(e),
                duration=(datetime.now() - start_time).total_seconds(),
            )

    async def _execute_python_script(
        self, command: str, context: ExecutionContext
    ) -> ToolResult:
        """Python 스크립트 실행."""
        # "python script.py" 형태에서 스크립트 부분 추출
        script_path = command.replace("python ", "", 1)

        start_time = datetime.now()

        try:
            process = await asyncio.create_subprocess_exec(
                "python",
                script_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await process.communicate()

            return ToolResult(
                tool_name="python",
                command=command,
                status="success" if process.returncode == 0 else "error",
                output=stdout.decode() if stdout else None,
                error=stderr.decode() if stderr else None,
                exit_code=process.returncode,
                duration=(datetime.now() - start_time).total_seconds(),
            )

        except Exception as e:
            return ToolResult(
                tool_name="python",
                command=command,
                status="error",
                error=str(e),
                duration=(datetime.now() - start_time).total_seconds(),
            )

    async def _execute_http_request(
        self, command: str, context: ExecutionContext
    ) -> ToolResult:
        """HTTP 요청 실행 (간단한 구현)."""
        try:
            import aiohttp
        except ImportError:
            return ToolResult(
                tool_name="http",
                command=command,
                status="error",
                error="aiohttp module not available",
                duration=0.0,
            )

        start_time = datetime.now()

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(command) as response:
                    content = await response.text()

                    return ToolResult(
                        tool_name="http",
                        command=command,
                        status="success" if response.status < 400 else "error",
                        output=content,
                        exit_code=response.status,
                        duration=(datetime.now() - start_time).total_seconds(),
                        metadata={"status_code": response.status},
                    )

        except Exception as e:
            return ToolResult(
                tool_name="http",
                command=command,
                status="error",
                error=str(e),
                duration=(datetime.now() - start_time).total_seconds(),
            )

    async def _execute_file_operation(
        self, command: str, context: ExecutionContext
    ) -> ToolResult:
        """파일 작업 실행."""
        # "file:operation:path" 형태로 파싱
        parts = command.split(":", 2)
        if len(parts) != 3:
            return ToolResult(
                tool_name="file",
                command=command,
                status="error",
                error="Invalid file command format. Expected: file:operation:path",
            )

        operation = parts[1]
        file_path = parts[2]

        start_time = datetime.now()

        try:
            if operation == "read":
                with open(file_path) as f:
                    content = f.read()
                output = content
            elif operation == "exists":
                import os

                output = str(os.path.exists(file_path))
            elif operation == "size":
                import os

                output = (
                    str(os.path.getsize(file_path))
                    if os.path.exists(file_path)
                    else "0"
                )
            else:
                raise ValueError(f"Unsupported file operation: {operation}")

            return ToolResult(
                tool_name="file",
                command=command,
                status="success",
                output=output,
                duration=(datetime.now() - start_time).total_seconds(),
            )

        except Exception as e:
            return ToolResult(
                tool_name="file",
                command=command,
                status="error",
                error=str(e),
                duration=(datetime.now() - start_time).total_seconds(),
            )

    async def _simulate_step(self, step: ExecutionStep) -> dict[str, Any]:
        """Dry run을 위한 단계 시뮬레이션."""
        step.status = ExecutionStatus.COMPLETED
        step.start_time = datetime.now()
        step.end_time = datetime.now()
        step.result = {"simulated": True, "command": step.command}

        return {
            "step_id": step.id,
            "status": "simulated",
            "duration": 0.1,
            "result": step.result,
            "error": None,
        }

    async def _validate_step_result(
        self, step: ExecutionStep, result: ToolResult, context: ExecutionContext
    ) -> dict[str, Any]:
        """실행 결과 검증."""
        try:
            if step.validation == "echo 'Validation completed'":
                # 기본 검증: 단순히 성공 여부만 확인
                return {"valid": result.status == "success"}

            # 사용자 정의 검증 로직 실행
            validation_executor = self._determine_executor(step.validation)
            validation_result = await validation_executor(step.validation, context)

            if validation_result.status == "success":
                return {"valid": True}
            else:
                return {
                    "valid": False,
                    "error": f"Validation failed: {validation_result.error}",
                }

        except Exception as e:
            return {"valid": False, "error": f"Validation error: {str(e)}"}

    async def _check_dependencies(
        self, step: ExecutionStep, previous_steps: list[ExecutionStep]
    ) -> bool:
        """단계 의존성 확인."""
        if not step.dependencies:
            return True

        for dep_id in step.dependencies:
            dep_step = next((s for s in previous_steps if s.id == dep_id), None)
            if not dep_step or dep_step.status != ExecutionStatus.COMPLETED:
                return False

        return True

    async def _get_user_approval(self, step: ExecutionStep) -> bool:
        """사용자 승인 확인 (기본 구현)."""
        # 실제 구현에서는 사용자 인터페이스와 연동
        if "critical" in step.description.lower():
            return False  # 중요한 작업은 수동 승인 필요
        return True  # 일반 작업은 자동 승인

    async def _rollback_plan(
        self, context: ExecutionContext, failed_step_index: int
    ) -> None:
        """실패한 계획 롤백."""
        self.logger.info(f"Starting plan rollback for plan {context.plan.id}")

        # 완료된 단계들을 역순으로 롤백
        for i in range(failed_step_index - 1, -1, -1):
            step = context.plan.steps[i]
            if step.status == ExecutionStatus.COMPLETED and step.rollback_command:
                try:
                    rollback_executor = self._determine_executor(step.rollback_command)
                    await rollback_executor(step.rollback_command, context)
                    context.add_log("INFO", f"Step rolled back: {step.id}")
                except Exception as e:
                    context.add_log(
                        "ERROR", f"Rollback failed for step {step.id}: {str(e)}"
                    )

        context.plan.status = ExecutionStatus.ROLLED_BACK

    def get_execution_status(self, plan_id: str) -> dict[str, Any] | None:
        """실행 상태 조회."""
        if plan_id in self.active_plans:
            context = self.active_plans[plan_id]
            plan = context.plan

            current_step = context.get_current_step()

            return {
                "plan_id": plan_id,
                "status": plan.status.value,
                "progress": plan.progress,
                "steps_completed": sum(
                    1 for step in plan.steps if step.status == ExecutionStatus.COMPLETED
                ),
                "total_steps": len(plan.steps),
                "current_step": current_step.id if current_step else None,
                "estimated_completion": self._estimate_completion_time(context),
                "start_time": (
                    context.start_time.isoformat() if context.start_time else None
                ),
                "logs": context.logs[-10:],  # 최근 10개 로그만
            }

        # 완료된 계획에서 찾기
        for context in self.execution_history:
            if context.plan.id == plan_id:
                return {
                    "plan_id": plan_id,
                    "status": context.plan.status.value,
                    "progress": context.plan.progress,
                    "completed": True,
                    "start_time": (
                        context.start_time.isoformat() if context.start_time else None
                    ),
                    "end_time": (
                        context.end_time.isoformat() if context.end_time else None
                    ),
                    "duration": (
                        (context.end_time - context.start_time).total_seconds()
                        if context.end_time and context.start_time
                        else 0
                    ),
                }

        return None

    def _estimate_completion_time(self, context: ExecutionContext) -> str | None:
        """완료 예상 시간 계산."""
        if not context.start_time:
            return None

        completed_steps = sum(
            1 for step in context.plan.steps if step.status == ExecutionStatus.COMPLETED
        )
        if completed_steps == 0:
            return None

        elapsed = datetime.now() - context.start_time
        avg_step_time = elapsed / completed_steps
        remaining_steps = len(context.plan.steps) - completed_steps

        estimated_remaining = avg_step_time * remaining_steps
        estimated_completion = datetime.now() + estimated_remaining

        return estimated_completion.strftime("%H:%M:%S")

    def add_tool_executor(
        self, tool_name: str, executor_func: Callable[..., Any]
    ) -> None:
        """도구별 실행 함수 추가."""
        self.tool_executors[tool_name] = executor_func

    def list_active_plans(self) -> list[dict[str, Any]]:
        """실행 중인 모든 계획 목록."""
        return [
            {
                "plan_id": plan_id,
                "name": context.plan.name,
                "status": context.plan.status.value,
                "progress": context.plan.progress,
                "task_type": context.plan.task_type.value,
                "start_time": (
                    context.start_time.isoformat() if context.start_time else None
                ),
            }
            for plan_id, context in self.active_plans.items()
        ]
