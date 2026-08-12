import sys
import os
import json
import logging
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logger = logging.getLogger("backend.mcp.website_client")

class WebsiteMCPClient:
    """
    MCP Client that connects to the dedicated Website Connector MCP Server process
    over stdio transport using the official Python MCP SDK.
    """

    def __init__(self, server_script_path: Optional[str] = None):
        if server_script_path:
            self.server_path = Path(server_script_path).resolve()
        else:
            self.server_path = (
                Path(__file__).parent.parent / "servers" / "website_connector" / "server.py"
            ).resolve()

    def _get_server_params(self) -> StdioServerParameters:
        env = dict(os.environ)
        return StdioServerParameters(
            command=sys.executable,
            args=[str(self.server_path)],
            env=env
        )

    async def list_tools(self) -> List[Dict[str, Any]]:
        logger.info(f"Connecting Website MCP Client to MCP Server at: {self.server_path}")
        try:
            params = self._get_server_params()
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    logger.info("Website MCP Client connected successfully")
                    tools_result = await session.list_tools()
                    discovered = []
                    for tool in tools_result.tools:
                        discovered.append({
                            "name": tool.name,
                            "description": tool.description,
                            "input_schema": getattr(tool, "input_schema", getattr(tool, "inputSchema", {}))
                        })
                    logger.info(f"Website MCP tools discovered: {[t['name'] for t in discovered]}")
                    return discovered
        except Exception as e:
            logger.error(f"Failed to discover tools from Website MCP Server: {e}", exc_info=True)
            raise RuntimeError(f"Website MCP Server connection failed: {str(e)}")

    async def fetch_client_website(self, client_name: str) -> Dict[str, Any]:
        logger.info(f"Website MCP Client invoking fetch_client_website | Client: {client_name}")
        params = self._get_server_params()
        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    call_result = await session.call_tool(
                        "fetch_client_website",
                        {"client_name": client_name}
                    )
                    return self._extract_result(call_result)
        except Exception as e:
            logger.error(f"Website MCP Client error in fetch_client_website: {e}", exc_info=True)
            return {"found": False, "error": f"Website MCP Server error: {str(e)}"}

    async def export_client_excel(self, client_name: str) -> Dict[str, Any]:
        logger.info(f"Website MCP Client invoking export_client_excel | Client: {client_name}")
        params = self._get_server_params()
        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    call_result = await session.call_tool(
                        "export_client_excel",
                        {"client_name": client_name}
                    )
                    return self._extract_result(call_result)
        except Exception as e:
            logger.error(f"Website MCP Client error in export_client_excel: {e}", exc_info=True)
            return {"status": "error", "error": f"Website MCP Server error: {str(e)}"}

    async def list_clients(self) -> Dict[str, Any]:
        logger.info("Website MCP Client invoking list_registered_clients")
        params = self._get_server_params()
        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    call_result = await session.call_tool("list_registered_clients", {})
                    return self._extract_result(call_result)
        except Exception as e:
            logger.error(f"Website MCP Client error in list_registered_clients: {e}", exc_info=True)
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

website_mcp_client = WebsiteMCPClient()
