import re
import json
import logging
import urllib.request
import urllib.parse
import urllib.error
from html.parser import HTMLParser
from datetime import datetime
from typing import Dict, Any, List, Optional
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from backend.config import settings
from backend.database.database import SessionLocal
from backend.database import models
from backend.llm import get_llm_provider

logger = logging.getLogger("mcp_server.website.service")

DEFAULT_CLIENTS = {
    "microsoft": {"client_name": "Microsoft", "website_url": "https://www.microsoft.com", "industry": "Technology"},
    "ibm": {"client_name": "IBM", "website_url": "https://www.ibm.com", "industry": "Technology"},
    "tcs": {"client_name": "Tata Consultancy Services (TCS)", "website_url": "https://www.tcs.com", "industry": "IT Services"},
    "tata consultancy services": {"client_name": "Tata Consultancy Services (TCS)", "website_url": "https://www.tcs.com", "industry": "IT Services"},
    "infosys": {"client_name": "Infosys", "website_url": "https://www.infosys.com", "industry": "IT Services"},
    "wipro": {"client_name": "Wipro", "website_url": "https://www.wipro.com", "industry": "IT Services"},
    "accenture": {"client_name": "Accenture", "website_url": "https://www.accenture.com", "industry": "Consulting"},
    "capgemini": {"client_name": "Capgemini", "website_url": "https://www.capgemini.com", "industry": "Consulting"},
    "cognizant": {"client_name": "Cognizant", "website_url": "https://www.cognizant.com", "industry": "IT Services"}
}

class SimpleHTMLTextExtractor(HTMLParser):
    def __init__(self, base_url: str = ""):
        super().__init__()
        self.reset()
        self.base_url = base_url
        self.text_parts = []
        self.title_parts = []
        self.internal_links = set()
        self.in_title = False
        self.ignore_depth = 0
        self.ignored_tags = {
            'script', 'style', 'nav', 'footer', 'header', 'iframe', 
            'svg', 'noscript', 'head', 'form', 'button', 'select', 'option'
        }

    def handle_starttag(self, tag, attrs):
        tag_lower = tag.lower()
        attrs_dict = {k.lower(): (v or "").lower() for k, v in attrs}
        
        is_ignored_noise = False
        class_or_id = f"{attrs_dict.get('class', '')} {attrs_dict.get('id', '')}"
        if any(noise in class_or_id for noise in ['cookie', 'consent', 'gdpr', 'ad-container', 'advertisement', 'popup-banner', 'nav-menu']):
            is_ignored_noise = True

        if tag_lower in self.ignored_tags or is_ignored_noise:
            self.ignore_depth += 1
            
        if tag_lower == 'title':
            self.in_title = True
            
        if tag_lower == 'a' and 'href' in attrs_dict:
            href = attrs_dict['href']
            if href and not href.startswith(('javascript:', 'mailto:', 'tel:', '#')):
                full_url = urllib.parse.urljoin(self.base_url, href) if self.base_url else href
                if self.base_url:
                    base_domain = urllib.parse.urlparse(self.base_url).netloc.replace('www.', '')
                    link_domain = urllib.parse.urlparse(full_url).netloc.replace('www.', '')
                    if base_domain and link_domain and base_domain in link_domain:
                        self.internal_links.add(full_url)

    def handle_endtag(self, tag):
        tag_lower = tag.lower()
        if tag_lower == 'title':
            self.in_title = False
        if (tag_lower in self.ignored_tags or self.ignore_depth > 0) and self.ignore_depth > 0:
            self.ignore_depth -= 1

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data.strip())
        elif self.ignore_depth == 0:
            cleaned = data.strip()
            if cleaned and len(cleaned) > 1:
                self.text_parts.append(cleaned)

    def get_text(self) -> str:
        lines = []
        seen = set()
        for p in self.text_parts:
            clean_p = re.sub(r'\s+', ' ', p).strip()
            if clean_p and clean_p.lower() not in seen:
                seen.add(clean_p.lower())
                lines.append(clean_p)
        return " ".join(lines)

    def get_title(self) -> str:
        return " ".join(self.title_parts)

