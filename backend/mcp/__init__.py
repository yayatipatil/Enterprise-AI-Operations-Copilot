"""
Model Context Protocol (MCP) Integration Module.
Provides lightweight document repository access, client website connector, GitHub developer ecosystem analyzer, and report conversion tools conforming to MCP specifications.
"""

from backend.mcp.document_server import mcp_document_server
from backend.mcp.client.website_mcp_client import website_mcp_client, WebsiteMCPClient
from backend.mcp.client.github_mcp_client import github_mcp_client, GithubMCPClient
from backend.mcp.client.report_mcp_client import report_mcp_client, ReportMCPClient
