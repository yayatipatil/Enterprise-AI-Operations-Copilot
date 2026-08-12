import logging
from pathlib import Path
from typing import List, Dict, Any
from backend.config import settings
from backend.rag.loaders import load_document
from backend.rag.chunking import DocumentChunker
from backend.rag.vector_store import vector_store

logger = logging.getLogger(__name__)

def infer_document_type(file_path: Path) -> str:
    """
    Classifies the document type based on file name keywords.
    """
    name = file_path.name.lower()
    if "policy" in name or "conduct" in name:
        return "policy"
    elif "guide" in name or "manual" in name or "troubleshooting" in name:
        return "guide"
    elif "sop" in name or "runbook" in name or "escalation" in name:
        return "sop"
    elif "onboarding" in name or "checklist" in name:
        return "onboarding"
    elif "faq" in name:
        return "faq"
    elif "handbook" in name:
        return "handbook"
    elif "architecture" in name or "spec" in name or "documentation" in name or "api" in name:
        return "documentation"
    else:
        return "general"

def ingest_file(file_path: Path) -> List[Dict[str, Any]]:
    """
    Loads, processes, and chunks a single file.
    """
    logger.info(f"Ingesting file: {file_path.resolve()}")
    
    # Infer department from direct parent directory (e.g. HR, IT, Compliance)
    department = file_path.parent.name
    if department == "knowledge_base" or not department:
        department = "General"
        
    doc_type = infer_document_type(file_path)
    
    # Load and extract pages
    pages = load_document(file_path)
    
    # Setup base metadata
    doc_metadata = {
        "source": file_path.name,
        "file_name": file_path.name,
        "department": department,
        "document_type": doc_type,
    }
    
    # Chunk the pages
    chunker = DocumentChunker()
    chunks = chunker.chunk_document(pages, doc_metadata)
    
    logger.info(f"Generated {len(chunks)} chunks for {file_path.name}")
    return chunks

def ingest_knowledge_base(kb_dir: Path = None) -> Dict[str, Any]:
    """
    Scans the knowledge base directory, ingests all files, and indexes them in ChromaDB.
    """
    target_dir = kb_dir or settings.KNOWLEDGE_BASE_DIR
    logger.info(f"Scanning knowledge base directory: {target_dir}")
    
    if not target_dir.exists():
        logger.error(f"Knowledge base directory does not exist: {target_dir}")
        return {"status": "error", "message": f"Directory not found: {target_dir}"}
        
    # Supported extensions
    supported_extensions = {".pdf", ".docx", ".doc", ".txt", ".md", ".markdown"}
    
    all_chunks = []
    processed_files = []
    failed_files = []
    
    # Recursively traverse directory
    for path in target_dir.rglob("*"):
        if path.is_file() and path.suffix.lower() in supported_extensions:
            try:
                chunks = ingest_file(path)
                all_chunks.extend(chunks)
                processed_files.append(str(path.relative_to(target_dir)))
            except Exception as e:
                logger.error(f"Failed to ingest file {path.name}: {e}", exc_info=True)
                failed_files.append({"file": path.name, "error": str(e)})
                
    if all_chunks:
        try:
            # Re-index chunks in ChromaDB
            vector_store.add_chunks(all_chunks)
            status = "success"
            message = f"Indexed {len(all_chunks)} chunks from {len(processed_files)} documents."
        except Exception as e:
            logger.error(f"Failed to index chunks in ChromaDB: {e}", exc_info=True)
            status = "error"
            message = f"Failed to index chunks: {str(e)}"
    else:
        status = "success"
        message = "No documents found to index."
        
    return {
        "status": status,
        "message": message,
        "processed_files": processed_files,
        "failed_files": failed_files,
        "total_chunks": len(all_chunks)
    }
