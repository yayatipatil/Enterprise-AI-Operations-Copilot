import sys
import os
import asyncio
import logging
from typing import Dict, Any, List, Optional

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from mcp.server.mcpserver import MCPServer
from backend.mcp.servers.website_connector.tools.website_tools import (
    handle_fetch_client_website,
    handle_export_client_excel,
    handle_list_registered_clients
)

logger = logging.getLogger("mcp_server.website_connector")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] Website MCP Server: %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)]
)

mcp_server = MCPServer("WebsiteConnectorMCPServer")
logger.info("MCP Server created: WebsiteConnectorMCPServer")

@mcp_server.tool(
    name="fetch_client_website",
    description="Retrieves public website information, cleans text, and generates AI executive summary for a registered client."
)
async def fetch_client_website(client_name: str) -> Dict[str, Any]:
    logger.info(f"Tool called: fetch_client_website | Client: {client_name}")
    return handle_fetch_client_website(client_name=client_name)

@mcp_server.tool(
    name="export_client_excel",
    description="Exports enterprise client website intelligence summary and service facts into an Excel (.xlsx) file."
)
async def export_client_excel(client_name: str) -> Dict[str, Any]:
    logger.info(f"Tool called: export_client_excel | Client: {client_name}")
    return handle_export_client_excel(client_name=client_name)

@mcp_server.tool(
    name="list_registered_clients",
    description="Lists registered enterprise client organizations available for website intelligence discovery."
)
async def list_registered_clients() -> Dict[str, Any]:
    logger.info("Tool called: list_registered_clients")
    return handle_list_registered_clients()

def main():
    logger.info("Website MCP Server started")
    try:
        asyncio.run(mcp_server.run_stdio_async())
    except KeyboardInterrupt:
        logger.info("Website MCP Server stopped gracefully")
    except Exception as e:
        logger.error(f"Website MCP Server error: {e}", exc_info=True)

if __name__ == "__main__":
    main()
