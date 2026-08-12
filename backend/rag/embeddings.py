import logging
from typing import List
from sentence_transformers import SentenceTransformer
from chromadb.api.types import EmbeddingFunction, Documents, Embeddings

logger = logging.getLogger(__name__)

class LocalEmbeddingsProvider:
    """
    Standalone Local Embedding Provider using SentenceTransformers.
    """
    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        logger.info(f"Loading local embedding model: {model_name}...")
        try:
            self.model = SentenceTransformer(model_name)
            logger.info("Local embedding model loaded successfully.")
        except Exception as e:
            logger.error(f"Failed to load sentence-transformers model: {e}", exc_info=True)
            raise RuntimeError(f"Embedding model loading failed: {str(e)}")

    def embed_query(self, text: str) -> List[float]:
        """
        Embed a single query string.
        """
        return self.model.encode(text, convert_to_numpy=True).tolist()

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """
        Embed a list of document chunks.
        """
        return self.model.encode(texts, convert_to_numpy=True).tolist()


class ChromaEmbeddingFunction(EmbeddingFunction):
    """
    Chroma-compatible embedding function wrapping our LocalEmbeddingsProvider.
    """
    def __init__(self, provider: LocalEmbeddingsProvider):
        self.provider = provider

    def __call__(self, input: Documents) -> Embeddings:
        # Chroma passes a list of texts (Documents) and expects a list of embeddings (Embeddings)
        return self.provider.embed_documents(list(input))
