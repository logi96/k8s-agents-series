"""Tool Integration Interface Patterns.

K8s 지능형 운영 시스템에서 추출한 MCP 기반 도구 통합 패턴들을 범용적으로 사용할 수 있도록 구현한 모듈입니다.

원본: K8s 시스템의 MCP (Model Context Protocol) 기반 도구 통합
적용 가능: 모든 도메인의 외부 도구 및 서비스 통합
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol

import aiohttp

from ..core.data_models import ToolResult


class ToolInterface(Protocol):
    """도구 인터페이스 프로토콜.

    모든 도구 통합 구현체가 따라야 하는 표준 인터페이스입니다.
    """

    async def execute(self, command: str, context: dict[str, Any] = None) -> ToolResult:
        """도구 실행."""
        ...

    def validate_command(self, command: str) -> bool:
        """명령어 유효성 검증."""
        ...

    def get_capabilities(self) -> list[str]:
        """도구 능력 목록 반환."""
        ...


@dataclass
class ToolConfig:
    """도구 설정."""

    name: str
    type: str  # shell, http, database, cloud, etc.
    endpoint: str | None = None
    credentials: dict[str, str] = field(default_factory=dict)
    timeout: int = 300
    retry_count: int = 3
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseTool(ABC):
    """기본 도구 클래스.

    모든 도구 구현체의 기본이 되는 추상 클래스입니다.
    """

    def __init__(self, config: ToolConfig):
        self.config = config
        self.logger = logging.getLogger(f"tool.{config.name}")
        self.execution_count = 0
        self.success_count = 0

    @abstractmethod
    async def execute(self, command: str, context: dict[str, Any] = None) -> ToolResult:
        """도구 실행 (하위 클래스에서 구현)."""
        pass

    @abstractmethod
    def validate_command(self, command: str) -> bool:
        """명령어 유효성 검증 (하위 클래스에서 구현)."""
        pass

    def get_capabilities(self) -> list[str]:
        """기본 능력 목록."""
        return [self.config.type]

    def get_stats(self) -> dict[str, Any]:
        """도구 통계."""
        return {
            "name": self.config.name,
            "type": self.config.type,
            "execution_count": self.execution_count,
            "success_count": self.success_count,
            "success_rate": (
                self.success_count / self.execution_count
                if self.execution_count > 0
                else 0
            ),
        }

    async def _execute_with_retry(self, operation: Callable, *args, **kwargs) -> Any:
        """재시도 로직이 포함된 실행."""
        last_exception = None

        for attempt in range(self.config.retry_count + 1):
            try:
                return await operation(*args, **kwargs)
            except Exception as e:
                last_exception = e
                if attempt < self.config.retry_count:
                    wait_time = 2**attempt  # 지수 백오프
                    self.logger.warning(
                        f"Attempt {attempt + 1} failed, retrying in {wait_time}s: {str(e)}"
                    )
                    await asyncio.sleep(wait_time)
                else:
                    self.logger.error(
                        f"All {self.config.retry_count + 1} attempts failed"
                    )

        raise last_exception


class ShellTool(BaseTool):
    """셸 명령어 실행 도구."""

    def __init__(self, config: ToolConfig = None):
        if not config:
            config = ToolConfig("shell", "shell", timeout=300)
        super().__init__(config)

    async def execute(self, command: str, context: dict[str, Any] = None) -> ToolResult:
        """셸 명령어 실행."""
        self.execution_count += 1
        start_time = datetime.now()

        if not self.validate_command(command):
            return ToolResult(
                tool_name=self.config.name,
                command=command,
                status="error",
                error="Invalid or unsafe command",
                duration=0,
            )

        try:

            async def run_command():
                process = await asyncio.create_subprocess_shell(
                    command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=context.get("working_directory") if context else None,
                )

                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), timeout=self.config.timeout
                )

                return process.returncode, stdout, stderr

            returncode, stdout, stderr = await self._execute_with_retry(run_command)

            result = ToolResult(
                tool_name=self.config.name,
                command=command,
                status="success" if returncode == 0 else "error",
                output=stdout.decode() if stdout else None,
                error=stderr.decode() if stderr else None,
                exit_code=returncode,
                duration=(datetime.now() - start_time).total_seconds(),
            )

            if returncode == 0:
                self.success_count += 1

            return result

        except TimeoutError:
            return ToolResult(
                tool_name=self.config.name,
                command=command,
                status="timeout",
                error=f"Command timed out after {self.config.timeout} seconds",
                duration=(datetime.now() - start_time).total_seconds(),
            )
        except Exception as e:
            return ToolResult(
                tool_name=self.config.name,
                command=command,
                status="error",
                error=str(e),
                duration=(datetime.now() - start_time).total_seconds(),
            )

    def validate_command(self, command: str) -> bool:
        """명령어 보안 검증."""
        # 위험한 명령어 패턴 검사
        dangerous_patterns = [
            "rm -rf /",
            "format",
            "mkfs",
            "> /dev/sda",
            "dd if=",
            ":(){ :|:& };:",  # fork bomb
        ]

        command_lower = command.lower()
        for pattern in dangerous_patterns:
            if pattern in command_lower:
                self.logger.warning(f"Dangerous command blocked: {command}")
                return False

        return True

    def get_capabilities(self) -> list[str]:
        """셸 도구 능력."""
        return ["shell", "system", "file_operations", "process_management"]


class HTTPTool(BaseTool):
    """HTTP API 호출 도구."""

    def __init__(self, config: ToolConfig = None):
        if not config:
            config = ToolConfig("http", "http", timeout=30)
        super().__init__(config)
        self.session: aiohttp.ClientSession | None = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """HTTP 세션 관리."""
        if self.session is None or self.session.closed:
            headers = {}
            if "api_key" in self.config.credentials:
                headers["Authorization"] = (
                    f"Bearer {self.config.credentials['api_key']}"
                )

            self.session = aiohttp.ClientSession(
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=self.config.timeout),
            )
        return self.session

    async def execute(self, command: str, context: dict[str, Any] = None) -> ToolResult:
        """HTTP 요청 실행."""
        self.execution_count += 1
        start_time = datetime.now()

        try:
            # 명령어 파싱: "GET https://api.example.com/data" 또는 "POST https://api.example.com/data {json_body}"
            parts = command.split(" ", 2)
            method = parts[0].upper()
            url = parts[1]
            body = json.loads(parts[2]) if len(parts) > 2 else None

            session = await self._get_session()

            async def make_request():
                async with session.request(method, url, json=body) as response:
                    content = await response.text()
                    return response.status, content, response.headers

            status_code, content, headers = await self._execute_with_retry(make_request)

            result = ToolResult(
                tool_name=self.config.name,
                command=command,
                status="success" if status_code < 400 else "error",
                output=content,
                exit_code=status_code,
                duration=(datetime.now() - start_time).total_seconds(),
                metadata={"headers": dict(headers)},
            )

            if status_code < 400:
                self.success_count += 1

            return result

        except Exception as e:
            return ToolResult(
                tool_name=self.config.name,
                command=command,
                status="error",
                error=str(e),
                duration=(datetime.now() - start_time).total_seconds(),
            )

    def validate_command(self, command: str) -> bool:
        """HTTP 명령어 검증."""
        try:
            parts = command.split(" ", 2)
            method = parts[0].upper()
            url = parts[1]

            # HTTP 메서드 검증
            if method not in [
                "GET",
                "POST",
                "PUT",
                "DELETE",
                "PATCH",
                "HEAD",
                "OPTIONS",
            ]:
                return False

            # URL 검증
            if not url.startswith(("http://", "https://")):
                return False

            # JSON body 검증 (있는 경우)
            if len(parts) > 2:
                json.loads(parts[2])

            return True
        except Exception:
            return False

    def get_capabilities(self) -> list[str]:
        """HTTP 도구 능력."""
        return ["http", "api", "rest", "webhook"]

    async def close(self):
        """리소스 정리."""
        if self.session and not self.session.closed:
            await self.session.close()


class DatabaseTool(BaseTool):
    """데이터베이스 연동 도구."""

    def __init__(self, config: ToolConfig):
        super().__init__(config)
        self.connection_pool = None

    async def execute(self, command: str, context: dict[str, Any] = None) -> ToolResult:
        """데이터베이스 쿼리 실행."""
        self.execution_count += 1
        start_time = datetime.now()

        if not self.validate_command(command):
            return ToolResult(
                tool_name=self.config.name,
                command=command,
                status="error",
                error="Invalid or unsafe SQL command",
                duration=0,
            )

        try:
            # 실제 구현에서는 사용하는 DB에 따라 다른 드라이버 사용
            # 예: asyncpg (PostgreSQL), aiomysql (MySQL), aiosqlite (SQLite)

            # 모의 구현
            query = command.replace("db:", "").strip()

            # 간단한 쿼리 시뮬레이션
            if query.upper().startswith("SELECT"):
                result_data = [{"id": 1, "name": "example"}]
            else:
                result_data = {"affected_rows": 1}

            self.success_count += 1

            return ToolResult(
                tool_name=self.config.name,
                command=command,
                status="success",
                output=json.dumps(result_data),
                duration=(datetime.now() - start_time).total_seconds(),
                metadata={
                    "query_type": (
                        "SELECT" if query.upper().startswith("SELECT") else "DML"
                    )
                },
            )

        except Exception as e:
            return ToolResult(
                tool_name=self.config.name,
                command=command,
                status="error",
                error=str(e),
                duration=(datetime.now() - start_time).total_seconds(),
            )

    def validate_command(self, command: str) -> bool:
        """SQL 명령어 보안 검증."""
        # SQL 인젝션 및 위험한 명령어 패턴 검사
        dangerous_patterns = [
            "drop table",
            "drop database",
            "truncate",
            "delete from",
            "update.*set",
            "--",
            ";--",
            "xp_cmdshell",
            "sp_executesql",
        ]

        command_lower = command.lower()
        for pattern in dangerous_patterns:
            if pattern in command_lower:
                self.logger.warning(f"Potentially dangerous SQL blocked: {command}")
                return False

        return True

    def get_capabilities(self) -> list[str]:
        """데이터베이스 도구 능력."""
        return ["database", "sql", "query", "data_access"]


class CloudTool(BaseTool):
    """클라우드 서비스 연동 도구 (AWS, GCP, Azure 등)."""

    def __init__(self, config: ToolConfig):
        super().__init__(config)
        self.cloud_provider = config.metadata.get("provider", "aws")

    async def execute(self, command: str, context: dict[str, Any] = None) -> ToolResult:
        """클라우드 명령어 실행."""
        self.execution_count += 1
        start_time = datetime.now()

        try:
            # 클라우드 제공업체별 명령어 파싱
            if self.cloud_provider == "aws":
                return await self._execute_aws_command(command, context)
            elif self.cloud_provider == "gcp":
                return await self._execute_gcp_command(command, context)
            elif self.cloud_provider == "azure":
                return await self._execute_azure_command(command, context)
            else:
                raise ValueError(f"Unsupported cloud provider: {self.cloud_provider}")

        except Exception as e:
            return ToolResult(
                tool_name=self.config.name,
                command=command,
                status="error",
                error=str(e),
                duration=(datetime.now() - start_time).total_seconds(),
            )

    async def _execute_aws_command(
        self, command: str, context: dict[str, Any]
    ) -> ToolResult:
        """AWS CLI 명령어 실행."""
        # "aws s3 ls" 형태의 명령어 처리
        start_time = datetime.now()

        # 모의 AWS CLI 실행
        if command.startswith("aws s3 ls"):
            output = "2024-01-01 12:00:00    example-bucket"
        elif command.startswith("aws ec2 describe-instances"):
            output = '{"Reservations": []}'
        else:
            output = "Command executed successfully"

        self.success_count += 1

        return ToolResult(
            tool_name=self.config.name,
            command=command,
            status="success",
            output=output,
            duration=(datetime.now() - start_time).total_seconds(),
            metadata={"provider": "aws"},
        )

    async def _execute_gcp_command(
        self, command: str, context: dict[str, Any]
    ) -> ToolResult:
        """GCP gcloud 명령어 실행."""
        start_time = datetime.now()

        # 모의 gcloud 실행
        output = "GCP command executed successfully"
        self.success_count += 1

        return ToolResult(
            tool_name=self.config.name,
            command=command,
            status="success",
            output=output,
            duration=(datetime.now() - start_time).total_seconds(),
            metadata={"provider": "gcp"},
        )

    async def _execute_azure_command(
        self, command: str, context: dict[str, Any]
    ) -> ToolResult:
        """Azure CLI 명령어 실행."""
        start_time = datetime.now()

        # 모의 az 실행
        output = "Azure command executed successfully"
        self.success_count += 1

        return ToolResult(
            tool_name=self.config.name,
            command=command,
            status="success",
            output=output,
            duration=(datetime.now() - start_time).total_seconds(),
            metadata={"provider": "azure"},
        )

    def validate_command(self, command: str) -> bool:
        """클라우드 명령어 검증."""
        # 클라우드 제공업체별 명령어 형식 검증
        if self.cloud_provider == "aws":
            return command.startswith("aws ")
        elif self.cloud_provider == "gcp":
            return command.startswith("gcloud ") or command.startswith("gsutil ")
        elif self.cloud_provider == "azure":
            return command.startswith("az ")

        return False

    def get_capabilities(self) -> list[str]:
        """클라우드 도구 능력."""
        base_capabilities = ["cloud", "infrastructure"]
        provider_capabilities = {
            "aws": ["s3", "ec2", "lambda", "rds", "cloudformation"],
            "gcp": ["gcs", "compute", "cloud_functions", "cloud_sql"],
            "azure": ["blob_storage", "virtual_machines", "functions", "sql_database"],
        }

        return base_capabilities + provider_capabilities.get(self.cloud_provider, [])


class ToolRegistry:
    """도구 등록 및 관리."""

    def __init__(self):
        self.tools: dict[str, BaseTool] = {}
        self.logger = logging.getLogger("tool_registry")

    def register_tool(self, tool: BaseTool) -> None:
        """도구 등록."""
        self.tools[tool.config.name] = tool
        self.logger.info(f"Registered tool: {tool.config.name} ({tool.config.type})")

    def unregister_tool(self, tool_name: str) -> None:
        """도구 등록 해제."""
        if tool_name in self.tools:
            del self.tools[tool_name]
            self.logger.info(f"Unregistered tool: {tool_name}")

    def get_tool(self, tool_name: str) -> BaseTool | None:
        """도구 조회."""
        return self.tools.get(tool_name)

    def find_tools_by_type(self, tool_type: str) -> list[BaseTool]:
        """타입별 도구 찾기."""
        return [tool for tool in self.tools.values() if tool.config.type == tool_type]

    def find_tools_by_capability(self, capability: str) -> list[BaseTool]:
        """능력별 도구 찾기."""
        return [
            tool
            for tool in self.tools.values()
            if capability in tool.get_capabilities()
        ]

    async def execute_with_best_tool(
        self, command: str, context: dict[str, Any] = None
    ) -> ToolResult:
        """가장 적합한 도구로 명령어 실행."""
        # 명령어 분석하여 적합한 도구 찾기
        best_tool = self._select_best_tool(command)

        if not best_tool:
            return ToolResult(
                tool_name="registry",
                command=command,
                status="error",
                error="No suitable tool found for this command",
            )

        return await best_tool.execute(command, context)

    def _select_best_tool(self, command: str) -> BaseTool | None:
        """명령어에 가장 적합한 도구 선택."""
        # 명령어 패턴 기반 도구 선택
        if command.startswith(
            ("http://", "https://", "GET ", "POST ", "PUT ", "DELETE ")
        ):
            return (
                self.find_tools_by_type("http")[0]
                if self.find_tools_by_type("http")
                else None
            )
        elif command.startswith(("aws ", "gcloud ", "az ")):
            return (
                self.find_tools_by_type("cloud")[0]
                if self.find_tools_by_type("cloud")
                else None
            )
        elif command.startswith("db:") or "SELECT " in command.upper():
            return (
                self.find_tools_by_type("database")[0]
                if self.find_tools_by_type("database")
                else None
            )
        else:
            # 기본적으로 셸 도구 사용
            return (
                self.find_tools_by_type("shell")[0]
                if self.find_tools_by_type("shell")
                else None
            )

    def get_all_capabilities(self) -> dict[str, list[str]]:
        """모든 도구의 능력 목록."""
        capabilities = {}
        for tool_name, tool in self.tools.items():
            capabilities[tool_name] = tool.get_capabilities()
        return capabilities

    def get_tool_stats(self) -> list[dict[str, Any]]:
        """모든 도구의 통계."""
        return [tool.get_stats() for tool in self.tools.values()]

    async def close_all(self):
        """모든 도구 리소스 정리."""
        for tool in self.tools.values():
            if hasattr(tool, "close"):
                await tool.close()


def create_default_tool_registry() -> ToolRegistry:
    """기본 도구들이 등록된 레지스트리 생성."""
    registry = ToolRegistry()

    # 기본 도구들 등록
    registry.register_tool(ShellTool())
    registry.register_tool(HTTPTool())

    # 데이터베이스 도구 (설정 필요)
    db_config = ToolConfig(
        name="database",
        type="database",
        credentials={"host": "localhost", "port": "5432", "database": "mydb"},
    )
    registry.register_tool(DatabaseTool(db_config))

    # 클라우드 도구들
    aws_config = ToolConfig(name="aws_cli", type="cloud", metadata={"provider": "aws"})
    registry.register_tool(CloudTool(aws_config))

    return registry


# 사용 예제
async def example_usage():
    """도구 통합 사용 예제."""
    # 도구 레지스트리 생성
    registry = create_default_tool_registry()

    # 다양한 명령어 실행
    commands = [
        "ls -la",  # 셸 명령어
        "GET https://api.github.com/user",  # HTTP 요청
        "db:SELECT * FROM users LIMIT 5",  # 데이터베이스 쿼리
        "aws s3 ls my-bucket",  # AWS CLI 명령어
    ]

    for command in commands:
        print(f"\nExecuting: {command}")
        result = await registry.execute_with_best_tool(command)
        print(f"Status: {result.status}")
        if result.output:
            print(f"Output: {result.output[:100]}...")
        if result.error:
            print(f"Error: {result.error}")

    # 도구 통계 출력
    print("\nTool Statistics:")
    for stats in registry.get_tool_stats():
        print(
            f"  {stats['name']}: {stats['execution_count']} executions, {stats['success_rate']:.1%} success"
        )

    # 리소스 정리
    await registry.close_all()


if __name__ == "__main__":
    asyncio.run(example_usage())
