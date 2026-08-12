import logging
from typing import List, Dict, Any
from backend.config import settings

logger = logging.getLogger(__name__)

class RecursiveCharacterTextSplitter:
    """
    Pure Python implementation of a recursive character text splitter to avoid 
    third-party dependency issues in Python 3.14+.
    """
    def __init__(self, chunk_size: int = 4000, chunk_overlap: int = 800, separators: List[str] = None):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators or ["\n\n", "\n", " ", ""]

    def split_text(self, text: str) -> List[str]:
        return self._split_text(text, self.separators)

    def _split_text(self, text: str, separators: List[str]) -> List[str]:
        # If the text is already small enough, return it
        if len(text) <= self.chunk_size:
            return [text]

        # If no separators left, hard split the text
        if not separators:
            chunks = []
            start = 0
            while start < len(text):
                end = start + self.chunk_size
                chunks.append(text[start:end])
                start += self.chunk_size - self.chunk_overlap
            return chunks

        # Try splitting with the current separator
        separator = separators[0]
        splits = text.split(separator) if separator else list(text)
        
        # Merge splits into chunks of appropriate sizes
        chunks = []
        current_chunk_parts = []
        current_len = 0

        for part in splits:
            part_len = len(part)
            
            # If a single part is larger than chunk_size, split it recursively using next level separators
            if part_len > self.chunk_size:
                if current_chunk_parts:
                    chunks.append(separator.join(current_chunk_parts))
                    current_chunk_parts = []
                    current_len = 0
                
                sub_chunks = self._split_text(part, separators[1:])
                chunks.extend(sub_chunks)
                continue

            # Check if this part fits in the current chunk
            sep_len = len(separator) if current_chunk_parts else 0
            if current_len + sep_len + part_len <= self.chunk_size:
                current_chunk_parts.append(part)
                current_len += sep_len + part_len
            else:
                # Save the current chunk
                if current_chunk_parts:
                    chunks.append(separator.join(current_chunk_parts))
                
                # Compute overlap parts to start the next chunk
                overlap_parts = []
                overlap_len = 0
                for prev_part in reversed(current_chunk_parts):
                    p_sep_len = len(separator) if overlap_parts else 0
                    if overlap_len + p_sep_len + len(prev_part) <= self.chunk_overlap:
                        overlap_parts.insert(0, prev_part)
                        overlap_len += p_sep_len + len(prev_part)
                    else:
                        break
                
                current_chunk_parts = overlap_parts + [part]
                current_len = sum(len(p) for p in current_chunk_parts) + (len(separator) * (len(current_chunk_parts) - 1))

        if current_chunk_parts:
            chunks.append(separator.join(current_chunk_parts))

        return chunks


class DocumentChunker:
    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        self.chunk_size = chunk_size or settings.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or settings.CHUNK_OVERLAP
        
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )

    def chunk_document(self, doc_pages: List[Dict[str, Any]], doc_metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Chunks pages of a document and attaches metadata to each chunk.
        """
        chunks = []
        for page_data in doc_pages:
            text = page_data["text"]
            page_num = page_data["page"]
            
            split_texts = self.splitter.split_text(text)
            
            for index, split_text in enumerate(split_texts):
                chunk_metadata = doc_metadata.copy()
                chunk_metadata["page"] = page_num
                chunk_metadata["chunk_index"] = index
                
                chunks.append({
                    "text": split_text,
                    "metadata": chunk_metadata
                })
                
        return chunks
