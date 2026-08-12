import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
import chromadb
from backend.config import settings
from backend.rag.embeddings import LocalEmbeddingsProvider, ChromaEmbeddingFunction

logger = logging.getLogger(__name__)

class VectorStoreManager:
    def __init__(self, collection_name: str = "enterprise_knowledge"):
        self.collection_name = collection_name
        self.client = None
        self.collection = None
        self.embeddings_provider = None
        self.initialized = False

    def initialize(self):
        """
        Initializes the Chroma Persistent Client and gets/creates the collection.
        This is deferred to avoid loading the embedding model immediately on import.
        """
        if self.initialized:
            return
            
        try:
            # Ensure Chroma DB path exists
            settings.CHROMA_DB_PATH.mkdir(parents=True, exist_ok=True)
            
            # Initialize persistent client
            self.client = chromadb.PersistentClient(path=str(settings.CHROMA_DB_PATH))
            
            # Load embeddings model
            self.embeddings_provider = LocalEmbeddingsProvider()
            chroma_emb_fn = ChromaEmbeddingFunction(self.embeddings_provider)
            
            # Get or create collection
            self.collection = self.client.get_or_create_collection(
                name=self.collection_name,
                embedding_function=chroma_emb_fn
            )
            self.initialized = True
            logger.info(f"Vector Store Manager initialized. Collection: {self.collection_name}")
        except Exception as e:
            logger.error(f"Failed to initialize Vector Store: {e}", exc_info=True)
            raise RuntimeError(f"ChromaDB initialization failed: {str(e)}")

    def add_chunks(self, chunks: List[Dict[str, Any]]):
        """
        Adds text chunks to the vector database.
        
        chunks: List of {"text": str, "metadata": Dict[str, Any]}
        """
        self.initialize()
        if not chunks:
            logger.warning("No chunks provided to add.")
            return

        documents = []
        metadatas = []
        ids = []

        for i, chunk in enumerate(chunks):
            documents.append(chunk["text"])
            
            # ChromaDB metadata must have string, int, float or bool values
            # Flatten or clean metadata if needed
            meta = chunk["metadata"]
            cleaned_meta = {}
            for k, v in meta.items():
                if isinstance(v, (str, int, float, bool)):
                    cleaned_meta[k] = v
                elif v is None:
                    cleaned_meta[k] = "N/A"
                else:
                    cleaned_meta[k] = str(v)
            
            metadatas.append(cleaned_meta)
            
            # Generate a unique ID based on file name, page, and chunk index
            file_name = cleaned_meta.get("file_name", "doc")
            page = cleaned_meta.get("page", 1)
            chunk_idx = cleaned_meta.get("chunk_index", i)
            ids.append(f"{file_name}_page{page}_chunk{chunk_idx}")

        try:
            self.collection.add(
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            logger.info(f"Successfully added {len(chunks)} chunks to vector store.")
        except Exception as e:
            logger.error(f"Error adding chunks to Chroma: {e}", exc_info=True)
            raise RuntimeError(f"Failed to index chunks: {str(e)}")

    def query(self, 
              query_text: str, 
              top_k: int = None, 
              where_filter: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Queries the vector store for semantic matches.
        """
        self.initialize()
        k = top_k or settings.RETRIEVAL_TOP_K
        try:
            results = self.collection.query(
                query_texts=[query_text],
                n_results=k,
                where=where_filter
            )
            
            # Parse response into convenient list of dicts
            parsed_results = []
            if results and results.get("documents"):
                documents = results["documents"][0]
                metadatas = results["metadatas"][0]
                distances = results["distances"][0] if "distances" in results else [0.0] * len(documents)
                ids = results["ids"][0]
                
                for doc, meta, dist, doc_id in zip(documents, metadatas, distances, ids):
                    parsed_results.append({
                        "id": doc_id,
                        "text": doc,
                        "metadata": meta,
                        "distance": float(dist)
                    })
            return parsed_results
        except Exception as e:
            logger.error(f"Error querying Chroma: {e}", exc_info=True)
            raise RuntimeError(f"Failed to retrieve contexts: {str(e)}")

    def clear_collection(self):
        """
        Clears the collection contents.
        """
        self.initialize()
        try:
            # We delete all items by targetting all IDs or recreate collection
            self.client.delete_collection(self.collection_name)
            chroma_emb_fn = ChromaEmbeddingFunction(self.embeddings_provider)
            self.collection = self.client.create_collection(
                name=self.collection_name,
                embedding_function=chroma_emb_fn
            )
            logger.info("Collection cleared.")
        except Exception as e:
            logger.error(f"Error clearing Chroma collection: {e}", exc_info=True)
            raise RuntimeError(f"Failed to clear collection: {str(e)}")

    def count(self) -> int:
        """
        Returns number of documents in collection.
        """
        self.initialize()
        try:
            return self.collection.count()
        except Exception as e:
            logger.error(f"Error counting collection: {e}", exc_info=True)
            return 0

    def get_indexed_documents(self) -> List[Dict[str, Any]]:
        """
        Extracts list of unique documents already indexed in vector database.
        """
        self.initialize()
        try:
            # We fetch all metadatas in collection
            results = self.collection.get(include=["metadatas"])
            if not results or not results.get("metadatas"):
                return []
            
            docs = {}
            for meta in results["metadatas"]:
                if not meta:
                    continue
                file_name = meta.get("file_name", "Unknown")
                department = meta.get("department", "Unknown")
                doc_type = meta.get("document_type", "Unknown")
                
                if file_name not in docs:
                    docs[file_name] = {
                        "file_name": file_name,
                        "department": department,
                        "document_type": doc_type,
                        "chunks_count": 0
                    }
                docs[file_name]["chunks_count"] += 1
                
            return list(docs.values())
        except Exception as e:
            logger.error(f"Error getting indexed documents: {e}", exc_info=True)
            return []

# Create singleton vector store manager
vector_store = VectorStoreManager()
