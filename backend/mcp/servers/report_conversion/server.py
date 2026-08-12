import sys
import os
import asyncio
import logging
from typing import Dict, Any, List

# Ensure backend package root is on sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from mcp.server.mcpserver import MCPServer
from backend.mcp.servers.report_conversion.tools.conversion_tools import handle_convert_report_format

# Setup MCP Server Logger
logger = logging.getLogger("mcp_server.report_conversion")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] MCP Server: %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)]
)

# Instantiate MCP Server
mcp_server = MCPServer("ReportConversionMCPServer")

logger.info("MCP Server created: ReportConversionMCPServer")

@mcp_server.tool(
    name="convert_report_format",
    description="Converts an existing PDF report into docx, txt, xlsx, csv, or html format."
)
async def convert_report_format(report_path: str, target_format: str) -> Dict[str, Any]:
    """
    Genuine MCP Tool to convert an existing PDF report file into docx, txt, xlsx, csv, or html.
    """
    logger.info(f"Tool called: convert_report_format | Input report: {report_path} | Input format: {target_format}")
    logger.info("Conversion started")
    
    result = handle_convert_report_format(report_path=report_path, target_format=target_format)
    
    if result.get("status") == "success":
        logger.info(f"Conversion completed: {result.get('converted_file')}")
    else:
        logger.error(f"Conversion failed: {result.get('message')}")
        
    return result

def main():
    logger.info("MCP Server started")
    try:
        asyncio.run(mcp_server.run_stdio_async())
    except KeyboardInterrupt:
        logger.info("MCP Server stopped gracefully")
    except Exception as e:
        logger.error(f"MCP Server error: {e}", exc_info=True)

if __name__ == "__main__":
    main()
