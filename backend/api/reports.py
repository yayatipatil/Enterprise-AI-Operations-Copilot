import os
import logging
from pathlib import Path
from fastapi import APIRouter, HTTPException, Path as APIPath
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from backend.config import settings
from backend.mcp.client.report_mcp_client import report_mcp_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/reports", tags=["Reports"])

class ConvertReportRequest(BaseModel):
    target_format: str = Field(..., description="Target document format: docx, txt, xlsx, csv, or html")

class ConvertReportResponse(BaseModel):
    status: str
    original_file: str
    converted_file: Optional[str] = None
    target_format: str
    file_path: Optional[str] = None
    download_url: Optional[str] = None
    message: str

@router.get("")
async def list_reports():
    """
    Scans the local reports output folder and lists generated files.
    """
    reports_dir = settings.REPORTS_DIR
    if not reports_dir.exists():
        return []
        
    try:
        report_files = []
        for entry in os.scandir(reports_dir):
            if entry.is_file():
                stat = entry.stat()
                report_files.append({
                    "file_name": entry.name,
                    "size_bytes": stat.st_size,
                    "created_at": stat.st_mtime
                })
                
        # Sort by creation date descending
        report_files.sort(key=lambda x: x["created_at"], reverse=True)
        return report_files
    except Exception as e:
        logger.error(f"Error listing reports: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to scan reports directory: {str(e)}")

@router.get("/mcp/tools")
async def get_report_mcp_tools():
    """
    MCP Inspection Endpoint: Discovers and returns available MCP tools exposed by the Report Conversion MCP Server.
    """
    try:
        tools = await report_mcp_client.list_tools()
        return {
            "mcp_server": "ReportConversionMCPServer",
            "transport": "stdio",
            "tools": tools
        }
    except Exception as e:
        logger.error(f"Error discovering MCP tools: {e}", exc_info=True)
        raise HTTPException(status_code=503, detail="Conversion service is currently unavailable. Please try again.")

@router.post("/{filename}/convert", response_model=ConvertReportResponse)
async def convert_report_api(
    request: ConvertReportRequest,
    filename: str = APIPath(..., description="Target PDF report filename")
):
    """
    Phase 4 Bridge Endpoint: Takes an existing PDF report from Reports Archive and converts it
    into another format (DOCX, TXT, XLSX, CSV, HTML) via standard MCP Client -> MCP Server tool execution.
    """
    # Sanitize and extract basename to prevent directory traversal
    safe_filename = Path(filename).name
    if not safe_filename or not safe_filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF report files can be converted.")

    reports_dir = settings.REPORTS_DIR.resolve()
    target_file = (reports_dir / safe_filename).resolve()

    # Safety containment check
    try:
        target_file.relative_to(reports_dir)
    except ValueError:
        raise HTTPException(status_code=403, detail="Unauthorized report access.")

    if not target_file.exists():
        raise HTTPException(status_code=404, detail="The selected report could not be found.")

    target_fmt = request.target_format.lower().strip().lstrip(".")
    allowed = {"docx", "txt", "xlsx", "csv", "html"}
    if target_fmt not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"This output format '{request.target_format}' is not supported. Supported: DOCX, TXT, XLSX, CSV, HTML."
        )

    # Invoke conversion via MCP Client -> MCP Server protocol call
    mcp_result = await report_mcp_client.convert_report(
        report_path=safe_filename,
        target_format=target_fmt
    )

    if mcp_result.get("status") == "error":
        error_type = mcp_result.get("error_type", "")
        message = mcp_result.get("message", "Conversion failed.")
        
        if error_type == "not_found":
            raise HTTPException(status_code=404, detail=message)
        elif error_type in ["invalid_format", "invalid_source"]:
            raise HTTPException(status_code=400, detail=message)
        elif error_type == "unauthorized_access":
            raise HTTPException(status_code=403, detail=message)
        elif error_type == "mcp_server_unavailable":
            raise HTTPException(status_code=503, detail="Conversion service is currently unavailable. Please try again.")
        else:
            raise HTTPException(status_code=500, detail="The report conversion failed. Please try again.")

    converted_file_name = mcp_result.get("converted_file") or f"{Path(safe_filename).stem}.{target_fmt}"
    
    return {
        "status": "success",
        "original_file": safe_filename,
        "converted_file": converted_file_name,
        "target_format": target_fmt,
        "file_path": mcp_result.get("file_path", str(reports_dir / converted_file_name)),
        "download_url": f"/reports/{converted_file_name}",
        "message": mcp_result.get("message", f"Successfully converted {safe_filename} to {target_fmt.upper()}.")
    }
