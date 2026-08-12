import sys
import os
import asyncio
import logging
from typing import Dict, Any, List, Optional

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from mcp.server.mcpserver import MCPServer
from backend.mcp.servers.github_analyzer.tools.github_tools import (
    handle_analyze_client_github,
    handle_compare_clients_github,
    handle_export_github_report,
    handle_list_github_clients
)

logger = logging.getLogger("mcp_server.github_analyzer")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] GitHub MCP Server: %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)]
)

mcp_server = MCPServer("GithubAnalyzerMCPServer")
logger.info("MCP Server created: GithubAnalyzerMCPServer")

@mcp_server.tool(
    name="analyze_client_github",
    description="Analyzes an enterprise client organization's GitHub developer ecosystem, repositories, star metrics, and technical stack."
)
async def analyze_client_github(client_name: str, top_n: int = 10) -> Dict[str, Any]:
    logger.info(f"Tool called: analyze_client_github | Client: {client_name}")
    return handle_analyze_client_github(client_name=client_name, top_n=top_n)

@mcp_server.tool(
    name="compare_clients_github",
    description="Compares multiple enterprise client GitHub organizations side-by-side."
)
async def compare_clients_github(client_names: List[str], top_n: int = 10) -> Dict[str, Any]:
    logger.info(f"Tool called: compare_clients_github | Clients: {client_names}")
    return handle_compare_clients_github(client_names=client_names, top_n=top_n)

@mcp_server.tool(
    name="export_github_report",
    description="Exports single or multi-client GitHub ecosystem analysis into PDF, XLSX, DOCX, CSV, or Markdown format."
)
async def export_github_report(analysis_data: Dict[str, Any], client_name: Optional[str] = None, format_type: str = "pdf") -> Dict[str, Any]:
    logger.info(f"Tool called: export_github_report | Format: {format_type}")
    return handle_export_github_report(client_name=client_name, analysis_data=analysis_data, format_type=format_type)

@mcp_server.tool(
    name="list_github_clients",
    description="Lists registered GitHub client organizations available for developer ecosystem analysis."
)
async def list_github_clients() -> Dict[str, Any]:
    logger.info("Tool called: list_github_clients")
    return handle_list_github_clients()

def main():
    logger.info("GitHub MCP Server started")
    try:
        asyncio.run(mcp_server.run_stdio_async())
    except KeyboardInterrupt:
        logger.info("GitHub MCP Server stopped gracefully")
    except Exception as e:
        logger.error(f"GitHub MCP Server error: {e}", exc_info=True)

if __name__ == "__main__":
    main()
