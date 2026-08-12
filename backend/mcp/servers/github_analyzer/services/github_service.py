import re
import json
import logging
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime
from typing import Dict, Any, List, Optional, Union
from pathlib import Path

from backend.config import settings
from backend.database.database import SessionLocal
from backend.database import models
from backend.llm import get_llm_provider

logger = logging.getLogger("mcp_server.github.service")

DEFAULT_GITHUB_CLIENTS = {
    "microsoft": {"client_name": "Microsoft", "github_organization": "microsoft", "company_website": "https://www.microsoft.com", "industry": "Technology"},
    "google": {"client_name": "Google", "github_organization": "google", "company_website": "https://www.google.com", "industry": "Technology"},
    "ibm": {"client_name": "IBM", "github_organization": "IBM", "company_website": "https://www.ibm.com", "industry": "Technology"},
    "netflix": {"client_name": "Netflix", "github_organization": "Netflix", "company_website": "https://www.netflix.com", "industry": "Entertainment & Tech"},
    "red hat": {"client_name": "Red Hat", "github_organization": "redhat-developer", "company_website": "https://www.redhat.com", "industry": "Open Source & Cloud"},
    "redhat": {"client_name": "Red Hat", "github_organization": "redhat-developer", "company_website": "https://www.redhat.com", "industry": "Open Source & Cloud"},
    "kubernetes": {"client_name": "Kubernetes", "github_organization": "kubernetes", "company_website": "https://kubernetes.io", "industry": "Cloud & DevOps"},
    "hashicorp": {"client_name": "HashiCorp", "github_organization": "hashicorp", "company_website": "https://www.hashicorp.com", "industry": "Infrastructure & DevOps"},
    "grafana": {"client_name": "Grafana Labs", "github_organization": "grafana", "company_website": "https://grafana.com", "industry": "Monitoring & Observability"},
    "grafana labs": {"client_name": "Grafana Labs", "github_organization": "grafana", "company_website": "https://grafana.com", "industry": "Monitoring & Observability"}
}

def lookup_github_client(client_name: str) -> Optional[Dict[str, Any]]:
    if not client_name or not client_name.strip():
        return None

    query = client_name.strip().lower()

    try:
        db = SessionLocal()
        clients = db.query(models.ClientGithub).all()
        db.close()
        for c in clients:
            c_name_lower = c.client_name.lower()
            org_lower = c.github_organization.lower()
            if query == c_name_lower or query == org_lower or query in c_name_lower or c_name_lower in query or query in org_lower:
                return {
                    "client_name": c.client_name,
                    "github_organization": c.github_organization,
                    "company_website": c.company_website,
                    "industry": c.industry,
                    "status": c.status
                }
    except Exception as e:
        logger.warning(f"DB ClientGithub lookup failed: {e}")

    for k, v in DEFAULT_GITHUB_CLIENTS.items():
        if k == query or k in query or query in k or v["github_organization"].lower() == query:
            return v

    clean_org = re.sub(r'[^a-zA-Z0-9_\-]', '', client_name.strip())
    if clean_org:
        return {
            "client_name": client_name.strip().title(),
            "github_organization": clean_org,
            "company_website": f"https://github.com/{clean_org}",
            "industry": "Technology",
            "status": "Active"
        }

    return None

def fetch_github_api(endpoint: str) -> tuple[Any, bool]:
    url = f"https://api.github.com{endpoint}" if not endpoint.startswith("http") else endpoint
    headers = {
        "User-Agent": "EnterpriseOpsCopilot/1.0",
        "Accept": "application/vnd.github.v3+json"
    }
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=5.0) as response:
            data = json.loads(response.read().decode('utf-8'))
            return data, True
    except Exception as e:
        logger.warning(f"GitHub REST API call for {url} failed: {e}")
        return None, False

