import os
import logging
from pathlib import Path
from typing import Dict, Any
from backend.config import settings
from backend.mcp.servers.report_conversion.services.cloudconvert_service import CloudConvertService

logger = logging.getLogger("mcp_server.tools.conversion")

ALLOWED_FORMATS = {"docx", "txt", "xlsx", "csv", "html"}

def handle_convert_report_format(report_path: str, target_format: str) -> Dict[str, Any]:
    """
    MCP Tool Handler: convert_report_format
    Converts a PDF report into docx, txt, xlsx, csv, or html.
    """
    logger.info(f"Tool convert_report_format called with report_path='{report_path}', target_format='{target_format}'")

    if not target_format or not isinstance(target_format, str):
        return {
            "status": "error",
            "error_type": "invalid_format",
            "message": "This output format is not supported."
        }

    fmt = target_format.lower().strip().lstrip(".")
    if fmt not in ALLOWED_FORMATS:
        return {
            "status": "error",
            "error_type": "invalid_format",
            "message": f"This output format '{target_format}' is not supported. Allowed formats: {', '.join(sorted(ALLOWED_FORMATS))}"
        }

    reports_dir = settings.REPORTS_DIR.resolve()
    
    # Resolve input path safely
    input_file = Path(report_path)
    if not input_file.is_absolute():
        input_file = (reports_dir / report_path).resolve()
    else:
        input_file = input_file.resolve()

    # Security check: Enforce path containment within REPORTS_DIR
    try:
        input_file.relative_to(reports_dir)
    except ValueError:
        logger.warning(f"Unauthorized path access attempt: {report_path}")
        return {
            "status": "error",
            "error_type": "unauthorized_access",
            "message": "Unauthorized report access. Report path outside approved directory."
        }

    if not input_file.exists() or not input_file.is_file():
        logger.warning(f"Report not found at path: {input_file}")
        return {
            "status": "error",
            "error_type": "not_found",
            "message": "The selected report could not be found."
        }

    if input_file.suffix.lower() != ".pdf":
        return {
            "status": "error",
            "error_type": "invalid_source",
            "message": "Only PDF report conversion is supported."
        }

    # Generate output file name and path
    output_filename = f"{input_file.stem}.{fmt}"
    output_path = (reports_dir / output_filename).resolve()

    # Execute conversion using CloudConvert service
    service = CloudConvertService()
    try:
        result = service.convert_document(
            input_pdf_path=str(input_file),
            output_path=str(output_path),
            target_format=fmt
        )
        logger.info(f"Report conversion completed: {output_filename}")
        return result
    except Exception as e:
        logger.error(f"Conversion failed for {input_file.name}: {e}", exc_info=True)
        return {
            "status": "error",
            "error_type": "conversion_failure",
            "original_file": input_file.name,
            "target_format": fmt,
            "message": "The report conversion failed. Please try again."
        }
