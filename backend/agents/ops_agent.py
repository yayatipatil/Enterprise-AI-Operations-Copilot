import json
import logging
from typing import Dict, Any, List, Optional
from langgraph.graph import StateGraph, END

from backend.agents.state import AgentState
from backend.agents.planner import planner_node
from backend.tools import tool_registry
from backend.llm import get_llm_provider

logger = logging.getLogger(__name__)

# Maximum safety limit for tool execution loop iterations
MAX_ITERATIONS = 6

def select_tool_node(state: AgentState) -> Dict[str, Any]:
    """
    Selects the next tool step to execute from the plan.
    """
    plan = state.get("plan", [])
    current_step = state.get("current_step", 0)
    logs = state.get("logs", [])
    
    if current_step >= len(plan):
        logs.append({
            "message": "All planned steps completed. Transitioning to synthesis.",
            "level": "info"
        })
        return {
            "more_work_needed": False,
            "logs": logs,
            "visited_nodes": state.get("visited_nodes", []) + ["SelectTool"]
        }

    step_info = plan[current_step]
    tool_name = step_info.get("tool", "")
    step_desc = step_info.get("description", f"Executing step {current_step+1}")
    
    logs.append({
        "message": f"Step {current_step+1}/{len(plan)}: '{step_desc}' using tool '{tool_name}'",
        "level": "info"
    })

    return {
        "current_tool_call": step_info,
        "selected_tools": state.get("selected_tools", []) + [tool_name],
        "logs": logs,
        "visited_nodes": state.get("visited_nodes", []) + ["SelectTool"]
    }

