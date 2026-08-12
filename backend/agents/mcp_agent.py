import logging
import json
import uuid
from typing import Dict, Any, List, Optional
from backend.mcp.document_server import mcp_document_server
from backend.mcp.website_connector import fetch_client_website, export_client_data_to_excel
from backend.mcp.github_connector import analyze_client_github, compare_clients_github
from backend.rag.pipeline import rag_pipeline
from backend.llm import get_llm_provider

logger = logging.getLogger(__name__)

MCP_ROUTER_INSTRUCTION = """
You are the Chief Enterprise Operations Coordinator.
Analyze the user's request and classify which MCP Tool should be invoked.

Available MCP Tools:
1. fetch_client_website: Used when the user asks to analyze, summarize, or query a registered enterprise client's public website (e.g. "Analyze Microsoft's website", "What services does Infosys provide?", "Summarize IBM's business offerings").
2. export_client_data_to_excel: Used when the user asks to export or save a client's website information into an Excel file or report (e.g. "Export Microsoft's website information to Excel", "Save Infosys analysis as Excel").
3. list_documents: Used when the user asks to search, discover, list, or find available local repository documents (e.g. "What onboarding documents are available?", "List all IT policies").
4. read_document: Used when the user asks to read, explain, or query a specific document using local repository files.
5. compare_documents: Used when the user asks to compare two versions, years, or policies of local documents.
6. analyze_client_github: Used when the user asks to analyze, query, or audit an enterprise client's GitHub developer ecosystem, open-source repositories, or technology stack (e.g. "Analyze Microsoft's GitHub organization", "Audit Google's GitHub repos").
7. compare_clients_github: Used when the user asks to compare multiple enterprise client GitHub organizations side by side (e.g. "Compare Microsoft and Google GitHub", "Which company has the strongest cloud ecosystem?", "Compare Kubernetes and HashiCorp").

Respond ONLY with a valid JSON object matching this schema:
{
  "selected_tool": "fetch_client_website" | "export_client_data_to_excel" | "list_documents" | "read_document" | "compare_documents" | "analyze_client_github" | "compare_clients_github",
  "client_name": "client name if tool is fetch_client_website, export_client_data_to_excel, or analyze_client_github",
  "client_names": ["list of client names if tool is compare_clients_github"],
  "search_query": "search query or filter keyword for list_documents/read_document",
  "doc1_identifier": "first document name/version for compare_documents",
  "doc2_identifier": "second document name/version for compare_documents",
  "reasoning": "brief justification"
}
"""

