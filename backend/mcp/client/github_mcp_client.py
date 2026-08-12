import sys
import os
import json
import logging
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logger = logging.getLogger("backend.mcp.github_client")

class GithubMCPClient:
    """
    MCP Client that connects to the dedicated GitHub Analyzer MCP Server process
    over stdio transport using the official Python MCP SDK.
    """

    def __init__(self, server_script_path: Optional[str] = None):
        if server_script_path:
            self.server_path = Path(server_script_path).resolve()
        else:
            self.server_path = (
                Path(__file__).parent.parent / "servers" / "github_analyzer" / "server.py"
            ).resolve()

    def _get_server_params(self) -> StdioServerParameters:
        env = dict(os.environ)
        return StdioServerParameters(
            command=sys.executable,
            args=[str(self.server_path)],
            env=env
        )

    async def list_tools(self) -> List[Dict[str, Any]]:
        logger.info(f"Connecting GitHub MCP Client to MCP Server at: {self.server_path}")
        try:
            params = self._get_server_params()
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    logger.info("GitHub MCP Client connected successfully")
                    tools_result = await session.list_tools()
                    discovered = []
                    for tool in tools_result.tools:
                        discovered.append({
                            "name": tool.name,
                            "description": tool.description,
                            "input_schema": getattr(tool, "input_schema", getattr(tool, "inputSchema", {}))
                        })
                    logger.info(f"GitHub MCP tools discovered: {[t['name'] for t in discovered]}")
                    return discovered
        except Exception as e:
            logger.error(f"Failed to discover tools from GitHub MCP Server: {e}", exc_info=True)
            raise RuntimeError(f"GitHub MCP Server connection failed: {str(e)}")

    async def analyze_github(self, client_name: str, top_n: int = 10) -> Dict[str, Any]:
        logger.info(f"GitHub MCP Client invoking analyze_client_github | Client: {client_name}")
        params = self._get_server_params()
        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    call_result = await session.call_tool(
                        "analyze_client_github",
                        {"client_name": client_name, "top_n": top_n}
                    )
                    return self._extract_result(call_result)
        except Exception as e:
            logger.error(f"GitHub MCP Client error in analyze_client_github: {e}", exc_info=True)
            return {"status": "error", "error": f"GitHub MCP Server error: {str(e)}"}

    async def compare_github(self, client_names: List[str], top_n: int = 10) -> Dict[str, Any]:
        logger.info(f"GitHub MCP Client invoking compare_clients_github | Clients: {client_names}")
        params = self._get_server_params()
        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    call_result = await session.call_tool(
                        "compare_clients_github",
                        {"client_names": client_names, "top_n": top_n}
                    )
                    return self._extract_result(call_result)
        except Exception as e:
            logger.error(f"GitHub MCP Client error in compare_clients_github: {e}", exc_info=True)
            return {"status": "error", "error": f"GitHub MCP Server error: {str(e)}"}

    async def export_report(self, client_name: Optional[str], analysis_data: Dict[str, Any], format_type: str = "pdf") -> Dict[str, Any]:
        logger.info(f"GitHub MCP Client invoking export_github_report | Format: {format_type}")
        params = self._get_server_params()
        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    call_result = await session.call_tool(
                        "export_github_report",
                        {"client_name": client_name, "analysis_data": analysis_data, "format_type": format_type}
                    )
                    return self._extract_result(call_result)
        except Exception as e:
            logger.error(f"GitHub MCP Client error in export_github_report: {e}", exc_info=True)
            return {"status": "error", "error": f"GitHub MCP Server error: {str(e)}"}

    async def list_clients(self) -> Dict[str, Any]:
        logger.info("GitHub MCP Client invoking list_github_clients")
        params = self._get_server_params()
        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    call_result = await session.call_tool("list_github_clients", {})
                    return self._extract_result(call_result)
        except Exception as e:
            logger.error(f"GitHub MCP Client error in list_github_clients: {e}", exc_info=True)
            return {"clients": []}

    def _extract_result(self, call_result: Any) -> Dict[str, Any]:
        if hasattr(call_result, "structured_content") and call_result.structured_content:
            if isinstance(call_result.structured_content, dict) and "result" in call_result.structured_content:
                return call_result.structured_content["result"]
            return call_result.structured_content

        if hasattr(call_result, "content") and call_result.content:
            for block in call_result.content:
                if hasattr(block, "text") and block.text:
                    try:
                        return json.loads(block.text)
                    except Exception:
                        return {"status": "success", "message": block.text}

        return {"status": "error", "error": "Empty result from MCP Server."}

github_mcp_client = GithubMCPClient()
