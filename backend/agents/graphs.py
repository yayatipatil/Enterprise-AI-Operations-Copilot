import json
import logging
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List
from langgraph.graph import StateGraph, END

from backend.config import settings
from backend.agents.state import AgentState
from backend.agents.planner import planner_node
from backend.tools.incident_tool import get_incidents
from backend.tools.knowledge_tool import search_knowledge_base
from backend.tools.analytics_tool import analyze_incidents
from backend.tools.report_tool import generate_pdf_report
from backend.agents.ops_agent import ops_agent_graph
from backend.llm import get_llm_provider

# Import Multi-Agent Nodes
from backend.agents.retrieval_agent import retrieval_agent_node
from backend.agents.data_analysis_agent import data_analysis_agent_node
from backend.agents.finops_agent import finops_agent_node
from backend.agents.report_agent import report_agent_node
from backend.agents.supervisor import (
    supervisor_planner_node,
    supervisor_evaluator_router,
    supervisor_synthesizer_node
)

logger = logging.getLogger(__name__)

# --- PHASE 2 LEGACY EXECUTOR ---

def execute_tools_node(state: AgentState) -> Dict[str, Any]:
    """
    Legacy execute tools node.
    """
    logger.info("Execution: Running tools node...")
    logs = state.get("logs", [])
    logs.append({"message": "Execution node active. Fetching database records...", "level": "info"})
    
    try:
        incidents = get_incidents(days=7)
        logs.append({"message": f"Retrieved {len(incidents)} incidents from SQLite database.", "level": "tool"})
    except Exception as e:
        logger.error(f"Failed to fetch incidents: {e}")
        incidents = []
        logs.append({"message": f"Error fetching incidents: {str(e)}", "level": "error"})
        
    try:
        stats = analyze_incidents(incidents)
        logs.append({"message": f"Pandas aggregated statistics: Count={stats['total_count']}.", "level": "success"})
    except Exception as e:
        logger.error(f"Pandas analysis failed: {e}")
        stats = {}
        logs.append({"message": f"Pandas calculation failed: {str(e)}", "level": "error"})

    policies = search_knowledge_base("SOP IT Incident Management", department="Operations")
    
    summary_prompt = f"""
    You are the IT Operations Director. Create an executive summary:
    Stats: {stats}
    Policies: {json.dumps(policies)}
    """
    try:
        provider = get_llm_provider()
        final_answer = provider.generate(summary_prompt, temperature=0.2)
    except Exception as e:
        final_answer = "Could not generate AI summary."

    report_filename = f"Incident_Summary_{uuid.uuid4().hex[:8]}.pdf"
    report_path = settings.REPORTS_DIR / report_filename
    
    try:
        generate_pdf_report({"stats": stats, "policies": policies, "incidents": incidents}, report_path)
    except Exception:
        report_filename = ""
        
    return {
        "incidents": incidents,
        "analytics_results": stats,
        "grounding_policies": policies,
        "report_path": report_filename,
        "final_answer": final_answer,
        "logs": logs,
        "status": "completed",
        "visited_nodes": state.get("visited_nodes", []) + ["Execution"]
    }

# --- COMPILE GRAPH WORKFLOWS ---

# 1. Legacy Incident Graph Builder
incident_builder = StateGraph(AgentState)
incident_builder.add_node("Planner", planner_node)
incident_builder.add_node("Execution", execute_tools_node)
incident_builder.set_entry_point("Planner")
incident_builder.add_edge("Planner", "Execution")
incident_builder.add_edge("Execution", END)
incident_graph = incident_builder.compile()

# 2. Dynamic Phase 3 Multi-Agent Graph Builder
multi_builder = StateGraph(AgentState)
multi_builder.add_node("SupervisorPlanner", supervisor_planner_node)
multi_builder.add_node("RetrievalAgent", retrieval_agent_node)
multi_builder.add_node("DataAnalysisAgent", data_analysis_agent_node)
multi_builder.add_node("FinOpsAgent", finops_agent_node)
multi_builder.add_node("ReportAgent", report_agent_node)
multi_builder.add_node("SupervisorSynthesize", supervisor_synthesizer_node)

multi_builder.set_entry_point("SupervisorPlanner")

def supervisor_eval_bridge(state: AgentState) -> str:
    return supervisor_evaluator_router(state)

router_dict = {
    "RetrievalAgent": "RetrievalAgent",
    "DataAnalysisAgent": "DataAnalysisAgent",
    "FinOpsAgent": "FinOpsAgent",
    "ReportAgent": "ReportAgent",
    "SupervisorSynthesize": "SupervisorSynthesize"
}

# Dynamic conditional routing from Supervisor Planner
multi_builder.add_conditional_edges("SupervisorPlanner", supervisor_eval_bridge, router_dict)

# Dynamic conditional routing from Specialist Agent Nodes back to Supervisor Evaluator
for agent_name in ["RetrievalAgent", "DataAnalysisAgent", "FinOpsAgent", "ReportAgent"]:
    multi_builder.add_conditional_edges(agent_name, supervisor_eval_bridge, router_dict)

multi_builder.add_edge("SupervisorSynthesize", END)

multi_agent_graph = multi_builder.compile()