def execute_mcp_workflow(message: str, run_id: Optional[str] = None) -> Dict[str, Any]:
    """
    Executes an MCP Workflow (Document Server & Client Website Connector).
    """
    run_id = run_id or f"mcp_run_{uuid.uuid4().hex[:12]}"
    logs = [{
        "message": f"Initializing MCP Operations session {run_id}...",
        "level": "info"
    }]

    logger.info(f"MCP Workflow [{run_id}]: Processing message: '{message}'")

    selected_tool = "list_documents"
    search_query = message
    client_name = ""
    doc1_id = ""
    doc2_id = ""

    # Heuristic checks
    msg_lower = message.lower()
    if "github" in msg_lower or "repository" in msg_lower or "open source" in msg_lower:
        if "compare" in msg_lower or " vs " in msg_lower or "versus" in msg_lower:
            selected_tool = "compare_clients_github"
            c_list = []
            for candidate in ["microsoft", "google", "ibm", "netflix", "red hat", "redhat", "kubernetes", "hashicorp", "grafana"]:
                if candidate in msg_lower:
                    c_list.append(candidate.title())
            client_names = c_list if c_list else ["Microsoft", "Google"]
        else:
            selected_tool = "analyze_client_github"
            for candidate in ["microsoft", "google", "ibm", "netflix", "red hat", "redhat", "kubernetes", "hashicorp", "grafana"]:
                if candidate in msg_lower:
                    client_name = candidate.title()
                    break
    elif ("export" in msg_lower or "save" in msg_lower) and ("excel" in msg_lower or "xlsx" in msg_lower or "report" in msg_lower):
        selected_tool = "export_client_data_to_excel"
        for candidate in ["microsoft", "ibm", "tcs", "tata consultancy services", "infosys", "wipro", "accenture", "capgemini", "cognizant"]:
            if candidate in msg_lower:
                client_name = candidate.title() if candidate != "tcs" else "TCS"
                break
    elif ("website" in msg_lower or "services" in msg_lower or "overview" in msg_lower or "analyze" in msg_lower or "summarize" in msg_lower or "provide" in msg_lower) and any(c in msg_lower for c in ["microsoft", "ibm", "tcs", "infosys", "wipro", "accenture", "capgemini", "cognizant"]):
        selected_tool = "fetch_client_website"
        for candidate in ["microsoft", "ibm", "tcs", "tata consultancy services", "infosys", "wipro", "accenture", "capgemini", "cognizant"]:
            if candidate in msg_lower:
                client_name = candidate.title() if candidate != "tcs" else "TCS"
                break
    elif "compare" in msg_lower or "difference" in msg_lower or "versus" in msg_lower or " vs " in msg_lower:
        selected_tool = "compare_documents"
    elif "list" in msg_lower or "available" in msg_lower or "what documents" in msg_lower:
        selected_tool = "list_documents"
    elif "latest" in msg_lower or "read" in msg_lower or "explain" in msg_lower:
        selected_tool = "read_document"

    try:
        provider = get_llm_provider()
        intent_res = provider.generate_json(
            f"Analyze user request: '{message}'",
            system_instruction=MCP_ROUTER_INSTRUCTION,
            temperature=0.1
        )
        if isinstance(intent_res, dict) and "selected_tool" in intent_res:
            selected_tool = intent_res.get("selected_tool", selected_tool)
            client_name = intent_res.get("client_name", client_name)
            search_query = intent_res.get("search_query", search_query)
            doc1_id = intent_res.get("doc1_identifier", "")
            doc2_id = intent_res.get("doc2_identifier", "")
    except Exception as e:
        logger.warning(f"MCP Router fallback to heuristic: {e}")

    logs.append({
        "message": f"Supervisor selected MCP Tool: '{selected_tool}'.",
        "level": "info"
    })

    documents = []
    sources = []
    answer = ""
    generated_file = None

    if selected_tool == "fetch_client_website":
        target_client = client_name or search_query
        logs.append({
            "message": f"Calling MCP Tool fetch_client_website(client_name='{target_client}')...",
            "level": "tool"
        })
        web_res = fetch_client_website(client_name=target_client)
        if not web_res.get("found"):
            answer = web_res.get("error", f"Client '{target_client}' not found.")
            logs.append({"message": f"Website retrieval failed: {answer}", "level": "warning"})
        else:
            c_full_name = web_res["client_name"]
            sources = [{
                "file_name": web_res.get("page_title", c_full_name),
                "department": web_res.get("industry", "Technology"),
                "document_type": "Website Homepage",
                "page": 1,
                "url": web_res.get("website")
            }]
            documents = [{
                "filename": f"{c_full_name} Website",
                "document_type": "Client Website",
                "department": web_res.get("industry")
            }]

            services_str = ", ".join(web_res.get("services", [])) if isinstance(web_res.get("services"), list) else str(web_res.get("services"))
            offerings_str = ", ".join(web_res.get("key_business_offerings", [])) if isinstance(web_res.get("key_business_offerings"), list) else str(web_res.get("key_business_offerings"))

            answer_parts = [
                f"### {c_full_name} Website Analysis",
                f"**Website**: [{web_res.get('website')}]({web_res.get('website')}) | **Industry**: {web_res.get('industry')}\n",
                f"**Company Overview**:\n{web_res.get('company_overview')}\n",
                f"**Core Services**:\n{services_str}\n",
                f"**Key Offerings**:\n{offerings_str}\n",
                f"**AI Executive Summary**:\n{web_res.get('summary')}"
            ]
            answer = "\n".join(answer_parts)
            logs.append({"message": f"Successfully analyzed {c_full_name} website via MCP Website Connector.", "level": "success"})

    elif selected_tool == "export_client_data_to_excel":
        target_client = client_name or search_query
        logs.append({
            "message": f"Calling MCP Website Connector + Excel Export for '{target_client}'...",
            "level": "tool"
        })
        web_res = fetch_client_website(client_name=target_client)
        if not web_res.get("found"):
            answer = web_res.get("error", f"Client '{target_client}' not found in database.")
            logs.append({"message": f"Excel export aborted: {answer}", "level": "warning"})
        else:
            excel_res = export_client_data_to_excel(client_name=target_client, website_data=web_res)
            if excel_res.get("status") == "success":
                f_name = excel_res["file_name"]
                d_path = excel_res["download_path"]
                rows = excel_res["rows_exported"]
                generated_file = {
                    "filename": f_name,
                    "download_path": d_path,
                    "rows_exported": rows
                }
                answer = f"Successfully extracted website information for **{web_res['client_name']}** and exported **{rows} rows** to Excel report: [{f_name}]({d_path})."
                logs.append({"message": f"Exported {rows} rows to {f_name} via openpyxl.", "level": "success"})
            else:
                answer = f"Excel export failed: {excel_res.get('error')}"
                logs.append({"message": answer, "level": "error"})

    elif selected_tool == "list_documents":
        logs.append({
            "message": f"Calling MCP Tool list_documents(query='{search_query}')...",
            "level": "tool"
        })
        matching_docs = mcp_document_server.list_documents(query=search_query)
        documents = matching_docs

        if not matching_docs:
            answer = f"No documents matching '{search_query}' were found in the document repository."
            logs.append({"message": "No matching documents found.", "level": "warning"})
        else:
            sources = [{
                "file_name": doc["filename"],
                "department": doc["department"],
                "document_type": doc["document_type"],
                "page": 1
            } for doc in matching_docs]

            doc_bullets = "\n".join([
                f"- **{doc['filename']}** (Department: {doc['department']}, Type: {doc['document_type']})"
                for doc in matching_docs
            ])

            answer_prompt = f"""
            The user asked: '{message}'
            Matching documents found in the enterprise repository:
            {doc_bullets}

            Formulate a helpful response summarizing the available documents.
            """
            try:
                provider = get_llm_provider()
                answer = provider.generate(answer_prompt, temperature=0.1)
            except Exception:
                answer = f"The following documents are available in the repository matching your query:\n\n{doc_bullets}"

            logs.append({"message": f"Discovered {len(matching_docs)} matching documents via MCP.", "level": "success"})

    elif selected_tool == "read_document":
        logs.append({
            "message": f"Calling MCP Tool read_document(query_or_filename='{search_query}')...",
            "level": "tool"
        })
        doc_result = mcp_document_server.read_document(query_or_filename=search_query)

        if not doc_result.get("found"):
            answer = doc_result.get("error", f"No document matching '{search_query}' was found.")
            logs.append({"message": f"Document read failed: {answer}", "level": "warning"})
        else:
            filename = doc_result["filename"]
            department = doc_result["department"]
            doc_type = doc_result["document_type"]
            content = doc_result["content"]

            documents = [{
                "filename": filename,
                "relative_path": doc_result["relative_path"],
                "department": department,
                "document_type": doc_type,
                "modified_at": doc_result["modified_at"],
                "page_count": doc_result.get("page_count", 1)
            }]

            sources = [{
                "file_name": filename,
                "department": department,
                "document_type": doc_type,
                "page": 1
            }]

            logs.append({
                "message": f"Successfully retrieved document '{filename}' via MCP. Routing content to RAG pipeline...",
                "level": "success"
            })

            rag_prompt = f"""
            Answer the user request strictly using the provided document content.
            
            Document: '{filename}' (Department: {department}, Type: {doc_type})
            
            Content:
            {content[:12000]}
            
            User Request: '{message}'
            """
            try:
                provider = get_llm_provider()
                answer = provider.generate(
                    rag_prompt,
                    system_instruction="You are an AI assistant. Provide a clear, grounded answer using the provided document. Include citations referencing the source document.",
                    temperature=0.1
                )
            except Exception as e:
                answer = f"Content extracted from {filename}:\n\n{content[:2000]}..."

    elif selected_tool == "compare_documents":
        if not doc1_id or not doc2_id:
            parts = message.replace("Compare", "").replace("compare", "").split(" and ")
            if len(parts) >= 2:
                doc1_id = parts[0].strip()
                doc2_id = parts[1].strip()
            else:
                doc1_id = "Leave Policy 2024"
                doc2_id = "Leave Policy 2025"

        logs.append({
            "message": f"Calling MCP Tool compare_documents(doc1='{doc1_id}', doc2='{doc2_id}')...",
            "level": "tool"
        })

        comp_result = mcp_document_server.compare_documents(doc1_identifier=doc1_id, doc2_identifier=doc2_id)

        if not comp_result.get("found", True):
            answer = comp_result.get("error", "Document comparison failed due to missing document.")
            logs.append({"message": f"Comparison failed: {answer}", "level": "warning"})
        else:
            doc1_meta = comp_result.get("doc1", {})
            doc2_meta = comp_result.get("doc2", {})

            documents = [
                {"filename": doc1_meta.get("filename", doc1_id), "department": doc1_meta.get("department", "HR")},
                {"filename": doc2_meta.get("filename", doc2_id), "department": doc2_meta.get("department", "HR")}
            ]

            sources = [
                {"file_name": doc1_meta.get("filename", doc1_id), "department": doc1_meta.get("department", "HR"), "page": 1},
                {"file_name": doc2_meta.get("filename", doc2_id), "department": doc2_meta.get("department", "HR"), "page": 1}
            ]

            exec_summary = comp_result.get("executive_summary", "")
            added = comp_result.get("added_sections", [])
            removed = comp_result.get("removed_sections", [])
            modified = comp_result.get("modified_sections", [])

            formatted_answer_parts = [
                f"### Executive Summary\n{exec_summary}\n",
                "### Detailed Document Differences\n"
            ]

            if added:
                formatted_answer_parts.append("**Added Sections / Provisions:**")
                for item in added:
                    formatted_answer_parts.append(f"- {item}")
                formatted_answer_parts.append("")

            if removed:
                formatted_answer_parts.append("**Removed Sections / Provisions:**")
                for item in removed:
                    formatted_answer_parts.append(f"- {item}")
                formatted_answer_parts.append("")

            if modified:
                formatted_answer_parts.append("**Modified / Updated Sections:**")
                for item in modified:
                    formatted_answer_parts.append(f"- {item}")
                formatted_answer_parts.append("")

            answer = "\n".join(formatted_answer_parts)
            logs.append({
                "message": f"Document comparison completed for '{doc1_meta.get('filename')}' and '{doc2_meta.get('filename')}'.",
                "level": "success"
            })

    elif selected_tool == "analyze_client_github":
        target_client = client_name or search_query
        logs.append({
            "message": f"Calling MCP Tool analyze_client_github(client_name='{target_client}')...",
            "level": "tool"
        })
        gh_res = analyze_client_github(client_name=target_client)
        if gh_res.get("status") != "success":
            answer = gh_res.get("error", f"GitHub analysis for '{target_client}' failed.")
            logs.append({"message": answer, "level": "warning"})
        else:
            org = gh_res["organization"]
            ana = gh_res["gemini_analysis"]
            act = gh_res["activity_summary"]
            c_name = gh_res["client_name"]

            sources = [{
                "file_name": f"{c_name} GitHub Org",
                "department": org.get("industry", "Technology"),
                "document_type": "GitHub Developer Ecosystem",
                "page": 1,
                "url": org.get("company_website")
            }]
            documents = [{
                "filename": f"{c_name} GitHub Ecosystem",
                "document_type": "GitHub Ecosystem",
                "department": org.get("industry")
            }]

            answer_parts = [
                f"### {c_name} Developer Ecosystem Analysis (GitHub)",
                f"**Organization**: [{org['organization_name']}](https://github.com/{org['github_organization']}) | **Public Repos**: {org['public_repos']} | **Followers**: {org['followers']}\n",
                f"**Technical Summary**:\n{ana['technical_summary']}\n",
                f"**Open Source Maturity Rating**: `{ana['open_source_maturity']['rating']}`",
                f"*{ana['open_source_maturity']['reasoning']}*\n",
                f"**Dominant Technologies**: {', '.join(ana['dominant_technologies'])}\n",
                f"**Engineering Focus**: {', '.join(ana['engineering_focus'])}\n",
                f"**Active Innovation Areas**:\n" + "\n".join([f"- {item}" for item in ana['innovation_areas']]) + "\n",
                f"**Enterprise Collaboration Opportunities**:\n" + "\n".join([f"- {item}" for item in ana['collaboration_opportunities']])
            ]
            answer = "\n".join(answer_parts)
            logs.append({"message": f"Successfully analyzed {c_name} GitHub ecosystem via MCP.", "level": "success"})

    elif selected_tool == "compare_clients_github":
        if not client_names or not isinstance(client_names, list):
            client_names = ["Microsoft", "Google"]
        logs.append({
            "message": f"Calling MCP Tool compare_clients_github(client_names={client_names})...",
            "level": "tool"
        })
        comp_res = compare_clients_github(client_names=client_names)
        if comp_res.get("status") != "success":
            answer = comp_res.get("error", "Multi-client GitHub comparison failed.")
            logs.append({"message": answer, "level": "warning"})
        else:
            insights = comp_res["comparison_insights"]
            matrix = comp_res["comparison_matrix"]

            for m in matrix:
                sources.append({
                    "file_name": f"{m['client_name']} GitHub",
                    "department": "Developer Ecosystem",
                    "page": 1
                })
                documents.append({
                    "filename": f"{m['client_name']} GitHub Ecosystem",
                    "document_type": "GitHub Comparison"
                })

            answer_parts = [
                "### Multi-Client Developer Ecosystem Comparison\n",
                f"**Executive Summary**:\n{insights['executive_comparison_summary']}\n",
                f"☁️ **Cloud Infrastructure Leader**: {insights['cloud_leader']}\n",
                f"🤖 **AI & ML Leader**: {insights['ai_leader']}\n",
                f"🌐 **Open Source Leader**: {insights['open_source_leader']}\n",
                "**Key Differentiators**:\n" + "\n".join([f"- {d}" for d in insights.get('key_differentiators', [])]) + "\n",
                "**Strategic Recommendations**:\n" + "\n".join([f"- {r}" for r in insights.get('strategic_recommendations', [])])
            ]
            answer = "\n".join(answer_parts)
            logs.append({"message": f"Successfully compared {len(matrix)} client GitHub ecosystems via MCP.", "level": "success"})

    res_dict = {
        "run_id": run_id,
        "selected_tool": selected_tool,
        "documents": documents,
        "answer": answer,
        "sources": sources,
        "status": "completed",
        "logs": logs
    }
    if generated_file:
        res_dict["generated_file"] = generated_file
    return res_dict
