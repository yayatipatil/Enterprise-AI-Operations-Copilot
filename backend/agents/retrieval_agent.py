import logging
from typing import Dict, Any, List
from backend.agents.state import AgentState
from backend.tools.knowledge_tool import search_knowledge_base

logger = logging.getLogger(__name__)

def retrieval_agent_node(state: AgentState) -> Dict[str, Any]:
    """
    Retrieval Agent: Searches ChromaDB using Phase 1 RAG infrastructure.
    Preserves source metadata and citations, returning structured evidence.
    """
    logger.info("Retrieval Agent: Searching ChromaDB knowledge base...")
    user_request = state["user_request"]
    logs = state.get("logs", [])
    agent_outputs = state.get("agent_outputs", {})
    existing_sources = state.get("sources", [])
    
    logs.append({
        "message": "Retrieval Agent active. Searching vector database for enterprise documentation...",
        "level": "info"
    })

    try:
        # Search ChromaDB vector store using Phase 1 retriever tool
        results = search_knowledge_base(query=user_request, top_k=4)
        
        sources = []
        findings = []
        for r in results:
            src = {
                "source": r.get("source", "Knowledge Base Document"),
                "page": r.get("page", 1),
                "text": r.get("text", "")
            }
            sources.append(src)
            findings.append(f"Retrieved reference from '{src['source']}' (Page {src['page']}): {src['text'][:120]}...")

        if not results:
            logs.append({
                "message": "Retrieval Agent: No specific document matches found in ChromaDB.",
                "level": "warning"
            })
            findings.append("No specific enterprise documentation matches found for query.")
        else:
            logs.append({
                "message": f"Retrieval Agent: Found {len(results)} relevant document chunks.",
                "level": "tool"
            })

        output_data = {
            "agent": "retrieval",
            "status": "completed",
            "task_performed": "Vector knowledge base retrieval",
            "findings": findings,
            "sources": sources,
            "errors": []
        }
        agent_outputs["retrieval"] = output_data

        all_sources = existing_sources + [s for s in sources if s not in existing_sources]

        return {
            "grounding_policies": results,
            "sources": all_sources,
            "agent_outputs": agent_outputs,
            "completed_agents": state.get("completed_agents", []) + ["RetrievalAgent"],
            "logs": logs,
            "visited_nodes": state.get("visited_nodes", []) + ["RetrievalAgent"]
        }

    except Exception as e:
        logger.error(f"Retrieval Agent failed: {e}", exc_info=True)
        err_msg = f"Retrieval Agent error: {str(e)}"
        logs.append({"message": err_msg, "level": "error"})
        
        output_data = {
            "agent": "retrieval",
            "status": "failed",
            "task_performed": "Vector knowledge base retrieval",
            "findings": [],
            "sources": [],
            "errors": [err_msg]
        }
        agent_outputs["retrieval"] = output_data

        return {
            "errors": state.get("errors", []) + [err_msg],
            "agent_outputs": agent_outputs,
            "completed_agents": state.get("completed_agents", []) + ["RetrievalAgent"],
            "logs": logs,
            "visited_nodes": state.get("visited_nodes", []) + ["RetrievalAgent"]
        }
