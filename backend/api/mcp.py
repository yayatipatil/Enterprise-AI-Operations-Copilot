import json
import logging
import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.database.models import AgentRun, AuditLog, Client, ClientGithub
from backend.agents.mcp_agent import execute_mcp_workflow
from backend.mcp.document_server import mcp_document_server
from backend.mcp.client.website_mcp_client import website_mcp_client
from backend.mcp.client.github_mcp_client import github_mcp_client
from backend.mcp.client.report_mcp_client import report_mcp_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/mcp", tags=["MCP Operations"])

class GithubAnalyzeRequest(BaseModel):
    client_name: str = Field(..., description="Name or handle of enterprise client organization")
    top_n: Optional[int] = Field(10, description="Number of top repositories to analyze")

class GithubCompareRequest(BaseModel):
    client_names: List[str] = Field(..., description="List of client names or handles to compare")
    top_n: Optional[int] = Field(10, description="Number of top repositories per client to analyze")

class GithubExportRequest(BaseModel):
    client_name: Optional[str] = Field(None, description="Primary client name")
    analysis_data: Dict[str, Any] = Field(..., description="Analysis dictionary or comparison result")
    format_type: Optional[str] = Field("pdf", description="pdf, xlsx, docx, csv, or md")

class MCPExecuteRequest(BaseModel):
    message: Optional[str] = Field(None, description="User query or document operation request")
    user_request: Optional[str] = Field(None, description="Alternative key for user request instruction")

class MCPExecuteResponse(BaseModel):
    run_id: str
    selected_tool: str
    documents: List[Dict[str, Any]]
    answer: str
    sources: List[Dict[str, Any]]
    status: Optional[str] = "completed"
    logs: Optional[List[Dict[str, Any]]] = []

class ClientWebsiteRequest(BaseModel):
    client_name: str = Field(..., description="Name of registered enterprise client")

class ClientWebsiteResponse(BaseModel):
    client_name: str
    website: Optional[str] = ""
    summary: str
    services: List[str] = []
    source: Optional[str] = ""

class ExportExcelRequest(BaseModel):
    client_name: str = Field(..., description="Name of registered enterprise client")

class ExportExcelResponse(BaseModel):
    status: str
    file_name: str
    download_path: str
    rows_exported: int

