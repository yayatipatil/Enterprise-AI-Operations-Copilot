import json
import logging
import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from backend.database.database import get_db
from backend.database.models import AgentRun, AuditLog
from backend.agents.graphs import incident_graph, multi_agent_graph, ops_agent_graph

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agents", tags=["Agents"])
multi_agent_router = APIRouter(prefix="/multi-agent", tags=["Multi-Agent"])

class RunRequest(BaseModel):
    agent_type: str = Field(..., description="Type of agent: 'ops_agent', 'incident', or 'multi-agent'")
    user_request: str = Field(..., description="Query task instruction")

class ExecuteRequest(BaseModel):
    message: Optional[str] = Field(None, description="User operations request instruction")
    user_request: Optional[str] = Field(None, description="Alternative key for user request instruction")
    agent_type: Optional[str] = Field("ops_agent", description="Type of agent")

class ApprovalRequest(BaseModel):
    run_id: str = Field(..., description="ID of the paused agent run")
    approve: bool = Field(..., description="Approval decision: True/False")
    details: Optional[Dict[str, Any]] = Field(default_factory=dict)

class MultiAgentExecuteRequest(BaseModel):
    message: Optional[str] = Field(None, description="User instruction for multi-agent system")
    user_request: Optional[str] = Field(None, description="Alternative key for user instruction")

@router.post("/execute")
async def execute_agent(request: ExecuteRequest, db: Session = Depends(get_db)):
    """
    Phase 2 API Endpoint: Executes a General-Purpose Enterprise Operations Agent workflow.
    """
    query_text = request.message or request.user_request
    if not query_text or not query_text.strip():
        raise HTTPException(status_code=400, detail="Missing user request instruction.")

    run_id = f"run_ops_{uuid.uuid4().hex[:12]}"
    agent_type = (request.agent_type or "ops_agent").lower()

    initial_state = {
        "run_id": run_id,
        "user_request": query_text,
        "agent_type": agent_type,
        "status": "running",
        "intent": None,
        "plan": [],
        "current_step": 0,
        "visited_nodes": [],
        "available_tools": [],
        "selected_tools": [],
        "current_tool_call": None,
        "tool_calls": [],
        "tool_results": {},
        "observations": [],
        "errors": [],
        "more_work_needed": True,
        "iterations": 0,
        "max_iterations": 6,
        "incidents": None,
        "tickets": None,
        "cloud_costs": None,
        "cloud_resources": None,
        "grounding_policies": None,
        "analytics_results": None,
        "approval_required": False,
        "approval_details": None,
        "approved": None,
        "final_answer": None,
        "sources": [],
        "generated_files": [],
        "report_path": None,
        "logs": [{
            "message": f"Initializing General Operations Agent session {run_id}...",
            "level": "info"
        }]
    }

    start_time = datetime.utcnow()
    try:
        final_state = ops_agent_graph.invoke(initial_state)
        end_time = datetime.utcnow()

        db_run = AgentRun(
            run_id=run_id,
            user_request=query_text,
            agent_type=agent_type,
            status=final_state.get("status", "completed"),
            plan=json.dumps(final_state.get("plan", [])),
            logs=json.dumps(final_state.get("logs", [])),
            results=json.dumps({
                "intent": final_state.get("intent"),
                "tool_calls": final_state.get("tool_calls", []),
                "observations": final_state.get("observations", []),
                "errors": final_state.get("errors", []),
                "sources": final_state.get("sources", []),
                "generated_files": final_state.get("generated_files", [])
            }, default=str),
            report_path=final_state.get("report_path"),
            final_answer=final_state.get("final_answer"),
            created_at=start_time,
            completed_at=end_time
        )
        db.add(db_run)

        audit_log = AuditLog(
            action="ops_agent_execute",
            actor="local_user",
            details=json.dumps({
                "run_id": run_id,
                "user_request": query_text,
                "status": final_state.get("status", "completed"),
                "selected_tools": final_state.get("selected_tools", []),
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat()
            })
        )
        db.add(audit_log)
        db.commit()

        return {
            "run_id": run_id,
            "status": final_state.get("status", "completed"),
            "answer": final_state.get("final_answer", ""),
            "plan": final_state.get("plan", []),
            "tool_calls": final_state.get("tool_calls", []),
            "sources": final_state.get("sources", []),
            "generated_files": final_state.get("generated_files", []),
            "logs": final_state.get("logs", [])
        }

    except Exception as e:
        logger.error(f"Error executing Ops Agent graph: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Agent workflow execution failed: {str(e)}")

