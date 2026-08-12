import sys
import os
import json
import logging
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logger = logging.getLogger("backend.mcp.client")

class ReportMCPClient:
    """
    MCP Client that connects to the dedicated MCP Report Conversion Server process
    over stdio transport using the official Python MCP SDK.
    """

    def __init__(self, server_script_path: Optional[str] = None):
        if server_script_path:
            self.server_path = Path(server_script_path).resolve()
        else:
            self.server_path = (
                Path(__file__).parent.parent / "servers" / "report_conversion" / "server.py"
            ).resolve()

    def _get_server_params(self) -> StdioServerParameters:
        # Pass environment including CLOUDCONVERT_API_KEY to server
        env = dict(os.environ)
        return StdioServerParameters(
            command=sys.executable,
            args=[str(self.server_path)],
            env=env
        )

    async def list_tools(self) -> List[Dict[str, Any]]:
        """
        Discovers available tools exposed by the MCP Server.
        """
        logger.info(f"Connecting MCP Client to MCP Server at: {self.server_path}")
        try:
            params = self._get_server_params()
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    logger.info("MCP Client connected successfully")
                    tools_result = await session.list_tools()
                    discovered = []
                    for tool in tools_result.tools:
                        discovered.append({
                            "name": tool.name,
                            "description": tool.description,
                            "input_schema": getattr(tool, "input_schema", getattr(tool, "inputSchema", {}))
                        })
                    logger.info(f"MCP tools discovered: {[t['name'] for t in discovered]}")
                    return discovered
        except Exception as e:
            logger.error(f"Failed to discover tools from MCP Server: {e}", exc_info=True)
            raise RuntimeError(f"MCP Server connection failed: {str(e)}")

    async def convert_report(self, report_path: str, target_format: str) -> Dict[str, Any]:
        """
        Invokes the convert_report_format MCP tool on the MCP Server.
        """
        logger.info(f"MCP Client invoking convert_report_format | File: {report_path} | Format: {target_format}")
        params = self._get_server_params()

        try:
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    logger.info("MCP Client connected")

                    # Verify tool exists via discovery
                    tools_result = await session.list_tools()
                    tool_names = [t.name for t in tools_result.tools]
                    logger.info(f"MCP tools discovered: {tool_names}")

                    if "convert_report_format" not in tool_names:
                        logger.error("MCP tool convert_report_format not found on MCP Server.")
                        return {
                            "status": "error",
                            "error_type": "tool_not_found",
                            "message": "Conversion service tool 'convert_report_format' was not exposed by MCP Server."
                        }

                    # Call MCP Tool
                    logger.info(f"Tool called: convert_report_format with format: {target_format}")
                    call_result = await session.call_tool(
                        "convert_report_format",
                        {
                            "report_path": report_path,
                            "target_format": target_format
                        }
                    )

                    # Extract result content
                    if hasattr(call_result, "structured_content") and call_result.structured_content:
                        if isinstance(call_result.structured_content, dict) and "result" in call_result.structured_content:
                            return call_result.structured_content["result"]
                        return call_result.structured_content

                    if hasattr(call_result, "content") and call_result.content:
                        for content_block in call_result.content:
                            if hasattr(content_block, "text") and content_block.text:
                                try:
                                    parsed = json.loads(content_block.text)
                                    return parsed
                                except Exception:
                                    return {"status": "success", "message": content_block.text}

                    return {
                        "status": "error",
                        "error_type": "empty_response",
                        "message": "MCP tool returned empty result."
                    }

        except FileNotFoundError as fnf:
            logger.error(f"MCP Server script not found: {fnf}")
            return {
                "status": "error",
                "error_type": "mcp_server_unavailable",
                "message": "Conversion service is currently unavailable. Please try again."
            }
        except Exception as e:
            logger.error(f"MCP Client communication error: {e}", exc_info=True)
            return {
                "status": "error",
                "error_type": "mcp_server_unavailable",
                "message": "Conversion service is currently unavailable. Please try again."
            }

report_mcp_client = ReportMCPClient()
