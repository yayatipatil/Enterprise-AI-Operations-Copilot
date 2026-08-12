import logging
from typing import Dict, Any, List, Optional
from backend.mcp.servers.github_analyzer.services.github_service import (
    analyze_client_github_service,
    compare_clients_github_service,
    export_github_report_service,
    list_github_clients_service
)

logger = logging.getLogger("mcp_server.github.tools")

def handle_analyze_client_github(client_name: str, top_n: int = 10) -> Dict[str, Any]:
    logger.info(f"Tool analyze_client_github called with client_name='{client_name}', top_n={top_n}")
    if not client_name or not isinstance(client_name, str):
        return {"status": "error", "error": "Client name parameter is required."}
    return analyze_client_github_service(client_name=client_name, top_n=top_n or 10)

def handle_compare_clients_github(client_names: List[str], top_n: int = 10) -> Dict[str, Any]:
    logger.info(f"Tool compare_clients_github called with client_names={client_names}")
    if not client_names or not isinstance(client_names, list) or len(client_names) == 0:
        return {"status": "error", "error": "List of client names is required for comparison."}
    return compare_clients_github_service(client_names=client_names, top_n=top_n or 10)

def handle_export_github_report(client_name: Optional[str], analysis_data: Dict[str, Any], format_type: str = "pdf") -> Dict[str, Any]:
    logger.info(f"Tool export_github_report called with format_type='{format_type}'")
    if not analysis_data or not isinstance(analysis_data, dict):
        return {"status": "error", "error": "Analysis data dictionary is required."}
    return export_github_report_service(client_name=client_name, analysis_data=analysis_data, format_type=format_type or "pdf")

def handle_list_github_clients() -> Dict[str, Any]:
    logger.info("Tool list_github_clients called")
    clients = list_github_clients_service()
    return {"clients": clients}
