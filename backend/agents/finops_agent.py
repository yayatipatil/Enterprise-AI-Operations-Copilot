import logging
import pandas as pd
from typing import Dict, Any, List
from backend.agents.state import AgentState
from backend.tools.data_tools import get_cloud_costs, get_cloud_resources

logger = logging.getLogger(__name__)

def finops_agent_node(state: AgentState) -> Dict[str, Any]:
    """
    FinOps / Domain Specialist Agent: Analyzes cloud cost efficiency, rightsizing opportunities,
    and identifies high-cost resources. Generates evidence-based recommendations.
    """
    logger.info("FinOps Specialist Agent: Reviewing infrastructure cost optimization...")
    logs = state.get("logs", [])
    agent_outputs = state.get("agent_outputs", {})
    existing_recommendations = state.get("recommendations", [])
    existing_findings = state.get("findings", [])
    
    logs.append({
        "message": "FinOps Specialist active. Analyzing cost efficiency & rightsizing targets...",
        "level": "info"
    })

    costs = state.get("cloud_costs") or get_cloud_costs(days=30)
    resources = state.get("cloud_resources") or get_cloud_resources()

    findings = list(existing_findings)
    recommendations = list(existing_recommendations)

    try:
        df_res = pd.DataFrame(resources) if resources else pd.DataFrame()
        df_costs = pd.DataFrame(costs) if costs else pd.DataFrame()

        waste_sum = 0.0
        idle_assets = []

        if not df_res.empty:
            unused_df = df_res[(df_res["status"] == "unused") | (df_res["utilization"] < 5.0)]
            if not unused_df.empty:
                waste_sum = float(unused_df["monthly_cost"].sum())
                idle_assets = unused_df.to_dict(orient="records")

                for item in idle_assets[:5]:
                    rec_text = f"Terminate/Rightsize unused resource {item.get('resource_id')} ({item.get('service')} {item.get('resource_type')} in {item.get('region')}) saving ${item.get('monthly_cost', 0):.2f}/month."
                    if rec_text not in recommendations:
                        recommendations.append(rec_text)

                findings.append(f"FinOps Audit: Identified {len(unused_df)} underutilized/idle cloud resources costing ${waste_sum:.2f}/month.")
                logs.append({
                    "message": f"FinOps Agent: Identified ${waste_sum:.2f} monthly waste across {len(unused_df)} assets.",
                    "level": "warning"
                })

        if not df_costs.empty and "service" in df_costs.columns and "cost" in df_costs.columns:
            service_sums = df_costs.groupby("service")["cost"].sum().sort_values(ascending=False)
            top_service = service_sums.index[0] if not service_sums.empty else "N/A"
            top_amount = service_sums.iloc[0] if not service_sums.empty else 0.0
            
            top_rec = f"Apply Savings Plans or Reserved Instances to top spending service '{top_service}' (${top_amount:.2f} 30-day spend)."
            if top_rec not in recommendations:
                recommendations.append(top_rec)

        if not recommendations:
            recommendations.append("Maintain current resource sizing; infrastructure shows optimal utilization.")

        output_data = {
            "agent": "finops",
            "status": "completed",
            "task_performed": "Domain cloud cost optimization audit",
            "findings": findings,
            "recommendations": recommendations,
            "metrics": {
                "monthly_waste": round(waste_sum, 2),
                "idle_resource_count": len(idle_assets)
            },
            "errors": []
        }
        agent_outputs["finops"] = output_data

        return {
            "recommendations": recommendations,
            "findings": findings,
            "agent_outputs": agent_outputs,
            "completed_agents": state.get("completed_agents", []) + ["FinOpsAgent"],
            "logs": logs,
            "visited_nodes": state.get("visited_nodes", []) + ["FinOpsAgent"]
        }

    except Exception as e:
        logger.error(f"FinOps Agent failed: {e}", exc_info=True)
        err_msg = f"FinOps Agent error: {str(e)}"
        logs.append({"message": err_msg, "level": "error"})
        
        output_data = {
            "agent": "finops",
            "status": "failed",
            "task_performed": "Domain cost optimization audit",
            "findings": findings,
            "recommendations": recommendations,
            "metrics": {},
            "errors": [err_msg]
        }
        agent_outputs["finops"] = output_data

        return {
            "errors": state.get("errors", []) + [err_msg],
            "agent_outputs": agent_outputs,
            "completed_agents": state.get("completed_agents", []) + ["FinOpsAgent"],
            "logs": logs,
            "visited_nodes": state.get("visited_nodes", []) + ["FinOpsAgent"]
        }