@multi_agent_router.post("/execute")
async def execute_multi_agent(request: MultiAgentExecuteRequest, db: Session = Depends(get_db)):
    """
    Phase 3 API Endpoint: Executes Collaborative Multi-Agent Enterprise Operations System.
    """
    query_text = request.message or request.user_request
    if not query_text or not query_text.strip():
        raise HTTPException(status_code=400, detail="Missing user request instruction.")

    run_id = f"run_multi_{uuid.uuid4().hex[:12]}"

    initial_state = {
        "run_id": run_id,
        "user_request": query_text,
        "agent_type": "multi-agent",
        "status": "running",
        "supervisor_plan": [],
        "selected_agents": [],
        "completed_agents": [],
        "current_agent": None,
        "agent_outputs": {},
        "sources": [],
        "metrics": {},
        "findings": [],
        "recommendations": [],
        "generated_files": [],
        "errors": [],
        "iterations": 0,
        "max_iterations": 6,
        "final_answer": None,
        "report_path": None,
        "logs": [{
            "message": f"Initializing Multi-Agent Operations System session {run_id}...",
            "level": "info"
        }],
        "visited_nodes": []
    }

    start_time = datetime.utcnow()
    try:
        final_state = multi_agent_graph.invoke(initial_state)
        end_time = datetime.utcnow()

        agent_outputs_list = list(final_state.get("agent_outputs", {}).values())

        db_run = AgentRun(
            run_id=run_id,
            user_request=query_text,
            agent_type="multi-agent",
            status=final_state.get("status", "completed"),
            plan=json.dumps(final_state.get("supervisor_plan", [])),
            logs=json.dumps(final_state.get("logs", [])),
            results=json.dumps({
                "agent_outputs": final_state.get("agent_outputs", {}),
                "selected_agents": final_state.get("selected_agents", []),
                "completed_agents": final_state.get("completed_agents", []),
                "metrics": final_state.get("metrics", {}),
                "findings": final_state.get("findings", []),
                "recommendations": final_state.get("recommendations", []),
                "sources": final_state.get("sources", []),
                "generated_files": final_state.get("generated_files", [])
            }, default=str),
            report_path=final_state.get("report_path"),
            final_answer=final_state.get("final_answer"),
            created_at=start_time,
            completed_at=end_time
        )
        db.add(db_run)

        audit_log = AuditLog(
            action="multi_agent_execute",
            actor="local_user",
            details=json.dumps({
                "run_id": run_id,
                "user_request": query_text,
                "status": final_state.get("status", "completed"),
                "selected_agents": final_state.get("selected_agents", []),
                "completed_agents": final_state.get("completed_agents", []),
                "generated_files_count": len(final_state.get("generated_files", [])),
                "start_time": start_time.isoformat(),
                "end_time": end_time.isoformat()
            })
        )
        db.add(audit_log)
        db.commit()

        return {
            "run_id": run_id,
            "status": final_state.get("status", "completed"),
            "supervisor_plan": final_state.get("supervisor_plan", []),
            "agents_used": final_state.get("completed_agents", []),
            "agent_outputs": agent_outputs_list,
            "sources": final_state.get("sources", []),
            "metrics": final_state.get("metrics", {}),
            "recommendations": final_state.get("recommendations", []),
            "generated_files": final_state.get("generated_files", []),
            "answer": final_state.get("final_answer", "")
        }

    except Exception as e:
        logger.error(f"Multi-Agent execution failed: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Multi-Agent execution failed: {str(e)}")

@router.post("/run")
async def run_agent(request: RunRequest, db: Session = Depends(get_db)):
    """
    Triggers execution of an agent workflow ('ops_agent', 'incident', or 'multi-agent').
    """
    agent_type = request.agent_type.lower()
    if agent_type not in ["ops_agent", "ops", "incident", "multi-agent"]:
        raise HTTPException(status_code=400, detail="Invalid agent type.")

    if agent_type in ["ops_agent", "ops"]:
        exec_req = ExecuteRequest(message=request.user_request, agent_type="ops_agent")
        return await execute_agent(exec_req, db)

    if agent_type == "multi-agent":
        multi_req = MultiAgentExecuteRequest(message=request.user_request)
        return await execute_multi_agent(multi_req, db)

    run_id = f"run_{uuid.uuid4().hex[:12]}"
    initial_state = {
        "run_id": run_id,
        "user_request": request.user_request,
        "agent_type": agent_type,
        "status": "running",
        "plan": [],
        "current_step": 0,
        "visited_nodes": [],
        "incidents": None,
        "tickets": None,
        "cloud_costs": None,
        "cloud_resources": None,
        "grounding_policies": None,
        "analytics_results": None,
        "approval_required": False,
        "approval_details": None,
        "approved": None,
        "report_path": None,
        "final_answer": None,
        "logs": [{"message": f"Initializing session {run_id}...", "level": "info"}]
    }

    try:
        final_state = incident_graph.invoke(initial_state)
        db_run = AgentRun(
            run_id=run_id,
            user_request=request.user_request,
            agent_type=agent_type,
            status=final_state["status"],
            plan=json.dumps(final_state["plan"]),
            logs=json.dumps(final_state["logs"]),
            results=json.dumps(final_state),
            report_path=final_state["report_path"],
            final_answer=final_state["final_answer"],
            created_at=datetime.utcnow(),
            completed_at=datetime.utcnow() if final_state["status"] == "completed" else None
        )
        db.add(db_run)
        db.commit()
        return final_state
    except Exception as e:
        logger.error(f"Error running agent graph: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Agent workflow failed: {str(e)}")

@router.post("/approve")
async def approve_agent(request: ApprovalRequest, db: Session = Depends(get_db)):
    """
    Submits approval decision for a paused agent run.
    """
    db_run = db.query(AgentRun).filter(AgentRun.run_id == request.run_id).first()
    if not db_run:
        raise HTTPException(status_code=404, detail=f"Agent run {request.run_id} not found.")

    if db_run.status != "awaiting_approval":
        raise HTTPException(status_code=400, detail=f"Agent run is in status '{db_run.status}' and does not require approval.")

    try:
        state = json.loads(db_run.results)
        state["approved"] = request.approve
        state["approval_required"] = False
        state["status"] = "running"

        graph = incident_graph if db_run.agent_type == "incident" else multi_agent_graph
        final_state = graph.invoke(state)

        db_run.status = final_state["status"]
        db_run.logs = json.dumps(final_state["logs"])
        db_run.results = json.dumps(final_state)
        db_run.report_path = final_state["report_path"]
        db_run.final_answer = final_state["final_answer"]
        if final_state["status"] == "completed":
            db_run.completed_at = datetime.utcnow()

        db.commit()
        return final_state
    except Exception as e:
        logger.error(f"Error resuming agent run: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Resuming agent workflow failed: {str(e)}")