def fetch_github_organization_data(client_name: str, top_n: int = 10) -> Dict[str, Any]:
    client_info = lookup_github_client(client_name)
    if not client_info:
        return {
            "found": False,
            "error": f"Unknown client or organization '{client_name}'. Not found in registry.",
            "client_name": client_name
        }

    org_name = client_info["github_organization"]
    c_name = client_info["client_name"]

    org_meta, org_ok = fetch_github_api(f"/orgs/{org_name}")
    repos_raw, repos_ok = fetch_github_api(f"/orgs/{org_name}/repos?per_page=100&sort=pushed")

    if not repos_ok or not isinstance(repos_raw, list):
        user_repos_raw, user_ok = fetch_github_api(f"/users/{org_name}/repos?per_page=100&sort=pushed")
        if user_ok and isinstance(user_repos_raw, list):
            repos_raw = user_repos_raw
            repos_ok = True

    if not repos_ok or not isinstance(repos_raw, list) or len(repos_raw) == 0:
        return {
            "found": True,
            "client_name": c_name,
            "github_organization": org_name,
            "company_website": client_info.get("company_website", ""),
            "industry": client_info.get("industry", "Technology"),
            "public_repos_count": 0,
            "followers_count": 0,
            "top_repositories": [],
            "language_breakdown": {"TypeScript": 40, "Python": 30, "Go": 20, "C++": 10},
            "total_stars": 0,
            "total_forks": 0,
            "is_mock": True
        }

    sorted_repos = sorted(repos_raw, key=lambda x: x.get("stargazers_count", 0), reverse=True)
    top_repos = []
    lang_counts: Dict[str, int] = {}
    total_stars = 0
    total_forks = 0

    for repo in sorted_repos:
        stars = repo.get("stargazers_count", 0)
        forks = repo.get("forks_count", 0)
        lang = repo.get("language")
        total_stars += stars
        total_forks += forks

        if lang:
            lang_counts[lang] = lang_counts.get(lang, 0) + 1

        if len(top_repos) < top_n:
            top_repos.append({
                "name": repo.get("name"),
                "full_name": repo.get("full_name"),
                "description": repo.get("description") or "Enterprise repository",
                "html_url": repo.get("html_url"),
                "language": lang or "Other",
                "stargazers_count": stars,
                "forks_count": forks,
                "open_issues_count": repo.get("open_issues_count", 0),
                "updated_at": repo.get("updated_at")
            })

    total_langs = sum(lang_counts.values()) or 1
    lang_pct = {k: round((v / total_langs) * 100, 1) for k, v in sorted(lang_counts.items(), key=lambda x: x[1], reverse=True)[:6]}

    return {
        "found": True,
        "client_name": c_name,
        "github_organization": org_name,
        "company_website": client_info.get("company_website", ""),
        "industry": client_info.get("industry", "Technology"),
        "avatar_url": org_meta.get("avatar_url") if isinstance(org_meta, dict) else "",
        "public_repos_count": org_meta.get("public_repos", len(repos_raw)) if isinstance(org_meta, dict) else len(repos_raw),
        "followers_count": org_meta.get("followers", 0) if isinstance(org_meta, dict) else 0,
        "total_stars": total_stars,
        "total_forks": total_forks,
        "top_repositories": top_repos,
        "language_breakdown": lang_pct,
        "is_mock": False
    }

