import logging
from typing import Dict, Any, List, Optional
from backend.llm import get_llm_provider
from backend.rag.retriever import retriever
from backend.rag.prompts import RAG_SYSTEM_INSTRUCTION, RAG_PROMPT_TEMPLATE

logger = logging.getLogger(__name__)

class RAGPipeline:
    def __init__(self):
        self.llm = get_llm_provider()

    def answer_question(self, 
                        query: str, 
                        top_k: Optional[int] = None,
                        department: Optional[str] = None,
                        doc_type: Optional[str] = None) -> Dict[str, Any]:
        """
        Runs the full RAG pipeline: retrieves documents and generates a grounded response.
        """
        logger.info(f"RAG Pipeline: Processing query: '{query}'")
        
        try:
            # 1. Retrieve relevant chunks
            retrieved_chunks = retriever.retrieve(
                query=query,
                top_k=top_k,
                department=department,
                doc_type=doc_type
            )
            
            if not retrieved_chunks:
                logger.info("RAG Pipeline: No relevant chunks found.")
                return {
                    "answer": "I do not have any information in the internal knowledge base regarding this topic. Please ensure the appropriate guides or policies are indexed.",
                    "sources": [],
                    "retrieved_chunks": 0
                }
                
            # 2. Formulate context text and extract sources
            context_pieces = []
            sources = []
            seen_sources = set()
            
            for rank, chunk in enumerate(retrieved_chunks):
                meta = chunk["metadata"]
                file_name = meta.get("file_name", "Unknown Document")
                page = meta.get("page", 1)
                dept = meta.get("department", "General")
                doc_type = meta.get("document_type", "general")
                
                # Append formatted text block
                context_pieces.append(
                    f"--- Chunk {rank + 1} (Source: {file_name}, Dept: {dept}, Type: {doc_type}, Page: {page}) ---\n{chunk['text']}"
                )
                
                # Add to sources list without duplicates
                source_key = (file_name, page, dept, doc_type)
                if source_key not in seen_sources:
                    seen_sources.add(source_key)
                    sources.append({
                        "file_name": file_name,
                        "department": dept,
                        "document_type": doc_type,
                        "page": page
                    })
                    
            context_text = "\n\n".join(context_pieces)
            
            # 3. Formulate Prompt
            prompt = RAG_PROMPT_TEMPLATE.format(
                context_text=context_text,
                query=query
            )
            
            # 4. Generate Answer via Gemini
            logger.info("RAG Pipeline: Generating response from LLM...")
            answer = self.llm.generate(
                prompt=prompt,
                system_instruction=RAG_SYSTEM_INSTRUCTION,
                temperature=0.1
            )
            
            logger.info("RAG Pipeline: Response generated successfully.")
            return {
                "answer": answer,
                "sources": sources,
                "retrieved_chunks": len(retrieved_chunks)
            }
            
        except Exception as e:
            logger.error(f"Error in RAG pipeline: {e}", exc_info=True)
            return {
                "answer": f"An error occurred while retrieving or processing your request: {str(e)}",
                "sources": [],
                "retrieved_chunks": 0
            }

# Create singleton pipeline
rag_pipeline = RAGPipeline()
