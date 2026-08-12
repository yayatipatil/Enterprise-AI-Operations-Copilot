import json
import logging
import re
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional

from backend.config import settings
from backend.rag.loaders import load_document
from backend.rag.ingestion import infer_document_type
from backend.llm import get_llm_provider

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".doc", ".txt", ".md", ".markdown"}

class MCPDocumentServer:
    """
    Model Context Protocol (MCP) Document Server.
    Exposes document repository tools conforming to MCP tool specifications.
    """

    def __init__(self, kb_dir: Optional[Path] = None):
        self.kb_dir = kb_dir or settings.KNOWLEDGE_BASE_DIR

    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """
        Returns JSON-RPC / MCP compatible tool schemas.
        """
        return [
            {
                "name": "list_documents",
                "description": "Search and list available documents in the document repository.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Optional search term or filter for document discovery (e.g. 'onboarding', 'policy', 'VPN')."
                        }
                    },
                    "required": []
                }
            },
            {
                "name": "read_document",
                "description": "Read content and metadata of the latest or selected document matching a query or filename.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query_or_filename": {
                            "type": "string",
                            "description": "Document filename or search keyword (e.g. 'VPN', 'NovaTech_VPN_Setup_Guide.pdf')."
                        }
                    },
                    "required": ["query_or_filename"]
                }
            },
            {
                "name": "compare_documents",
                "description": "Compare two versions or types of a document and extract added, removed, and modified sections with executive summary.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "doc1_identifier": {
                            "type": "string",
                            "description": "First document identifier or version (e.g. 'Leave Policy 2024')."
                        },
                        "doc2_identifier": {
                            "type": "string",
                            "description": "Second document identifier or version (e.g. 'Leave Policy 2025')."
                        }
                    },
                    "required": ["doc1_identifier", "doc2_identifier"]
                }
            }
        ]

    def _scan_files(self) -> List[Dict[str, Any]]:
        """
        Internal helper to scan the physical knowledge base directory.
        """
        if not self.kb_dir.exists():
            return []

        files = []
        for path in self.kb_dir.rglob("*"):
            if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
                dept = path.parent.name
                if dept == "knowledge_base" or not dept:
                    dept = "General"
                
                doc_type = infer_document_type(path)
                mtime = path.stat().st_mtime
                
                files.append({
                    "filename": path.name,
                    "file_path": path,
                    "relative_path": str(path.relative_to(self.kb_dir)),
                    "department": dept,
                    "document_type": doc_type,
                    "size_bytes": path.stat().st_size,
                    "modified_at": datetime.fromtimestamp(mtime).isoformat()
                })
        return files

    def list_documents(self, query: str = "") -> List[Dict[str, Any]]:
        """
        MCP Tool 1: list_documents()
        Returns list of matching files with filename, document_type, and department.
        """
        all_files = self._scan_files()
        if not query or not query.strip():
            return [
                {
                    "filename": f["filename"],
                    "document_type": f["document_type"],
                    "department": f["department"]
                }
                for f in all_files
            ]

        q = query.lower().strip()
        matching = []
        for f in all_files:
            if (q in f["filename"].lower() or 
                q in f["department"].lower() or 
                q in f["document_type"].lower() or
                q in f["relative_path"].lower()):
                matching.append({
                    "filename": f["filename"],
                    "document_type": f["document_type"],
                    "department": f["department"]
                })
        return matching

    def _find_best_matching_file(self, identifier: str) -> Optional[Dict[str, Any]]:
        """
        Locates the best matching file for a given query or identifier.
        Prefers exact filename matches, or higher year/version tags, or latest modified timestamp.
        """
        all_files = self._scan_files()
        if not all_files or not identifier:
            return None

        clean_id = identifier.strip().lower()

        # 1. Exact match on filename
        for f in all_files:
            if f["filename"].lower() == clean_id:
                return f

        # 2. Token match
        tokens = [t for t in re.split(r'[\s_.-]+', clean_id) if t and t not in {"policy", "doc", "pdf", "txt", "guide"}]
        if not tokens:
            tokens = [t for t in re.split(r'[\s_.-]+', clean_id) if t]

        candidates = []
        for f in all_files:
            fn_lower = f["filename"].lower()
            rel_lower = f["relative_path"].lower()
            
            match_score = 0
            for token in tokens:
                if token in fn_lower or token in rel_lower:
                    match_score += 1

            if match_score > 0:
                year_in_id = re.search(r'\b(20\d\d)\b', clean_id)
                year_in_fn = re.search(r'\b(20\d\d)\b', fn_lower)
                
                year_bonus = 0
                if year_in_id and year_in_fn:
                    if year_in_id.group(1) == year_in_fn.group(1):
                        year_bonus = 10
                    else:
                        year_bonus = -5
                elif year_in_fn:
                    # Prefer latest year if no specific year requested
                    try:
                        year_bonus = int(year_in_fn.group(1)) - 2000
                    except Exception:
                        pass

                candidates.append((match_score + year_bonus, f))

        if not candidates:
            return None

        candidates.sort(key=lambda x: (x[0], x[1]["modified_at"]), reverse=True)
        return candidates[0][1]

    def read_document(self, query_or_filename: str) -> Dict[str, Any]:
        """
        MCP Tool 2: read_document()
        Reads latest or selected document. Preserves filename & metadata.
        """
        target = self._find_best_matching_file(query_or_filename)
        if not target:
            return {
                "found": False,
                "error": f"No document matching '{query_or_filename}' was found in repository.",
                "filename": None,
                "document_type": None,
                "department": None,
                "content": ""
            }

        try:
            pages = load_document(target["file_path"])
            full_text = "\n\n".join([f"[Page {p['page']}]\n{p['text']}" for p in pages])
            
            return {
                "found": True,
                "filename": target["filename"],
                "relative_path": target["relative_path"],
                "department": target["department"],
                "document_type": target["document_type"],
                "modified_at": target["modified_at"],
                "content": full_text,
                "page_count": len(pages)
            }
        except Exception as e:
            logger.error(f"MCP Document Server error reading {target['filename']}: {e}", exc_info=True)
            return {
                "found": False,
                "error": f"Error parsing file '{target['filename']}': {str(e)}",
                "filename": target["filename"],
                "document_type": target["document_type"],
                "department": target["department"],
                "content": ""
            }

    def compare_documents(self, doc1_identifier: str, doc2_identifier: str) -> Dict[str, Any]:
        """
        MCP Tool 3: compare_documents()
        Compares two document versions and extracts added/removed/modified sections with Gemini summary.
        """
        doc1 = self.read_document(doc1_identifier)
        doc2 = self.read_document(doc2_identifier)

        if not doc1["found"]:
            return {
                "found": False,
                "error": f"Document comparison failed: Primary document matching '{doc1_identifier}' not found in repository.",
                "doc1_name": doc1_identifier,
                "doc2_name": doc2_identifier,
                "added_sections": [],
                "removed_sections": [],
                "modified_sections": [],
                "executive_summary": f"Comparison cannot be completed because '{doc1_identifier}' was not found in the document repository."
            }

        if not doc2["found"]:
            return {
                "found": False,
                "error": f"Document comparison failed: Target document matching '{doc2_identifier}' not found in repository.",
                "doc1_name": doc1["filename"],
                "doc2_name": doc2_identifier,
                "added_sections": [],
                "removed_sections": [],
                "modified_sections": [],
                "executive_summary": f"Comparison cannot be completed because '{doc2_identifier}' was not found in the document repository."
            }

        prompt = f"""
        You are an enterprise document comparison analyst. Perform a detailed, thorough, clause-by-clause comparison between these two documents:
        
        DOCUMENT 1 (Base / Older Version): '{doc1['filename']}' (Dept: {doc1['department']}, Type: {doc1['document_type']})
        Content:
        {doc1['content']}
        
        DOCUMENT 2 (Target / Newer Version): '{doc2['filename']}' (Dept: {doc2['department']}, Type: {doc2['document_type']})
        Content:
        {doc2['content']}
        
        Instructions:
        1. Compare Document 1 vs Document 2 thoroughly based strictly on the text provided above.
        2. Be extremely specific and detailed. Include exact policy names, numbers of days/weeks, carry-over limits, rollover deadlines, and procedural changes.
        3. Identify:
           - added_sections: List each brand new policy, entitlement, section, or rule added in Document 2. Provide full detail.
           - removed_sections: List each policy, entitlement, section, or rule present in Document 1 that was removed from Document 2.
           - modified_sections: List every policy or clause where terms, numbers, days, or rules were changed between Document 1 and Document 2 (e.g., "Annual PTO changed from 18 days to 22 days", "Maternity leave expanded from 12 weeks to 16 weeks").
           - executive_summary: A comprehensive 2-3 sentence overview summarizing key operational and strategic policy shifts between the two documents.
        4. DO NOT invent or hallucinate any differences that are not supported by the document text.
        
        Return ONLY valid JSON matching this schema:
        {{
            "added_sections": ["Specific detail 1", "Specific detail 2"],
            "removed_sections": ["Specific detail 1"],
            "modified_sections": ["Specific detail 1"],
            "executive_summary": "Executive summary..."
        }}
        """

        try:
            provider = get_llm_provider()
            diff_analysis = provider.generate_json(prompt, temperature=0.1)

            if not isinstance(diff_analysis, dict):
                raise ValueError("LLM response is not a dictionary")

            return {
                "found": True,
                "doc1": {
                    "filename": doc1["filename"],
                    "department": doc1["department"],
                    "document_type": doc1["document_type"]
                },
                "doc2": {
                    "filename": doc2["filename"],
                    "department": doc2["department"],
                    "document_type": doc2["document_type"]
                },
                "added_sections": diff_analysis.get("added_sections", []),
                "removed_sections": diff_analysis.get("removed_sections", []),
                "modified_sections": diff_analysis.get("modified_sections", []),
                "executive_summary": diff_analysis.get("executive_summary", "Comparison generated successfully.")
            }
        except Exception as e:
            logger.error(f"Error during document comparison LLM generation: {e}", exc_info=True)

            # Smart line-by-line fallback text inspection
            lines1 = [l.strip() for l in doc1.get("content", "").splitlines() if l.strip() and not l.strip().startswith("[Page")]
            lines2 = [l.strip() for l in doc2.get("content", "").splitlines() if l.strip() and not l.strip().startswith("[Page")]

            added = [l for l in lines2 if l not in lines1]
            removed = [l for l in lines1 if l not in lines2]

            return {
                "found": True,
                "doc1": {"filename": doc1["filename"], "department": doc1["department"], "document_type": doc1["document_type"]},
                "doc2": {"filename": doc2["filename"], "department": doc2["department"], "document_type": doc2["document_type"]},
                "added_sections": added if added else ["No new lines added."],
                "removed_sections": removed if removed else [],
                "modified_sections": [],
                "executive_summary": f"Text comparison performed between '{doc1['filename']}' and '{doc2['filename']}'."
            }

mcp_document_server = MCPDocumentServer()