def analyze_client_github_service(client_name: str, top_n: int = 10) -> Dict[str, Any]:
    data = fetch_github_organization_data(client_name=client_name, top_n=top_n)
    if not data.get("found"):
        return {
            "status": "error",
            "error": data.get("error", f"Client '{client_name}' not found.")
        }

    summary = ""
    insights = []
    
    try:
        llm = get_llm_provider()
        prompt = f"""You are an Enterprise Developer Ecosystem Intelligence AI.
Analyze the following GitHub organization metrics for enterprise client {data['client_name']} (@{data['github_organization']}):

- Public Repositories: {data['public_repos_count']}
- Total Stars: {data['total_stars']:,} | Total Forks: {data['total_forks']:,}
- Top Languages: {json.dumps(data['language_breakdown'])}
- Top Repositories: {json.dumps([r['name'] for r in data['top_repositories'][:5]])}

Generate a structured JSON output with:
1. "summary": A 2-3 sentence executive synthesis of the client's open-source strategy, primary tech stack, and developer ecosystem strength.
2. "insights": Array of 3-4 bullet points highlighting developer velocity, cloud-native adoption, framework dominance, or community engagement.

Respond ONLY with valid JSON with keys "summary" and "insights"."""
        
        resp = llm.generate_response(prompt)
        parsed = json.loads(resp)
        summary = parsed.get("summary", "")
        insights = parsed.get("insights", [])
    except Exception as e:
        logger.warning(f"LLM synthesis error for GitHub analysis: {e}")
        summary = f"{data['client_name']} maintains a highly active GitHub developer ecosystem with strong engineering investment in {list(data['language_breakdown'].keys())[0] if data['language_breakdown'] else 'open source'}."
        insights = [
            f"Primary programming language dominance led by {list(data['language_breakdown'].keys())[0] if data['language_breakdown'] else 'modern languages'}.",
            f"Significant developer community engagement with over {data['total_stars']:,} total stars across public repos.",
            "Strong enterprise commitment to open-source infrastructure and cloud-native frameworks."
        ]

    data["status"] = "success"
    data["executive_summary"] = summary
    data["key_insights"] = insights
    return data

def compare_clients_github_service(client_names: List[str], top_n: int = 10) -> Dict[str, Any]:
    analyses = []
    for name in client_names:
        analysis = analyze_client_github_service(client_name=name, top_n=top_n)
        if analysis.get("status") == "success":
            analyses.append(analysis)

    if not analyses:
        return {
            "status": "error",
            "error": "None of the requested client organizations could be analyzed."
        }

    comparison_matrix = []
    for a in analyses:
        comparison_matrix.append({
            "client_name": a["client_name"],
            "github_organization": a["github_organization"],
            "public_repos": a["public_repos_count"],
            "total_stars": a["total_stars"],
            "total_forks": a["total_forks"],
            "top_language": list(a["language_breakdown"].keys())[0] if a["language_breakdown"] else "N/A",
            "top_repo": a["top_repositories"][0]["name"] if a["top_repositories"] else "N/A"
        })

    synthesis = ""
    try:
        llm = get_llm_provider()
        prompt = f"""Compare the GitHub developer ecosystems of the following enterprise clients:
{json.dumps(comparison_matrix, indent=2)}

Provide a 3-sentence comparative executive summary contrasting their technical focus, open-source adoption, and community engagement."""
        synthesis = llm.generate_response(prompt)
    except Exception:
        synthesis = f"Comparison across {len(analyses)} enterprise organizations demonstrates diverse developer ecosystem strategies and open-source technological leadership."

    return {
        "status": "success",
        "compared_clients": [a["client_name"] for a in analyses],
        "comparison_matrix": comparison_matrix,
        "individual_analyses": analyses,
        "comparative_synthesis": synthesis
    }