def execute_tool_node(state: AgentState) -> Dict[str, Any]:
    """
    Executes the currently selected tool and updates agent state and observations.
    """
    step_info = state.get("current_tool_call") or {}
    tool_name = step_info.get("tool", "")
    tool_args = step_info.get("args", {}) or {}
    current_step = state.get("current_step", 0)
    logs = state.get("logs", [])
    tool_results = state.get("tool_results", {})
    tool_calls = state.get("tool_calls", [])
    observations = state.get("observations", [])
    errors = state.get("errors", [])
    sources = state.get("sources", [])
    generated_files = state.get("generated_files", [])
    report_path = state.get("report_path")
    
    # State data caches
    incidents = state.get("incidents")
    tickets = state.get("tickets")
    cloud_costs = state.get("cloud_costs")
    cloud_resources = state.get("cloud_resources")
    grounding_policies = state.get("grounding_policies")
    analytics_results = state.get("analytics_results")

    # Handle unsupported tool request gracefully
    if tool_name == "explain_unsupported" or not tool_registry.get_tool(tool_name):
        msg = f"Requested tool '{tool_name}' is unavailable or unsupported."
        logs.append({"message": msg, "level": "warning"})
        observations.append(msg)
        return {
            "current_step": current_step + 1,
            "iterations": state.get("iterations", 0) + 1,
            "observations": observations,
            "logs": logs,
            "visited_nodes": state.get("visited_nodes", []) + ["ExecuteTool"]
        }

    # Resolve dynamic argument dependencies from state caches if needed
    if tool_name == "analyze_incidents":
        if not isinstance(tool_args.get("incidents"), list):
            tool_args["incidents"] = incidents or tool_results.get("get_incidents") or tool_results.get("query_database") or []
    elif tool_name == "analyze_tickets":
        if not isinstance(tool_args.get("tickets"), list):
            tool_args["tickets"] = tickets or tool_results.get("get_tickets") or []
    elif tool_name in ["calculate_metrics", "identify_recurring_issues", "analyze_trends"]:
        if not isinstance(tool_args.get("records"), list):
            tool_args["records"] = incidents or tickets or cloud_costs or []
    elif tool_name == "compare_periods":
        if not isinstance(tool_args.get("current_data"), list):
            tool_args["current_data"] = incidents or tickets or []
        if not isinstance(tool_args.get("previous_data"), list):
            tool_args["previous_data"] = []
    elif tool_name in ["generate_pdf_report", "generate_docx_report", "generate_excel_report"]:
        if not isinstance(tool_args.get("stats"), dict):
            tool_args["stats"] = analytics_results or tool_results.get("analyze_incidents") or tool_results.get("analyze_tickets") or {}
        if not isinstance(tool_args.get("incidents"), list) and incidents:
            tool_args["incidents"] = incidents
        if not isinstance(tool_args.get("policies"), list) and grounding_policies:
            tool_args["policies"] = grounding_policies

    logger.info(f"Executing tool '{tool_name}' with args {tool_args}...")
    exec_result = tool_registry.execute(tool_name, **tool_args)

    status = exec_result.get("status", "error")
    raw_res = exec_result.get("result")

    # Record tool call audit detail
    tool_calls.append({
        "tool": tool_name,
        "args": {k: str(v)[:100] for k, v in tool_args.items()},
        "status": status,
        "error": exec_result.get("error")
    })

    if status == "success":
        logs.append({
            "message": f"Tool '{tool_name}' executed successfully.",
            "level": "tool"
        })
        tool_results[tool_name] = raw_res
        
        # Cache domain results in state for downstream tool calls & RAG citations
        if tool_name in ["get_incidents"]:
            incidents = raw_res
            observations.append(f"Retrieved {len(incidents)} incident records.")
        elif tool_name in ["get_tickets"]:
            tickets = raw_res
            observations.append(f"Retrieved {len(tickets)} support tickets.")
        elif tool_name in ["get_cloud_costs"]:
            cloud_costs = raw_res
            observations.append(f"Retrieved {len(cloud_costs)} cloud cost entries.")
        elif tool_name in ["get_cloud_resources"]:
            cloud_resources = raw_res
            observations.append(f"Retrieved {len(cloud_resources)} cloud resource items.")
        elif tool_name in ["search_knowledge_base", "search_documents", "search_by_department", "search_by_document_type", "get_document_context"]:
            grounding_policies = raw_res
            if isinstance(raw_res, list):
                sources.extend([{"source": item.get("source", "Doc"), "page": item.get("page", 1), "text": item.get("text", "")} for item in raw_res])
            observations.append(f"Retrieved {len(raw_res) if isinstance(raw_res, list) else 1} knowledge base context matches.")
        elif tool_name in ["analyze_incidents", "analyze_tickets", "calculate_metrics", "compare_periods", "identify_recurring_issues"]:
            analytics_results = raw_res
            observations.append(f"Analytics output: {json.dumps(raw_res)[:200]}...")
        elif tool_name in ["generate_pdf_report", "generate_docx_report", "generate_excel_report", "save_report"]:
            if isinstance(raw_res, dict) and "report_path" in raw_res:
                generated_files.append(raw_res)
                report_path = raw_res.get("report_path")
                observations.append(f"Generated report file saved at '{report_path}'.")

    else:
        err_msg = exec_result.get("error", "Unknown tool error")
        logs.append({
            "message": f"Tool '{tool_name}' failed: {err_msg}",
            "level": "error"
        })
        errors.append(f"Tool '{tool_name}' failed: {err_msg}")
        observations.append(f"Tool '{tool_name}' encountered failure: {err_msg}")

    return {
        "current_step": current_step + 1,
        "iterations": state.get("iterations", 0) + 1,
        "tool_calls": tool_calls,
        "tool_results": tool_results,
        "observations": observations,
        "errors": errors,
        "sources": sources,
        "generated_files": generated_files,
        "report_path": report_path,
        "incidents": incidents,
        "tickets": tickets,
        "cloud_costs": cloud_costs,
        "cloud_resources": cloud_resources,
        "grounding_policies": grounding_policies,
        "selected_tools": state.get("selected_tools", []),
        "analytics_results": analytics_results,
        "logs": logs,
        "visited_nodes": state.get("visited_nodes", []) + ["ExecuteTool"]
    }

def evaluate_node(state: AgentState) -> str:
    """
    Evaluates whether more tools need to be executed or if workflow can proceed to synthesis.
    Enforces maximum safety limit on iterations.
    """
    plan = state.get("plan", [])
    current_step = state.get("current_step", 0)
    iterations = state.get("iterations", 0)
    max_iterations = state.get("max_iterations", MAX_ITERATIONS)

    if iterations >= max_iterations:
        logger.warning(f"Maximum execution iteration limit ({max_iterations}) reached. Safe termination forced.")
        logs = state.get("logs", [])
        logs.append({
            "message": f"Maximum tool execution limit ({max_iterations}) reached. Halting further steps safely.",
            "level": "warning"
        })
        state["logs"] = logs
        return "synthesize"

    if current_step < len(plan):
        return "select_tool"
    else:
        return "synthesize"

