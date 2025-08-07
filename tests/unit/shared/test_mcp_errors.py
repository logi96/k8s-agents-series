"""Tests for MCP Errors - Exception Classes Coverage.

Simple coverage tests for MCP error exception classes to reach 30% threshold.
"""

import pytest
from agents.shared.mcp_errors import (
    MCPClientError, MCPConnectionError, MCPTimeoutError, MCPAuthError, 
    MCPResourceNotFoundError, MCPServerError, MCPNetworkError
)


class TestMCPErrorExceptions:
    """Test MCP Error exception classes."""
    
    def test_mcp_client_error_base(self):
        """Test MCPClientError base exception."""
        error = MCPClientError("Base error")
        
        assert str(error) == "Base error"
        assert isinstance(error, Exception)
    
    def test_mcp_connection_error(self):
        """Test MCPConnectionError."""
        error = MCPConnectionError("Connection failed")
        
        assert str(error) == "Connection failed"
        assert isinstance(error, MCPClientError)
    
    def test_mcp_timeout_error(self):
        """Test MCPTimeoutError."""
        error = MCPTimeoutError("Timeout occurred")
        
        assert str(error) == "Timeout occurred"
        assert isinstance(error, MCPClientError)
    
    def test_mcp_auth_error(self):
        """Test MCPAuthError."""
        error = MCPAuthError("Authentication failed")
        
        assert str(error) == "Authentication failed"
        assert isinstance(error, MCPClientError)
    
    def test_mcp_resource_not_found_error(self):
        """Test MCPResourceNotFoundError."""
        error = MCPResourceNotFoundError("Resource not found")
        
        assert str(error) == "Resource not found"
        assert isinstance(error, MCPClientError)
    
    def test_mcp_server_error(self):
        """Test MCPServerError."""
        error = MCPServerError("Server error")
        
        assert str(error) == "Server error"
        assert isinstance(error, MCPClientError)
    
    def test_mcp_network_error(self):
        """Test MCPNetworkError."""
        error = MCPNetworkError("Network error")
        
        assert str(error) == "Network error"
        assert isinstance(error, MCPClientError)


