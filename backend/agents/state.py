from typing import TypedDict, List, Dict, Any, Optional

class AgentState(TypedDict):
    """
    Standard shared state tracking dictionary for LangGraph workflows.
    Supports Phase 2 Operations Agent & Phase 3 Collaborative Multi-Agent System.
    """
    run_id: str
    user_request: str
    agent_type: str  # 'ops_agent', 'incident', 'multi-agent'
    status: str      # 'running', 'awaiting_approval', 'completed', 'failed', 'rejected'
    
    # Supervisor & Planner outputs
    intent: Optional[Dict[str, Any]]
    plan: List[Dict[str, Any]]
    supervisor_plan: List[Dict[str, Any]]
    current_step: int
    visited_nodes: List[str]
    
    # Multi-Agent Coordination Tracking
    selected_agents: List[str]
    completed_agents: List[str]
    current_agent: Optional[str]
    agent_outputs: Dict[str, Any]  # Keyed by agent name ('retrieval', 'data_analysis', 'finops', 'report')
    
    # Tool execution & iteration state
    available_tools: List[str]
    current_tool_call: Optional[Dict[str, Any]]
    tool_calls: List[Dict[str, Any]]
    tool_results: Dict[str, Any]
    observations: List[str]
    errors: List[str]
    more_work_needed: bool
    iterations: int
    max_iterations: int
    
    # Data, evidence & grounding state
    metrics: Dict[str, Any]
    findings: List[str]
    recommendations: List[str]
    sources: List[Dict[str, Any]]
    generated_files: List[Dict[str, Any]]
    
    # Cached domain entities
    incidents: Optional[List[Dict[str, Any]]]
    tickets: Optional[List[Dict[str, Any]]]
    cloud_costs: Optional[List[Dict[str, Any]]]
    cloud_resources: Optional[List[Dict[str, Any]]]
    grounding_policies: Optional[List[Dict[str, Any]]]
    analytics_results: Optional[Dict[str, Any]]
    
    # Approval flags (for human-in-the-loop actions if needed)
    approval_required: bool
    approval_details: Optional[str]
    approved: Optional[bool]
    
    # Final response synthesis
    final_answer: Optional[str]
    report_path: Optional[str]
    
    # Execution logs
    logs: List[Dict[str, Any]]