@router.post("/execute", response_model=MCPExecuteResponse)
async def execute_mcp(request: MCPExecuteRequest, db: Session = Depends(get_db)):
    """
    Executes Model Context Protocol (MCP) Operations (Documents & Client Website Connector).
    """
    query_text = request.message or request.user_request
    if not query_text or not query_text.strip():
        raise HTTPException(status_code=400, detail="Missing user request instruction for MCP execution.")

    run_id = f"mcp_run_{uuid.uuid4().hex[:12]}"
    start_time = datetime.utcnow()

    try:
        result = execute_mcp_workflow(message=query_text, run_id=run_id)
        end_time = datetime.utcnow()

        db_run = AgentRun(
            run_id=run_id,
            user_request=query_text,
            agent_type="mcp",
            status=result.get("status", "completed"),
            plan=json.dumps([{"step": 1, "tool": result.get("selected_tool")}]),
            logs=json.dumps(result.get("logs", [])),
            results=json.dumps({
                "selected_tool": result.get("selected_tool"),
                "documents": result.get("documents", []),
                "sources": result.get("sources", [])
            }, default=str),
            final_answer=result.get("answer", ""),
            created_at=start_time,
            completed_at=end_time
        )
        db.add(db_run)

        audit_log = AuditLog(
            action="mcp_execute",
            actor="local_user",
            details=json.dumps({
                "run_id": run_id,
                "user_request": query_text,
                "selected_tool": result.get("selected_tool"),
                "documents_count": len(result.get("documents", [])),
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat()
            })
        )
        db.add(audit_log)
        db.commit()

        return {
            "run_id": run_id,
            "selected_tool": result["selected_tool"],
            "documents": result["documents"],
            "answer": result["answer"],
            "sources": result["sources"],
            "status": result.get("status", "completed"),
            "logs": result.get("logs", [])
        }

    except Exception as e:
        logger.error(f"Error executing MCP workflow: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(status_code=500, detail=f"MCP workflow execution failed: {str(e)}")

@router.post("/client-website", response_model=ClientWebsiteResponse)
async def get_client_website_api(request: ClientWebsiteRequest):
    """
    Phase 4 Endpoint: Retrieves website info via Website MCP Client -> Website MCP Server tool call.
    """
    if not request.client_name or not request.client_name.strip():
        raise HTTPException(status_code=400, detail="Client name parameter is required.")

    res = await website_mcp_client.fetch_client_website(client_name=request.client_name)
    if not res.get("found"):
        raise HTTPException(
            status_code=404, 
            detail=res.get("error", f"Client '{request.client_name}' not found.")
        )

    services = res.get("services", [])
    if isinstance(services, str):
        services = [services]

    return {
        "client_name": res.get("client_name", request.client_name),
        "website": res.get("website", ""),
        "summary": res.get("summary", res.get("company_overview", "")),
        "services": services,
        "source": res.get("source", res.get("website", ""))
    }

@router.post("/export-client-excel", response_model=ExportExcelResponse)
async def export_client_excel_api(request: ExportExcelRequest):
    """
    Phase 4 Endpoint: Exports website data to Excel via Website MCP Client -> Website MCP Server tool call.
    """
    if not request.client_name or not request.client_name.strip():
        raise HTTPException(status_code=400, detail="Client name parameter is required.")

    excel_res = await website_mcp_client.export_client_excel(client_name=request.client_name)
    if excel_res.get("status") != "success":
        raise HTTPException(status_code=500, detail=excel_res.get("error", "Excel export failed via Website MCP Server."))

    return {
        "status": "success",
        "file_name": excel_res["file_name"],
        "download_path": excel_res["download_path"],
        "rows_exported": excel_res.get("rows_exported", 8)
    }

@router.get("/clients")
async def list_registered_clients(db: Session = Depends(get_db)):
    """
    Phase 4 Endpoint: Returns list of registered enterprise clients via Website MCP Client.
    """
    try:
        res = await website_mcp_client.list_clients()
        clients = res.get("clients", [])
        if clients:
            return {"clients": clients}
    except Exception as e:
        logger.error(f"Error fetching registered clients via Website MCP Client: {e}")

    try:
        db_clients = db.query(Client).all()
        result = [
            {"id": c.id, "client_name": c.client_name, "website_url": c.website_url, "industry": c.industry, "status": c.status}
            for c in db_clients
        ]
        if result:
            return {"clients": result}
    except Exception:
        pass

    from backend.mcp.servers.website_connector.services.website_service import DEFAULT_CLIENTS
    return {"clients": [
        {"id": idx + 1, "client_name": v["client_name"], "website_url": v["website_url"], "industry": v["industry"], "status": "Active"}
        for idx, v in enumerate(DEFAULT_CLIENTS.values())
    ]}

@router.get("/tools")
async def list_mcp_tools():
    """
    Returns combined tool schemas from Website, GitHub, and Document MCP Servers via MCP Tool Discovery.
    """
    discovered_tools = []
    try:
        w_tools = await website_mcp_client.list_tools()
        discovered_tools.extend(w_tools)
    except Exception as e:
        logger.warning(f"Could not discover Website MCP tools: {e}")

    try:
        g_tools = await github_mcp_client.list_tools()
        discovered_tools.extend(g_tools)
    except Exception as e:
        logger.warning(f"Could not discover GitHub MCP tools: {e}")

    try:
        r_tools = await report_mcp_client.list_tools()
        discovered_tools.extend(r_tools)
    except Exception as e:
        logger.warning(f"Could not discover Report MCP tools: {e}")

    if not discovered_tools:
        discovered_tools = mcp_document_server.get_tool_definitions()

    return {"tools": discovered_tools}

@router.get("/github/clients")
async def list_github_clients_api(db: Session = Depends(get_db)):
    """
    Phase 4 Endpoint: Returns list of registered enterprise GitHub clients via GitHub MCP Client.
    """
    try:
        res = await github_mcp_client.list_clients()
        clients = res.get("clients", [])
        if clients:
            return {"clients": clients}
    except Exception as e:
        logger.error(f"Error fetching registered GitHub clients via GitHub MCP Client: {e}")

    try:
        db_clients = db.query(ClientGithub).all()
        result = [
            {"id": c.id, "client_name": c.client_name, "github_organization": c.github_organization, "company_website": c.company_website, "industry": c.industry, "status": c.status}
            for c in db_clients
        ]
        if result:
            return {"clients": result}
    except Exception:
        pass

    from backend.mcp.servers.github_analyzer.services.github_service import DEFAULT_GITHUB_CLIENTS
    return {"clients": [
        {"id": idx + 1, "client_name": v["client_name"], "github_organization": v["github_organization"], "company_website": v["company_website"], "industry": v["industry"], "status": "Active"}
        for idx, v in enumerate(DEFAULT_GITHUB_CLIENTS.values())
    ]}

@router.post("/github/analyze")
async def analyze_github_api(request: GithubAnalyzeRequest):
    """
    Phase 4 Endpoint: Analyzes an enterprise client GitHub org via GitHub MCP Client -> GitHub MCP Server tool call.
    """
    if not request.client_name or not request.client_name.strip():
        raise HTTPException(status_code=400, detail="Client name parameter is required.")

    res = await github_mcp_client.analyze_github(client_name=request.client_name, top_n=request.top_n or 10)
    if res.get("status") != "success":
        raise HTTPException(status_code=404, detail=res.get("error", f"Client '{request.client_name}' GitHub analysis failed."))

    return res

@router.post("/github/compare")
async def compare_github_api(request: GithubCompareRequest):
    """
    Phase 4 Endpoint: Compares multiple client GitHub orgs via GitHub MCP Client -> GitHub MCP Server tool call.
    """
    if not request.client_names or len(request.client_names) == 0:
        raise HTTPException(status_code=400, detail="At least one client name is required for comparison.")

    res = await github_mcp_client.compare_github(client_names=request.client_names, top_n=request.top_n or 10)
    if res.get("status") != "success":
        raise HTTPException(status_code=500, detail=res.get("error", "Multi-client GitHub comparison failed via GitHub MCP Server."))

    return res

@router.post("/github/export")
async def export_github_report_api(request: GithubExportRequest):
    """
    Phase 4 Endpoint: Exports GitHub report via GitHub MCP Client -> GitHub MCP Server tool call.
    """
    res = await github_mcp_client.export_report(
        client_name=request.client_name,
        analysis_data=request.analysis_data,
        format_type=request.format_type or "pdf"
    )
    if res.get("status") != "success":
        raise HTTPException(status_code=500, detail=res.get("error", "Failed to export report file via GitHub MCP Server."))

    return res
