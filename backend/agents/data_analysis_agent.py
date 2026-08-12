import logging
import pandas as pd
from typing import Dict, Any, List
from backend.agents.state import AgentState
from backend.tools.incident_tool import get_incidents
from backend.tools.ticket_tool import get_tickets
from backend.tools.data_tools import get_cloud_costs, get_cloud_resources
from backend.tools.analysis_tools import analyze_incidents, analyze_tickets, compare_periods

logger = logging.getLogger(__name__)

def data_analysis_agent_node(state: AgentState) -> Dict[str, Any]:
    """
    Data Analysis Agent: Performs deterministic query aggregation & statistical calculations
    on database tables (incidents, tickets, cloud costs, resources) using Python and Pandas.
    """
    logger.info("Data Analysis Agent: Executing deterministic analytics...")
    user_request = state["user_request"].lower()
    logs = state.get("logs", [])
    agent_outputs = state.get("agent_outputs", {})
    existing_metrics = state.get("metrics", {})
    existing_findings = state.get("findings", [])
    
    logs.append({
        "message": "Data Analysis Agent active. Executing SQLite queries & Pandas statistical analysis...",
        "level": "info"
    })

    metrics = dict(existing_metrics)
    findings = list(existing_findings)

    incidents_list = state.get("incidents")
    tickets_list = state.get("tickets")
    costs_list = state.get("cloud_costs")
    resources_list = state.get("cloud_resources")

    try:
        # Determine dataset type needed from user request or fetch general overview
        if "ticket" in user_request or "vpn" in user_request or "access" in user_request:
            tickets_list = tickets_list or get_tickets(days=30)
            ticket_stats = analyze_tickets(tickets_list)
            metrics.update(ticket_stats)
            findings.append(f"Analyzed {ticket_stats.get('total_tickets', 0)} tickets. Top categories: {ticket_stats.get('priority_distribution', {})}")
            logs.append({"message": f"Data Analyst: Analyzed {ticket_stats.get('total_tickets', 0)} tickets.", "level": "tool"})

        if "incident" in user_request or "p1" in user_request or "outage" in user_request or not tickets_list:
            incidents_list = incidents_list or get_incidents(days=30)
            inc_stats = analyze_incidents(incidents_list)
            metrics.update(inc_stats)
            findings.append(f"Total incidents: {inc_stats.get('total_count', 0)}, Open: {inc_stats.get('open_count', 0)}, Critical (S1): {inc_stats.get('severity_distribution', {}).get('S1', 0)}, Avg Resolution: {inc_stats.get('avg_resolution_time_hours', 0.0)} hrs.")
            logs.append({"message": f"Data Analyst: Analyzed {inc_stats.get('total_count', 0)} incidents.", "level": "tool"})

        if "cost" in user_request or "cloud" in user_request or "finops" in user_request or "waste" in user_request:
            costs_list = costs_list or get_cloud_costs(days=30)
            resources_list = resources_list or get_cloud_resources()
            
            if costs_list:
                df_costs = pd.DataFrame(costs_list)
                total_cost = float(df_costs["cost"].sum()) if not df_costs.empty and "cost" in df_costs.columns else 0.0
                service_breakdown = df_costs.groupby("service")["cost"].sum().to_dict() if not df_costs.empty and "service" in df_costs.columns else {}
                metrics["total_cloud_cost_30d"] = round(total_cost, 2)
                metrics["service_cost_breakdown"] = {str(k): round(float(v), 2) for k, v in service_breakdown.items()}
                findings.append(f"Total 30-day cloud spend: ${total_cost:.2f}.")

            if resources_list:
                df_res = pd.DataFrame(resources_list)
                if not df_res.empty:
                    unused = df_res[(df_res["status"] == "unused") | (df_res["utilization"] < 5.0)]
                    waste_sum = float(unused["monthly_cost"].sum()) if not unused.empty and "monthly_cost" in unused.columns else 0.0
                    metrics["unused_resource_count"] = len(unused)
                    metrics["monthly_resource_waste"] = round(waste_sum, 2)
                    findings.append(f"Identified {len(unused)} unused/underutilized cloud assets wasting ${waste_sum:.2f}/month.")

        output_data = {
            "agent": "data_analysis",
            "status": "completed",
            "task_performed": "Deterministic database querying and Pandas calculation",
            "metrics": metrics,
            "findings": findings,
            "errors": []
        }
        agent_outputs["data_analysis"] = output_data

        return {
            "incidents": incidents_list,
            "tickets": tickets_list,
            "cloud_costs": costs_list,
            "cloud_resources": resources_list,
            "metrics": metrics,
            "findings": findings,
            "analytics_results": metrics,
            "agent_outputs": agent_outputs,
            "completed_agents": state.get("completed_agents", []) + ["DataAnalysisAgent"],
            "logs": logs,
            "visited_nodes": state.get("visited_nodes", []) + ["DataAnalysisAgent"]
        }

    except Exception as e:
        logger.error(f"Data Analysis Agent failed: {e}", exc_info=True)
        err_msg = f"Data Analysis Agent error: {str(e)}"
        logs.append({"message": err_msg, "level": "error"})
        
        output_data = {
            "agent": "data_analysis",
            "status": "failed",
            "task_performed": "Database query & analytics",
            "metrics": metrics,
            "findings": findings,
            "errors": [err_msg]
        }
        agent_outputs["data_analysis"] = output_data

        return {
            "errors": state.get("errors", []) + [err_msg],
            "agent_outputs": agent_outputs,
            "completed_agents": state.get("completed_agents", []) + ["DataAnalysisAgent"],
            "logs": logs,
            "visited_nodes": state.get("visited_nodes", []) + ["DataAnalysisAgent"]
        }
