import logging
from typing import List, Dict, Any, Optional
from backend.rag.vector_store import vector_store

logger = logging.getLogger(__name__)

class RAGRetriever:
    """
    RAG Retriever that queries ChromaDB and formats filters.
    """
    def retrieve(self, 
                 query: str, 
                 top_k: Optional[int] = None, 
                 department: Optional[str] = None, 
                 doc_type: Optional[str] = None, 
                 file_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Retrieves relevant document chunks matching the query and filters.
        """
        # Formulate filters
        filters = []
        
        if department and department != "All":
            filters.append({"department": department})
            
        if doc_type and doc_type != "All":
            filters.append({"document_type": doc_type})
            
        if file_name:
            filters.append({"file_name": file_name})
            
        # Construct ChromaDB search criteria
        where_filter = None
        if len(filters) == 1:
            where_filter = filters[0]
        elif len(filters) > 1:
            where_filter = {"$and": filters}
            
        logger.info(f"Retrieving context for query: '{query}' with filter: {where_filter}")
        
        # Query ChromaDB
        results = vector_store.query(
            query_text=query,
            top_k=top_k,
            where_filter=where_filter
        )
        
        logger.info(f"Retrieved {len(results)} context chunks.")
        return results

# Create singleton retriever
retriever = RAGRetriever()
