import logging
from typing import Dict, Any, Optional
from backend.mcp.servers.website_connector.services.website_service import (
    fetch_client_website_service,
    export_client_excel_service,
    list_registered_clients_service
)

logger = logging.getLogger("mcp_server.website.tools")

def handle_fetch_client_website(client_name: str) -> Dict[str, Any]:
    logger.info(f"Tool fetch_client_website called with client_name='{client_name}'")
    if not client_name or not isinstance(client_name, str):
        return {
            "found": False,
            "error": "Client name parameter is required."
        }
    return fetch_client_website_service(client_name=client_name)

def handle_export_client_excel(client_name: str) -> Dict[str, Any]:
    logger.info(f"Tool export_client_excel called with client_name='{client_name}'")
    if not client_name or not isinstance(client_name, str):
        return {
            "status": "error",
            "error": "Client name parameter is required."
        }
    return export_client_excel_service(client_name=client_name)

def handle_list_registered_clients() -> Dict[str, Any]:
    logger.info("Tool list_registered_clients called")
    clients = list_registered_clients_service()
    return {"clients": clients}
