# Initialize tools package and ensure all tools are registered in tool_registry
from backend.tools.registry import tool_registry
import backend.tools.knowledge_tool
import backend.tools.incident_tool
import backend.tools.ticket_tool
import backend.tools.data_tools
import backend.tools.analysis_tools
import backend.tools.output_tools
import backend.mcp.website_connector

__all__ = ["tool_registry"]

