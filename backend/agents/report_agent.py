import logging
import uuid
from pathlib import Path
from typing import Dict, Any
from backend.config import settings
from backend.agents.state import AgentState
from backend.tools.output_tools import generate_pdf_report
from backend.llm import get_llm_provider

logger = logging.getLogger(__name__)

def report_agent_node(state: AgentState) -> Dict[str, Any]:
    """
    Report Agent: Combines outputs from other specialized agents, generates executive summary text,
    and compiles a local PDF/DOCX/XLSX report file.
    """
    logger.info("Report Agent: Consolidating specialist outputs into executive report...")
    logs = state.get("logs", [])
    agent_outputs = state.get("agent_outputs", {})
    generated_files = state.get("generated_files", [])
    
    logs.append({
        "message": "Report Agent active. Compiling executive summary report...",
        "level": "info"
    })

    metrics = state.get("metrics", {})
    policies = state.get("grounding_policies", [])
    incidents = state.get("incidents", [])
    recommendations = state.get("recommendations", [])

    report_filename = f"MultiAgent_Executive_Report_{uuid.uuid4().hex[:8]}.pdf"
    report_path_obj = settings.REPORTS_DIR / report_filename

    report_data = {
        "title": "Multi-Agent Executive Operational Report",
        "stats": metrics,
        "findings": "\n\n".join(state.get("findings", [])),
        "recommendations": recommendations,
        "incidents": incidents,
        "policies": policies
    }

    try:
        pdf_res = generate_pdf_report(
            title="Multi-Agent Executive Operational Report",
            stats=metrics,
            findings="\n".join(state.get("findings", [])[:5]),
            recommendations=recommendations[:5],
            incidents=incidents[:10] if incidents else None,
            policies=policies[:3] if policies else None,
            output_filename=report_filename
        )
        
        rel_path = f"/reports/{report_filename}"
        if pdf_res and isinstance(pdf_res, dict):
            rel_path = pdf_res.get("report_path", rel_path)

        file_entry = {
            "filename": report_filename,
            "report_path": rel_path,
            "format": "pdf"
        }
        generated_files.append(file_entry)

        logs.append({
            "message": f"Report Agent: Compiled PDF report and saved as: {report_filename}.",
            "level": "success"
        })

        output_data = {
            "agent": "report",
            "status": "completed",
            "task_performed": "Executive summary report compilation",
            "generated_files": [file_entry],
            "report_path": rel_path,
            "errors": []
        }
        agent_outputs["report"] = output_data

        return {
            "generated_files": generated_files,
            "report_path": rel_path,
            "agent_outputs": agent_outputs,
            "completed_agents": state.get("completed_agents", []) + ["ReportAgent"],
            "logs": logs,
            "visited_nodes": state.get("visited_nodes", []) + ["ReportAgent"]
        }

    except Exception as e:
        logger.error(f"Report Agent failed: {e}", exc_info=True)
        err_msg = f"Report Agent compilation error: {str(e)}"
        logs.append({"message": err_msg, "level": "error"})

        output_data = {
            "agent": "report",
            "status": "failed",
            "task_performed": "Executive summary report compilation",
            "generated_files": [],
            "report_path": None,
            "errors": [err_msg]
        }
        agent_outputs["report"] = output_data

        return {
            "errors": state.get("errors", []) + [err_msg],
            "agent_outputs": agent_outputs,
            "completed_agents": state.get("completed_agents", []) + ["ReportAgent"],
            "logs": logs,
            "visited_nodes": state.get("visited_nodes", []) + ["ReportAgent"]
        }
