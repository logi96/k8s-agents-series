"""
CLI 메인 애플리케이션 단위 테스트

TDD RED 단계: 실패하는 테스트들
"""
import pytest
from unittest.mock import Mock, patch
from typer.testing import CliRunner
from interfaces.cli.main import app


class TestCLIBasicStructure:
    """CLI 기본 구조 테스트"""
    
    def setup_method(self):
        """각 테스트 메소드 전에 실행"""
        self.runner = CliRunner()
    
    def test_cli_app_exists(self):
        """CLI 애플리케이션이 존재하는지 테스트"""
        # RED: 이 테스트는 실패해야 함 (아직 interfaces.cli.main이 없음)
        from interfaces.cli.main import app
        assert app is not None
        assert hasattr(app, 'command')  # Typer app의 기본 속성
    
    def test_cli_help_command(self):
        """CLI --help 명령어가 동작하는지 테스트"""
        # RED: 이 테스트는 실패해야 함
        result = self.runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "Kubernetes Intelligent Operations Assistant" in result.stdout
    
    def test_cli_has_chat_command(self):
        """chat 명령어가 존재하는지 테스트"""
        # RED: 이 테스트는 실패해야 함
        result = self.runner.invoke(app, ["chat", "--help"])
        assert result.exit_code == 0
        assert "대화형 채팅 모드" in result.stdout or "Interactive chat mode" in result.stdout
    
    def test_cli_has_analyze_command(self):
        """analyze 명령어가 존재하는지 테스트"""
        # RED: 이 테스트는 실패해야 함
        result = self.runner.invoke(app, ["analyze", "--help"])
        assert result.exit_code == 0
        assert "분석" in result.stdout or "analyze" in result.stdout
    
    def test_cli_has_optimize_command(self):
        """optimize 명령어가 존재하는지 테스트"""
        # RED: 이 테스트는 실패해야 함
        result = self.runner.invoke(app, ["optimize", "--help"])
        assert result.exit_code == 0
        assert "최적화" in result.stdout or "optimization" in result.stdout
    
    def test_cli_has_scan_command(self):
        """scan 명령어가 존재하는지 테스트"""
        # RED: 이 테스트는 실패해야 함
        result = self.runner.invoke(app, ["scan", "--help"])
        assert result.exit_code == 0
        assert "스캔" in result.stdout or "scan" in result.stdout
    
    def test_cli_has_troubleshoot_command(self):
        """troubleshoot 명령어가 존재하는지 테스트"""
        # RED: 이 테스트는 실패해야 함
        result = self.runner.invoke(app, ["troubleshoot", "--help"])
        assert result.exit_code == 0
        assert "문제" in result.stdout or "troubleshoot" in result.stdout


class TestCLIConfiguration:
    """CLI 설정 관련 테스트"""
    
    def test_cli_config_loading(self):
        """CLI 설정 로딩 테스트"""
        # RED: 이 테스트는 실패해야 함
        from interfaces.cli.main import K8sOpsCLI
        
        cli = K8sOpsCLI()
        assert cli.config is not None
        assert "cli" in cli.config
        assert "display" in cli.config
    
    def test_cli_default_config(self):
        """기본 설정값 테스트"""
        # RED: 이 테스트는 실패해야 함
        from interfaces.cli.main import K8sOpsCLI
        
        cli = K8sOpsCLI()
        default_config = cli._get_default_config()
        
        assert default_config["cli"]["default_output_format"] == "table"
        assert default_config["cli"]["history_limit"] == 100
        assert default_config["display"]["theme"] == "dark"
        assert default_config["agents"]["master_timeout"] == 300


class TestCLISession:
    """CLI 세션 관리 테스트"""
    
    def test_cli_session_initialization(self):
        """CLI 세션 초기화 테스트"""
        # RED: 이 테스트는 실패해야 함
        from interfaces.cli.main import K8sOpsCLI
        
        cli = K8sOpsCLI()
        assert cli.session_id is not None
        assert len(cli.session_id) > 0
        assert cli.history == []
        assert cli.master_agent is None
    
    def test_cli_history_management(self):
        """CLI 히스토리 관리 테스트"""
        # RED: 이 테스트는 실패해야 함  
        from interfaces.cli.main import K8sOpsCLI
        
        cli = K8sOpsCLI()
        
        # 히스토리 추가 테스트
        initial_count = len(cli.history)
        
        # process_query 메소드가 히스토리를 추가하는지 테스트
        # (실제로는 async 메소드이므로 모킹 필요)
        with patch.object(cli, '_init_master'):
            test_query = "test query"
            # 여기서 실제 호출은 안하고 히스토리 구조만 테스트
            expected_history_entry = {
                "query": test_query,
                "context": None,
                "response": None
            }
            # 히스토리 구조가 올바른지 확인
            assert isinstance(cli.history, list)