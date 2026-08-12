import json
import logging
from typing import Dict, Any, List
from backend.llm import get_llm_provider
from backend.agents.state import AgentState
from backend.tools import tool_registry

logger = logging.getLogger(__name__)

PLANNER_SYSTEM_INSTRUCTION = """
You are the Lead Enterprise Operations Planner AI.
Your job is to analyze user requests and formulate a minimal, precise, step-by-step execution plan using ONLY necessary registered tools.

Available Tools in Tool Registry:
{tool_descriptions}

You MUST analyze the request and respond ONLY with a valid JSON object matching this schema:
{{
  "objective": "High-level goal of the plan",
  "request_category": "simple_knowledge | simple_data | knowledge_and_data | investigation | report_generation | action_plan | unsupported",
  "steps": [
    {{
      "step_number": 1,
      "description": "Clear step explanation",
      "tool": "name_of_tool_from_registry",
      "args": {{ "arg_name": "arg_value" }},
      "expected_output": "Expected result format"
    }}
  ],
  "requires_file_generation": true_or_false
}}

Strict Efficiency & Tool Selection Rules:
1. SELECT ONLY THE TOOLS MINIMALLY REQUIRED TO ANSWER THE REQUEST. DO NOT ADD IRRELEVANT OR UNNECESSARY TOOL CALLS.
   - Simple Knowledge Queries (e.g. "What is the employee onboarding process?"): Use ONLY knowledge tools (search_knowledge_base or search_documents). DO NOT execute get_incidents, get_tickets, or generate_pdf_report.
   - Simple Data Queries (e.g. "How many critical incidents occurred last month?"): Use ONLY data query (get_incidents) and analysis tools (analyze_incidents or calculate_metrics). DO NOT execute search_knowledge_base, generate_pdf_report, or cloud cost tools.
   - Knowledge + Data Queries (e.g. "What is the P1 escalation procedure, and how many P1 incidents occurred last month?"): Use search_knowledge_base AND get_incidents + analyze_incidents.
   - Investigations (e.g. "Why did VPN-related tickets increase this month?"): Retrieve ticket data (get_tickets), compare periods or analyze trends (compare_periods / analyze_trends), and optionally search_knowledge_base if relevant documentation exists.
   - Report Generation: Include generate_pdf_report / generate_docx_report / generate_excel_report ONLY IF the user explicitly requests a report, PDF, Word, Excel, or file output.
2. UNSUPPORTED REQUESTS: If the user request asks for data, systems, or tools not present in the registry (e.g. quantum server status, teleportation logs, external third-party software), set "request_category": "unsupported", provide a single step with "tool": "explain_unsupported", and set requires_file_generation: false.
3. INFERRING PARAMETERS:
   - "last month" or "this month" => days: 30
   - "last week" or "this week" => days: 7
   - "critical" => severity: "S1" or priority: "Critical"
"""

def planner_node(state: AgentState) -> Dict[str, Any]:
    """
    LangGraph node that parses user requirements and constructs a structured execution plan.
    """
    logger.info("Planner: Starting request analysis and plan construction...")
    user_request = state["user_request"]
    logs = state.get("logs", [])
    
    logs.append({
        "message": "Planner node active. Formulating operational plan...",
        "level": "info"
    })
    
    tool_descriptions = tool_registry.get_descriptions_formatted()
    system_prompt = PLANNER_SYSTEM_INSTRUCTION.format(tool_descriptions=tool_descriptions)
    user_prompt = f"Create a minimal, precise operational execution plan for the following user request:\n'{user_request}'"
    
    try:
        provider = get_llm_provider()
        plan_dict = provider.generate_json(user_prompt, system_instruction=system_prompt, temperature=0.1)
        
        if not isinstance(plan_dict, dict) or "steps" not in plan_dict:
            logger.warning("Planner LLM did not return dict with 'steps'. Using dynamic fallback.")
            plan_dict = {
                "objective": f"Fulfill request: {user_request}",
                "request_category": "simple_data",
                "steps": [
                    {
                        "step_number": 1,
                        "description": "Query relevant database entity",
                        "tool": "get_incidents",
                        "args": {"days": 30},
                        "expected_output": "List of incident records"
                    },
                    {
                        "step_number": 2,
                        "description": "Perform data analysis",
                        "tool": "analyze_incidents",
                        "args": {},
                        "expected_output": "Incident analytics dict"
                    }
                ],
                "requires_file_generation": False
            }

        steps = plan_dict.get("steps", [])
        
        logs.append({
            "message": f"Drafted plan with {len(steps)} steps for category '{plan_dict.get('request_category', 'general')}'.",
            "level": "success"
        })
        
        for idx, step in enumerate(steps):
            t_name = step.get("tool", "unknown")
            desc = step.get("description", "")
            logs.append({
                "message": f"Plan Step {idx+1}: {desc} [Tool: {t_name}]",
                "level": "info"
            })

        return {
            "intent": {
                "objective": plan_dict.get("objective", user_request),
                "category": plan_dict.get("request_category", "general"),
                "requires_file_generation": plan_dict.get("requires_file_generation", False)
            },
            "plan": steps,
            "current_step": 0,
            "logs": logs,
            "status": "running",
            "visited_nodes": state.get("visited_nodes", []) + ["Planner"]
        }

    except Exception as e:
        logger.error(f"Planner failed: {e}", exc_info=True)
        fallback_steps = [
            {
                "step_number": 1,
                "description": "Fetch database incidents",
                "tool": "get_incidents",
                "args": {"days": 30},
                "expected_output": "Incident records"
            },
            {
                "step_number": 2,
                "description": "Analyze incident metrics",
                "tool": "analyze_incidents",
                "args": {},
                "expected_output": "Analytics summary"
            }
        ]
        logs.append({
            "message": f"Planner encountered an issue, defaulting to safe fallback plan: {str(e)}",
            "level": "warning"
        })
        return {
            "intent": {"objective": user_request, "category": "simple_data", "requires_file_generation": False},
            "plan": fallback_steps,
            "current_step": 0,
            "logs": logs,
            "status": "running",
            "visited_nodes": state.get("visited_nodes", []) + ["Planner"]
        }