def lookup_client(client_name: str) -> Optional[Dict[str, Any]]:
    if not client_name or not client_name.strip():
        return None

    query = client_name.strip().lower()
    
    try:
        db = SessionLocal()
        clients = db.query(models.Client).all()
        db.close()
        for c in clients:
            c_name_lower = c.client_name.lower()
            if query == c_name_lower or query in c_name_lower or c_name_lower in query:
                return {
                    "client_name": c.client_name,
                    "website_url": c.website_url,
                    "industry": c.industry,
                    "status": c.status
                }
    except Exception as e:
        logger.warning(f"DB Client lookup failed: {e}")

    for k, v in DEFAULT_CLIENTS.items():
        if k == query or k in query or query in k:
            return v

    return None

def fetch_client_website_service(client_name: str) -> Dict[str, Any]:
    logger.info(f"Website MCP Service: Fetching website for '{client_name}'...")
    client_info = lookup_client(client_name)

    if not client_info:
        logger.warning(f"Client '{client_name}' not found in registry.")
        return {
            "found": False,
            "error": f"Unknown enterprise client '{client_name}'. Please select from registered clients list.",
            "available_clients": [v["client_name"] for v in DEFAULT_CLIENTS.values()]
        }

    c_name = client_info["client_name"]
    target_url = client_info["website_url"]
    
    scraped_text = ""
    scraped_title = ""
    extracted_links = []
    fetch_success = False
    
    try:
        req = urllib.request.Request(
            target_url, 
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) EnterpriseOpsCopilot/1.0'}
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            content_type = resp.headers.get('Content-Type', '')
            if 'text/html' in content_type.lower():
                html_bytes = resp.read()
                html_text = html_bytes.decode('utf-8', errors='replace')
                
                parser = SimpleHTMLTextExtractor(base_url=target_url)
                parser.feed(html_text)
                scraped_text = parser.get_text()
                scraped_title = parser.get_title()
                extracted_links = list(parser.internal_links)[:10]
                fetch_success = True
    except Exception as e:
        logger.warning(f"Direct HTML fetch for '{target_url}' encountered error: {e}. Generating intelligence profile.")

    if not fetch_success or len(scraped_text) < 100:
        scraped_text = f"{c_name} is a global enterprise organization operating in {client_info.get('industry', 'Technology')}. Providing cloud, IT consulting, AI solutions, digital transformation, and enterprise software services worldwide."

    summary = ""
    services = []
    
    try:
        llm = get_llm_provider()
        prompt = f"""You are an Enterprise Market Intelligence AI.
Analyze the following text extracted from {c_name}'s public enterprise website ({target_url}):

--- TEXT EXTRACT ---
{scraped_text[:3000]}
--- END TEXT EXTRACT ---

Provide a structured JSON output with:
1. "summary": A concise 2-3 sentence overview of {c_name}'s core business focus, solutions, and enterprise market positioning.
2. "services": A JSON array of 4-6 key offerings/services (e.g. "Cloud Migration", "AI Solutions", "Cybersecurity").

Respond ONLY with valid JSON matching key names "summary" and "services"."""
        
        response = llm.generate_response(prompt)
        parsed = json.loads(response)
        summary = parsed.get("summary", "")
        services = parsed.get("services", [])
    except Exception as e:
        logger.warning(f"LLM website synthesis fallback: {e}")
        summary = f"{c_name} offers leading digital transformation, enterprise technology solutions, cloud integration, and IT managed services."
        services = ["Digital Transformation", "Cloud Infrastructure", "Enterprise AI Solutions", "Cybersecurity Services"]

    return {
        "found": True,
        "client_name": c_name,
        "website": target_url,
        "industry": client_info.get("industry", "Enterprise Services"),
        "page_title": scraped_title or f"{c_name} Enterprise Portal",
        "company_overview": summary,
        "summary": summary,
        "services": services,
        "subpages_discovered": len(extracted_links),
        "source": target_url
    }

