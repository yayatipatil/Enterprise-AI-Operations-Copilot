import json
import logging
from typing import Dict, Any, List
from backend.agents.state import AgentState
from backend.llm import get_llm_provider

logger = logging.getLogger(__name__)

MAX_ITERATIONS = 6

SUPERVISOR_PLANNER_INSTRUCTION = """
You are the Chief AI Operations Supervisor.
Your job is to analyze user requests and dynamically select ONLY the specialized agents needed to fulfill the request.

Available Specialist Agents:
1. RetrievalAgent: Searches ChromaDB vector store for enterprise policies, onboarding guides, architecture docs, or SOPs.
2. DataAnalysisAgent: Queries SQLite database and performs deterministic Pandas calculations on incidents, tickets, cloud costs, or resources.
3. FinOpsAgent: Analyzes cloud cost data, identifies waste/unused resources, and formulates cost optimization recommendations.
4. ReportAgent: Combines specialist agent outputs and generates a PDF/Word/Excel report file. Include ONLY if user explicitly requests a report, PDF, Word, Excel, or formal export.
5. MCPAgent: Accesses live Document Repository, Client Websites & GitHub Developer Ecosystems via Model Context Protocol (MCP) tools: fetch_client_website(), export_client_data_to_excel(), list_documents(), read_document(), compare_documents(), analyze_client_github(), compare_clients_github(). Select when user requests client website analysis, client Excel exports, document listing, live document reading, document version comparisons, or GitHub developer ecosystem analysis/comparisons.

Rules:
- Select ONLY agents directly necessary. DO NOT call unnecessary agents.
  * For onboarding/policy queries: Select ONLY RetrievalAgent.
  * For client website analysis, client website Excel exports, GitHub developer ecosystem audits/comparisons, document discovery, reading specific file versions, or comparing document versions: Select MCPAgent.
  * For incident/ticket metrics: Select ONLY DataAnalysisAgent (and RetrievalAgent if policy guidelines are also asked).
  * For cloud cost optimization: Select DataAnalysisAgent and FinOpsAgent (and RetrievalAgent if architecture docs are mentioned).
  * Include ReportAgent ONLY if the request asks for a report, PDF, Word, or Excel document.

Respond ONLY with a valid JSON object matching this schema:
{
  "objective": "High-level request objective",
  "required_agents": ["RetrievalAgent", "DataAnalysisAgent", "FinOpsAgent", "ReportAgent", "MCPAgent"],
  "plan_steps": ["Step 1 explanation", "Step 2 explanation"],
  "requires_report": true_or_false
}
"""

def supervisor_planner_node(state: AgentState) -> Dict[str, Any]:
    """
    Supervisor Planner Node: Analyzes requirements and drafts a dynamic multi-agent execution plan.
    """
    logger.info("Supervisor: Analyzing request and drafting specialist plan...")
    user_request = state["user_request"]
    logs = state.get("logs", [])
    
    logs.append({
        "message": "Supervisor Coordinator active. Dynamic team planning in progress...",
        "level": "info"
    })

    user_prompt = f"Determine required specialist agents for request:\n'{user_request}'"

    try:
        provider = get_llm_provider()
        plan_dict = provider.generate_json(user_prompt, system_instruction=SUPERVISOR_PLANNER_INSTRUCTION, temperature=0.1)

        if not isinstance(plan_dict, dict) or "required_agents" not in plan_dict:
            # Fallback if structure isn't dict
            plan_dict = {
                "objective": user_request,
                "required_agents": ["DataAnalysisAgent", "FinOpsAgent"],
                "plan_steps": ["Analyze database records", "Review cost efficiency"],
                "requires_report": False
            }

        req_agents = plan_dict.get("required_agents", [])
        # Sanitize agent names
        valid_agent_names = ["RetrievalAgent", "DataAnalysisAgent", "FinOpsAgent", "ReportAgent", "MCPAgent"]
        selected_agents = [a for a in req_agents if a in valid_agent_names]
        if not selected_agents:
            selected_agents = ["RetrievalAgent"]

        logs.append({
            "message": f"Supervisor selected {len(selected_agents)} agents: {', '.join(selected_agents)}",
            "level": "success"
        })

        steps = plan_dict.get("plan_steps", [f"Execute {a}" for a in selected_agents])
        supervisor_plan = [{"step": idx+1, "agent": a, "description": steps[idx] if idx < len(steps) else f"Run {a}"} for idx, a in enumerate(selected_agents)]

        return {
            "supervisor_plan": supervisor_plan,
            "selected_agents": selected_agents,
            "completed_agents": [],
            "status": "running",
            "logs": logs,
            "visited_nodes": state.get("visited_nodes", []) + ["SupervisorPlanner"]
        }

    except Exception as e:
        logger.error(f"Supervisor Planner failed: {e}", exc_info=True)
        fallback_agents = ["RetrievalAgent", "DataAnalysisAgent"]
        logs.append({"message": f"Supervisor Planner fallback: {str(e)}", "level": "warning"})
        return {
            "supervisor_plan": [{"step": 1, "agent": "RetrievalAgent"}, {"step": 2, "agent": "DataAnalysisAgent"}],
            "selected_agents": fallback_agents,
            "completed_agents": [],
            "status": "running",
            "logs": logs,
            "visited_nodes": state.get("visited_nodes", []) + ["SupervisorPlanner"]
        }