SYNTHESIS_SYSTEM_INSTRUCTION = """
You are the Chief Enterprise Operations AI Synthesizer.
Your goal is to formulate a clear, authoritative, highly professional operational response for the user request.

Guidelines:
1. Base your answer STRICTLY on empirical facts gathered from tool execution results, analytics metrics, and retrieved policy documents.
2. For data queries / analytics: Highlight exact metrics (totals, averages, severity breakdowns, top categories). Do NOT guess calculations.
3. For investigations: Distinguish confirmed empirical facts from analytical hypotheses. Identify root causes and present evidence-based recommendations.
4. For knowledge questions: Include explicit source citations in standard brackets, e.g. [NovaTech_SOP_IT_Incident_Management.pdf, Page 2].
5. For generated files: Confirm file creation details and specify the path/filename.
6. If tools failed, data was unavailable, or execution limit was reached: Clearly explain the limitation without inventing fake numbers or hallucinations.
"""

def synthesize_node(state: AgentState) -> Dict[str, Any]:
    """
    Synthesizes final answer from user request, plan execution outputs, observations, and retrieved citations.
    """
    logger.info("Synthesizer: Compiling final response...")
    logs = state.get("logs", [])
    logs.append({
        "message": "Synthesizer active. Compiling operational response...",
        "level": "info"
    })
    
    user_request = state["user_request"]
    plan = state.get("plan", [])
    tool_results = state.get("tool_results", {})
    observations = state.get("observations", [])
    errors = state.get("errors", [])
    sources = state.get("sources", [])
    generated_files = state.get("generated_files", [])
    iterations = state.get("iterations", 0)
    max_iterations = state.get("max_iterations", MAX_ITERATIONS)
    
    prompt = f"""
    User Operational Request: '{user_request}'
    
    Execution Plan Steps:
    {json.dumps(plan, indent=2)}
    
    Tool Results & Analytics Outputs:
    {json.dumps(tool_results, default=str, indent=2)}
    
    Observations Logged:
    {json.dumps(observations, indent=2)}
    
    Tool Execution Errors (if any):
    {json.dumps(errors, indent=2)}
    
    Retrieved Knowledge Sources & Citations:
    {json.dumps(sources, indent=2)}
    
    Generated Report Files:
    {json.dumps(generated_files, indent=2)}
    
    Total Iterations Executed: {iterations} / Max Iterations Limit: {max_iterations}
    
    Construct a comprehensive, well-structured natural language response.
    """
    
    try:
        provider = get_llm_provider()
        final_answer = provider.generate(prompt, system_instruction=SYNTHESIS_SYSTEM_INSTRUCTION, temperature=0.2)
        logs.append({
            "message": "Final operational answer synthesized successfully.",
            "level": "success"
        })
        status = "completed" if not errors or len(tool_results) > 0 else "failed"
    except Exception as e:
        logger.error(f"Synthesis failed: {e}", exc_info=True)
        final_answer = f"Completed operations execution. Summary of findings: {', '.join(observations)}. (Note: Natural language synthesis encountered error: {str(e)})"
        logs.append({
            "message": f"Synthesis model error: {str(e)}",
            "level": "error"
        })
        status = "completed" if len(tool_results) > 0 else "failed"

    return {
        "final_answer": final_answer,
        "status": status,
        "selected_tools": state.get("selected_tools", []),
        "logs": logs,
        "visited_nodes": state.get("visited_nodes", []) + ["Synthesize"]
    }

# --- BUILD LANGGRAPH WORKFLOW ---
ops_builder = StateGraph(AgentState)

ops_builder.add_node("Planner", planner_node)
ops_builder.add_node("SelectTool", select_tool_node)
ops_builder.add_node("ExecuteTool", execute_tool_node)
ops_builder.add_node("Synthesize", synthesize_node)

ops_builder.set_entry_point("Planner")
ops_builder.add_edge("Planner", "SelectTool")
ops_builder.add_edge("SelectTool", "ExecuteTool")

ops_builder.add_conditional_edges(
    "ExecuteTool",
    evaluate_node,
    {
        "select_tool": "SelectTool",
        "synthesize": "Synthesize"
    }
)

ops_builder.add_edge("Synthesize", END)

ops_agent_graph = ops_builder.compile()