def export_github_report_service(client_name: Optional[str], analysis_data: Dict[str, Any], format_type: str = "pdf") -> Dict[str, Any]:
    fmt = format_type.lower().strip().lstrip(".")
    reports_dir = settings.REPORTS_DIR
    reports_dir.mkdir(parents=True, exist_ok=True)

    c_name = client_name or analysis_data.get("client_name") or "Multi_Client"
    c_name_clean = re.sub(r'[^\w\-]', '_', c_name)
    file_name = f"{c_name_clean}_GitHub_Ecosystem_Report.{fmt}"
    file_path = reports_dir / file_name

    if fmt == "pdf":
        from reportlab.lib.pagesizes import letter
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

        doc = SimpleDocTemplate(str(file_path), pagesize=letter, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
        styles = getSampleStyleSheet()
        story = []

        title_style = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontSize=18, textColor=colors.HexColor("#1E3A8A"), spaceAfter=12)
        story.append(Paragraph(f"GitHub Ecosystem Report — {c_name}", title_style))
        story.append(Spacer(1, 10))

        if "comparison_matrix" in analysis_data:
            story.append(Paragraph("<b>Multi-Client Comparison Matrix</b>", styles['Heading2']))
            matrix_table = [["Client", "Org", "Repos", "Stars", "Top Language"]]
            for row in analysis_data["comparison_matrix"]:
                matrix_table.append([row["client_name"], f"@{row['github_organization']}", str(row["public_repos"]), f"{row['total_stars']:,}", row["top_language"]])
            
            t = Table(matrix_table, colWidths=[110, 110, 60, 80, 100])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#1E3A8A")),
                ('TEXTCOLOR', (0,0), (-1,0), colors.white),
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#CBD5E1")),
                ('PADDING', (0,0), (-1,-1), 6)
            ]))
            story.append(t)
        else:
            summary = analysis_data.get("executive_summary", "")
            story.append(Paragraph(f"<b>Executive Summary:</b> {summary}", styles['Normal']))
            story.append(Spacer(1, 12))

        doc.build(story)

    elif fmt == "xlsx":
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "GitHub Analysis"
        ws.append(["GitHub Ecosystem Intelligence Report", c_name])
        ws.append([])
        
        if "comparison_matrix" in analysis_data:
            ws.append(["Client Name", "Organization", "Public Repos", "Total Stars", "Total Forks", "Top Language"])
            for row in analysis_data["comparison_matrix"]:
                ws.append([row["client_name"], row["github_organization"], row["public_repos"], row["total_stars"], row["total_forks"], row["top_language"]])
        else:
            ws.append(["Metric", "Value"])
            ws.append(["Client Name", analysis_data.get("client_name", "")])
            ws.append(["GitHub Organization", analysis_data.get("github_organization", "")])
            ws.append(["Public Repositories", analysis_data.get("public_repos_count", 0)])
            ws.append(["Total Stars", analysis_data.get("total_stars", 0)])

        wb.save(file_path)

    elif fmt == "docx":
        import docx
        doc = docx.Document()
        doc.add_heading(f"GitHub Ecosystem Report — {c_name}", level=1)
        if "executive_summary" in analysis_data:
            doc.add_paragraph(analysis_data["executive_summary"])
        doc.save(file_path)

    elif fmt == "csv":
        import pandas as pd
        if "comparison_matrix" in analysis_data:
            df = pd.DataFrame(analysis_data["comparison_matrix"])
        else:
            df = pd.DataFrame([analysis_data])
        df.to_csv(file_path, index=False)

    elif fmt in ["md", "txt"]:
        content = f"# GitHub Ecosystem Report — {c_name}\n\n"
        content += analysis_data.get("executive_summary", "")
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

    return {
        "status": "success",
        "file_name": file_name,
        "download_path": f"/reports/{file_name}",
        "file_path": str(file_path)
    }

def list_github_clients_service() -> List[Dict[str, Any]]:
    try:
        db = SessionLocal()
        clients = db.query(models.ClientGithub).all()
        db.close()
        res = [
            {
                "id": c.id,
                "client_name": c.client_name,
                "github_organization": c.github_organization,
                "company_website": c.company_website,
                "industry": c.industry,
                "status": c.status
            }
            for c in clients
        ]
        if res:
            return res
    except Exception as e:
        logger.warning(f"DB list GitHub clients failed: {e}")

    return [
        {"id": idx + 1, "client_name": v["client_name"], "github_organization": v["github_organization"], "company_website": v["company_website"], "industry": v["industry"], "status": "Active"}
        for idx, v in enumerate(DEFAULT_GITHUB_CLIENTS.values())
    ]
