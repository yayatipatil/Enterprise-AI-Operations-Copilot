import logging
from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from backend.rag.pipeline import rag_pipeline
from backend.rag.retriever import retriever

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Chat"])

class ChatRequest(BaseModel):
    message: str = Field(..., description="The user's query message.")
    department: Optional[str] = Field("All", description="Department filter (e.g. IT, HR, Compliance)")
    doc_type: Optional[str] = Field("All", description="Document type filter (e.g. policy, guide)")

class SourceItem(BaseModel):
    file_name: str
    page: Optional[int] = None

class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceItem]
    retrieved_chunks: List[Dict[str, Any]]

@router.post("", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """
    Process a chat message through the RAG pipeline and return the grounded answer with citations.
    """
    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")
        
    try:
        # Run search to get raw chunks to return to the UI (for expandable source viewing)
        raw_chunks = retriever.retrieve(
            query=request.message,
            department=request.department,
            doc_type=request.doc_type
        )
        
        # Format raw chunks into JSON-serializable list
        chunks_data = []
        for chunk in raw_chunks:
            chunks_data.append({
                "id": chunk["id"],
                "text": chunk["text"],
                "metadata": chunk["metadata"],
                "distance": chunk["distance"]
            })
            
        # Run pipeline to get answer and source list
        result = rag_pipeline.answer_question(
            query=request.message,
            department=request.department,
            doc_type=request.doc_type
        )
        
        return ChatResponse(
            answer=result["answer"],
            sources=[SourceItem(**s) for s in result["sources"]],
            retrieved_chunks=chunks_data
        )
    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to generate chat response: {str(e)}")
