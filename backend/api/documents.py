import logging
from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import List, Dict, Any
from pathlib import Path
from backend.config import settings
from backend.rag.ingestion import ingest_knowledge_base, infer_document_type
from backend.rag.vector_store import vector_store

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Documents"])

@router.get("")
async def list_documents():
    """
    Lists physical files in the knowledge base directory, including their ingestion status.
    """
    kb_dir = settings.KNOWLEDGE_BASE_DIR
    if not kb_dir.exists():
        return []
        
    try:
        # Get list of documents already indexed in vector database
        indexed_docs = {d["file_name"]: d for d in vector_store.get_indexed_documents()}
        
        supported_extensions = {".pdf", ".docx", ".doc", ".txt", ".md", ".markdown"}
        file_list = []
        
        # Scan physical directory
        for path in kb_dir.rglob("*"):
            if path.is_file() and path.suffix.lower() in supported_extensions:
                file_name = path.name
                rel_path = path.relative_to(kb_dir)
                dept = path.parent.name
                if dept == "knowledge_base" or not dept:
                    dept = "General"
                    
                is_indexed = file_name in indexed_docs
                chunks_count = indexed_docs[file_name]["chunks_count"] if is_indexed else 0
                
                file_list.append({
                    "file_name": file_name,
                    "relative_path": str(rel_path),
                    "department": dept,
                    "document_type": infer_document_type(path),
                    "size_bytes": path.stat().st_size,
                    "is_indexed": is_indexed,
                    "chunks_count": chunks_count
                })
                
        return file_list
    except Exception as e:
        logger.error(f"Error listing documents: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to scan documents: {str(e)}")

@router.post("/ingest")
async def ingest_documents():
    """
    Triggers the ingestion pipeline to parse and index knowledge base documents.
    """
    try:
        result = ingest_knowledge_base()
        if result["status"] == "error":
            raise HTTPException(status_code=500, detail=result["message"])
        return result
    except Exception as e:
        logger.error(f"Error during document ingestion endpoint execution: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")