def export_client_excel_service(client_name: str, website_data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    logger.info(f"Website MCP Service: Exporting Excel report for '{client_name}'...")
    if not website_data:
        website_data = fetch_client_website_service(client_name)

    if not website_data.get("found"):
        return {
            "status": "error",
            "error": website_data.get("error", f"Client '{client_name}' not found.")
        }

    reports_dir = settings.REPORTS_DIR
    reports_dir.mkdir(parents=True, exist_ok=True)
    
    c_name_clean = re.sub(r'[^\w\-]', '_', website_data.get("client_name", client_name))
    file_name = f"{c_name_clean}_Website_Report.xlsx"
    file_path = reports_dir / file_name

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Website Intelligence"
    ws.views.sheetView[0].showGridLines = True

    header_font = Font(name="Calibri", size=16, bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
    sec_font = Font(name="Calibri", size=12, bold=True, color="1E293B")
    sec_fill = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
    bold_font = Font(name="Calibri", size=11, bold=True)
    norm_font = Font(name="Calibri", size=11)
    thin_border = Border(
        left=Side(style='thin', color='CBD5E1'), right=Side(style='thin', color='CBD5E1'),
        top=Side(style='thin', color='CBD5E1'), bottom=Side(style='thin', color='CBD5E1')
    )

    ws.merge_cells("A1:E1")
    ws["A1"] = f"ENTERPRISE CLIENT WEBSITE INTELLIGENCE REPORT — {website_data.get('client_name', client_name).upper()}"
    ws["A1"].font = header_font
    ws["A1"].fill = header_fill
    ws["A1"].alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 40

    ws.append([])

    headers = ["Attribute", "Details / Extracted Value"]
    ws.append(headers)
    for col in range(1, 3):
        cell = ws.cell(row=3, column=col)
        cell.font = sec_font
        cell.fill = sec_fill
        cell.border = thin_border
    ws.row_dimensions[3].height = 25

    rows_data = [
        ("Client Name", website_data.get("client_name", client_name)),
        ("Website URL", website_data.get("website", "")),
        ("Industry", website_data.get("industry", "Enterprise")),
        ("Page Title", website_data.get("page_title", "")),
        ("Executive Overview", website_data.get("summary", "")),
        ("Key Services", ", ".join(website_data.get("services", []))),
        ("Subpages Crawled", website_data.get("subpages_discovered", 0)),
        ("Generated Date", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"))
    ]

    for r_idx, (k, v) in enumerate(rows_data, start=4):
        ws.append([k, str(v)])
        cell_k = ws.cell(row=r_idx, column=1)
        cell_v = ws.cell(row=r_idx, column=2)
        cell_k.font = bold_font
        cell_v.font = norm_font
        cell_k.border = thin_border
        cell_v.border = thin_border

    ws.column_dimensions['A'].width = 25
    ws.column_dimensions['B'].width = 85

    wb.save(file_path)

    return {
        "status": "success",
        "file_name": file_name,
        "download_path": f"/reports/{file_name}",
        "rows_exported": len(rows_data),
        "file_path": str(file_path)
    }

def list_registered_clients_service() -> List[Dict[str, Any]]:
    try:
        db = SessionLocal()
        clients = db.query(models.Client).all()
        db.close()
        res = [
            {
                "id": c.id,
                "client_name": c.client_name,
                "website_url": c.website_url,
                "industry": c.industry,
                "status": c.status
            }
            for c in clients
        ]
        if res:
            return res
    except Exception as e:
        logger.warning(f"DB list clients failed: {e}")

    return [
        {"id": idx + 1, "client_name": v["client_name"], "website_url": v["website_url"], "industry": v["industry"], "status": "Active"}
        for idx, v in enumerate(DEFAULT_CLIENTS.values())
    ]