def supervisor_evaluator_router(state: AgentState) -> str:
    """
    Supervisor Conditional Router: Evaluates state and determines the next specialist node to execute.
    Enforces loop protection and iteration boundaries.
    """
    selected = state.get("selected_agents", [])
    completed = state.get("completed_agents", [])
    iterations = state.get("iterations", 0)
    max_iterations = state.get("max_iterations", MAX_ITERATIONS)

    if iterations >= max_iterations:
        logger.warning(f"Supervisor: Iteration safety limit ({max_iterations}) reached. Routing to Synthesizer.")
        return "SupervisorSynthesize"

    # Find the next agent in selected_agents that has not yet completed
    for agent in selected:
        if agent not in completed:
            return agent

    return "SupervisorSynthesize"

SUPERVISOR_SYNTHESIS_INSTRUCTION = """
You are the Chief AI Operations Director.
Your job is to formulate a clear, authoritative, highly structured operational synthesis based on outputs from specialist agents.

Response Structure Rules:
1. Base your answer STRICTLY on facts gathered from agent outputs (database metrics, ChromaDB docs, FinOps findings).
2. Distinguish:
   - **FACTS**: Directly backed by database records or document passages.
   - **INFERENCES**: Analytical insights derived from metrics.
   - **RECOMMENDATIONS**: Suggested optimization actions.
3. For knowledge/SOP questions: Include explicit source citations in brackets, e.g. [NovaTech_SOP_IT_Incident_Management.pdf, Page 1].
4. For generated report files: Confirm filename and path.
"""

def supervisor_synthesizer_node(state: AgentState) -> Dict[str, Any]:
    """
    Supervisor Synthesizer Node: Consolidates outputs from specialist agents into a final grounded response.
    """
    logger.info("Supervisor Synthesizer: Compiling multi-agent response...")
    logs = state.get("logs", [])
    logs.append({
        "message": "Supervisor Synthesizer active. Reviewing team findings & compiling grounded response...",
        "level": "info"
    })

    user_request = state["user_request"]
    agent_outputs = state.get("agent_outputs", {})
    sources = state.get("sources", [])
    metrics = state.get("metrics", {})
    findings = state.get("findings", [])
    recommendations = state.get("recommendations", [])
    generated_files = state.get("generated_files", [])
    errors = state.get("errors", [])

    prompt = f"""
    User Operational Request: '{user_request}'

    Specialist Agent Outputs:
    {json.dumps(agent_outputs, default=str, indent=2)}

    Aggregated Metrics:
    {json.dumps(metrics, indent=2)}

    Findings Gathered:
    {json.dumps(findings, indent=2)}

    Recommendations:
    {json.dumps(recommendations, indent=2)}

    Document Citations & Sources:
    {json.dumps(sources, indent=2)}

    Generated Files:
    {json.dumps(generated_files, indent=2)}

    Errors Logged (if any):
    {json.dumps(errors, indent=2)}

    Formulate a comprehensive natural-language response.
    """

    try:
        provider = get_llm_provider()
        final_answer = provider.generate(prompt, system_instruction=SUPERVISOR_SYNTHESIS_INSTRUCTION, temperature=0.2)
        logs.append({"message": "Multi-agent response synthesized successfully.", "level": "success"})
        status = "completed" if not errors or len(agent_outputs) > 0 else "failed"
    except Exception as e:
        logger.error(f"Supervisor Synthesis failed: {e}", exc_info=True)
        final_answer = f"Multi-Agent execution completed. Key findings: {'; '.join(findings[:3])}."
        logs.append({"message": f"Synthesis model error: {str(e)}", "level": "error"})
        status = "completed" if len(agent_outputs) > 0 else "failed"

    return {
        "final_answer": final_answer,
        "status": status,
        "logs": logs,
        "visited_nodes": state.get("visited_nodes", []) + ["SupervisorSynthesize"]
    }
