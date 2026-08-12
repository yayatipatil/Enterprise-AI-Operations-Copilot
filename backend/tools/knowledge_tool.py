import logging
from typing import List, Dict, Any, Optional
from backend.rag.retriever import retriever
from backend.tools.registry import tool_registry

logger = logging.getLogger(__name__)

def search_knowledge_base(query: str, 
                          department: Optional[str] = None, 
                          doc_type: Optional[str] = None,
                          top_k: int = 3) -> List[Dict[str, Any]]:
    """
    Search internal ChromaDB vector storage for policy documents, SOPs, or guides.
    """
    try:
        results = retriever.retrieve(
            query=query,
            top_k=top_k,
            department=department,
            doc_type=doc_type
        )
        if not results and (department or doc_type):
            logger.info(f"Filtered knowledge search returned 0 results. Retrying query '{query}' without strict filters.")
            results = retriever.retrieve(query=query, top_k=top_k)
        
        formatted = []
        for r in results:
            formatted.append({
                "source": r["metadata"].get("source", "Unknown"),
                "page": r["metadata"].get("page", 1),
                "text": r["text"],
                "score": r.get("score", 0.0),
                "department": r["metadata"].get("department", "General"),
                "doc_type": r["metadata"].get("doc_type", "Standard")
            })
            
        logger.info(f"Knowledge search for '{query}' returned {len(formatted)} chunks.")
        return formatted
    except Exception as e:
        logger.error(f"Error in search_knowledge_base tool: {e}", exc_info=True)
        return []

def search_documents(query: str, top_k: int = 3) -> List[Dict[str, Any]]:
    """Search knowledge base without department or document type filtering."""
    return search_knowledge_base(query=query, department=None, doc_type=None, top_k=top_k)

def search_by_department(query: str, department: str, top_k: int = 3) -> List[Dict[str, Any]]:
    """Search knowledge base filtering specifically by department."""
    return search_knowledge_base(query=query, department=department, doc_type=None, top_k=top_k)

def search_by_document_type(query: str, doc_type: str, top_k: int = 3) -> List[Dict[str, Any]]:
    """Search knowledge base filtering specifically by document type (SOP, Policy, Architecture, etc.)."""
    return search_knowledge_base(query=query, department=None, doc_type=doc_type, top_k=top_k)

def get_document_context(document_name: str) -> List[Dict[str, Any]]:
    """Retrieve chunks belonging to a specific document by filename."""
    try:
        results = retriever.retrieve(
            query=document_name,
            top_k=5
        )
        matching = [r for r in results if document_name.lower() in r["metadata"].get("source", "").lower()]
        if not matching:
            matching = results  # fallback
        return [{
            "source": r["metadata"].get("source", document_name),
            "page": r["metadata"].get("page", 1),
            "text": r["text"]
        } for r in matching]
    except Exception as e:
        logger.error(f"Error retrieving document context for '{document_name}': {e}", exc_info=True)
        return []

# Register Knowledge Tools
tool_registry.register(
    name="search_knowledge_base",
    description="Searches internal ChromaDB vector store for SOPs, guidelines, policies, or technical documentation.",
    category="knowledge",
    func=search_knowledge_base,
    input_schema={"query": "str", "department": "Optional[str]", "doc_type": "Optional[str]", "top_k": "int (default 3)"}
)

tool_registry.register(
    name="search_documents",
    description="Searches indexed enterprise document chunks for semantic query matches.",
    category="knowledge",
    func=search_documents,
    input_schema={"query": "str", "top_k": "int (default 3)"}
)

tool_registry.register(
    name="search_by_department",
    description="Searches policy and guideline documentation specific to a department (e.g., IT, Security, Operations, HR, Finance).",
    category="knowledge",
    func=search_by_department,
    input_schema={"query": "str", "department": "str", "top_k": "int"}
)

tool_registry.register(
    name="search_by_document_type",
    description="Searches documentation by document type (e.g., SOP, Architecture, Policy, User Guide).",
    category="knowledge",
    func=search_by_document_type,
    input_schema={"query": "str", "doc_type": "str", "top_k": "int"}
)

tool_registry.register(
    name="get_document_context",
    description="Fetches specific document context chunks by document filename.",
    category="knowledge",
    func=get_document_context,
    input_schema={"document_name": "str"}
)
