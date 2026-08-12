import re
import json
import logging
import urllib.request
import urllib.parse
import urllib.error
from html.parser import HTMLParser
from datetime import datetime
from typing import Dict, Any, List, Optional
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from backend.config import settings
from backend.database.database import SessionLocal
from backend.database import models
from backend.llm import get_llm_provider

logger = logging.getLogger(__name__)

# Sample fallback dictionary for enterprise clients if DB is uninitialized or during testing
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
    """
    Clean HTML text parser that strips scripts, styles, nav, footers, headers, cookie banners, and ads.
    Also extracts internal links for multi-page crawling.
    """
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
        
        # Check if tag is ignored or has cookie/ad/banner classes or IDs
        is_ignored_noise = False
        class_or_id = f"{attrs_dict.get('class', '')} {attrs_dict.get('id', '')}"
        if any(noise in class_or_id for noise in ['cookie', 'consent', 'gdpr', 'ad-container', 'advertisement', 'popup-banner', 'nav-menu']):
            is_ignored_noise = True

        if tag_lower in self.ignored_tags or is_ignored_noise:
            self.ignore_depth += 1
            
        if tag_lower == 'title':
            self.in_title = True
            
        # Collect internal links for crawling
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
    """Looks up client in SQLite database or fallback dictionary."""
    if not client_name or not client_name.strip():
        return None

    query = client_name.strip().lower()
    
    # 1. Try DB Lookup first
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

    # 2. Fallback Dictionary Lookup
    for k, v in DEFAULT_CLIENTS.items():
        if k == query or k in query or query in k:
            return v

    return None


def fetch_client_website(client_name: str) -> Dict[str, Any]:
    """
    MCP Tool 1: fetch_client_website(client_name)
    Retrieves public homepage and subpages for a registered enterprise client, cleans text, and extracts structured facts.
    """
    logger.info(f"MCP Website Connector: Looking up client '{client_name}'...")
    client_info = lookup_client(client_name)

    if not client_info:
        logger.warning(f"Client '{client_name}' not found in registry.")
        return {
            "found": False,
            "error": f"Unknown client '{client_name}'. Client is not registered in the Enterprise Client Registry.",
            "client_name": client_name,
            "website": None,
            "industry": None,
            "summary": f"Client '{client_name}' was not found in the registry.",
            "services": [],
            "source": None
        }

    url = client_info["website_url"]
    c_name = client_info["client_name"]
    industry = client_info["industry"]
    
    page_title = c_name
    fetch_success = False
    raw_sections: List[Dict[str, str]] = []
    discovered_subpages: set = set()

    # Helper function to fetch single URL HTML
    def fetch_url(target_url: str) -> tuple[str, bool]:
        try:
            req = urllib.request.Request(
                target_url, 
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) EnterpriseOpsCopilot/1.0"}
            )
            with urllib.request.urlopen(req, timeout=4.0) as response:
                html = response.read().decode('utf-8', errors='ignore')
                return html, True
        except Exception as err:
            logger.warning(f"Web fetch for {target_url} failed: {err}")
            return "", False

    # 1. Fetch main page
    main_html, fetch_success = fetch_url(url)
    homepage_text = ""
    
    if fetch_success and main_html.strip():
        try:
            parser = SimpleHTMLTextExtractor(base_url=url)
            parser.feed(main_html)
            page_title = parser.get_title() or f"{c_name} Homepage"
            homepage_text = parser.get_text()
            discovered_subpages = parser.internal_links
            
            raw_sections.append({
                "section": "Hero & Homepage Overview",
                "text": homepage_text[:3000] if homepage_text else "Homepage loaded but text content was empty."
            })
        except Exception as p_err:
            logger.warning(f"HTML parsing error for {url}: {p_err}")
            homepage_text = re.sub(r'<[^>]+>', ' ', main_html)[:3000]
            raw_sections.append({"section": "Hero Section", "text": homepage_text})

    # 2. Inspect a small number of important subpages (About, Services, Products, Solutions, Industries, AI, Cloud, Contact)
    important_keywords = ["about", "service", "product", "solution", "industry", "ai", "cloud", "contact"]
    selected_subpages = []
    
    for link in discovered_subpages:
        link_lower = link.lower()
        if any(kw in link_lower for kw in important_keywords) and not any(auth in link_lower for auth in ["login", "signin", "auth", "portal"]):
            selected_subpages.append(link)
            if len(selected_subpages) >= 5:
                break
                
    # Also add standard subpage URL constructs if not enough links found
    if len(selected_subpages) < 3:
        for path in ["/about", "/services", "/products", "/solutions"]:
            constructed = urllib.parse.urljoin(url, path)
            if constructed not in selected_subpages:
                selected_subpages.append(constructed)

    for sub_url in selected_subpages[:5]:
        sub_html, sub_ok = fetch_url(sub_url)
        if sub_ok and sub_html.strip():
            try:
                sub_parser = SimpleHTMLTextExtractor(base_url=sub_url)
                sub_parser.feed(sub_html)
                sub_title = sub_parser.get_title() or sub_url
                sub_text = sub_parser.get_text()
                if sub_text:
                    sec_label = sub_title if len(sub_title) < 50 else sub_url.rstrip('/').split("/")[-1].capitalize() or "Subpage"
                    raw_sections.append({
                        "section": f"Section - {sec_label}",
                        "text": sub_text[:2500]
                    })
            except Exception as sub_err:
                logger.warning(f"Subpage parse error for {sub_url}: {sub_err}")

    # Fallback raw section if none collected
    if not raw_sections:
        raw_sections.append({
            "section": "General Overview",
            "text": f"{c_name} official website extraction ({url})."
        })

    # Merge text for Gemini LLM analysis
    merged_text_snippet = "\n\n".join([f"--- {s['section']} ---\n{s['text']}" for s in raw_sections])[:10000]

    # Perform Gemini structured analysis
    prompt = f"""
    Analyze the following enterprise client information and cleaned website text snippets:
    
    Client Name: {c_name}
    Registered Website: {url}
    Industry: {industry}
    Page Title: {page_title}
    
    Extracted Website Content:
    "{merged_text_snippet if merged_text_snippet else 'Webpage text snippet unavailable due to network timeout or site protection.'}"
    
    Instructions:
    Extract structured enterprise intelligence strictly matching this JSON schema:
    {{
      "company_overview": "A 2-3 sentence overview of the company, mission, and core competencies.",
      "primary_business": "Primary core business line.",
      "headquarters": "Headquarters location (City, State/Country) or 'Not Available'.",
      "founded": "Year founded (e.g. 1975) or 'Not Available'.",
      "public_private": "Public, Private, or 'Not Available'.",
      "ai_summary": "Executive summary of the client's market position, strategic capabilities, and enterprise offerings.",
      "services": ["Service 1", "Service 2", "Service 3"],
      "industries_served": ["Industry 1", "Industry 2"],
      "key_business_offerings": ["Offering 1", "Offering 2"],
      "products_and_services": [
        {{
          "product_service": "Product or Service Name",
          "category": "Category name (e.g. Cloud Platform, Software, AI, Consulting, Managed Services)",
          "description": "Concise 1-sentence description",
          "source_section": "Section name (e.g. Products, Services, Cloud, Homepage)"
        }}
      ],
      "technologies": [
        {{
          "technology": "Technology / Platform / Tool / Framework / Database name",
          "type": "Type (e.g. Cloud Service, AI/ML Framework, Database, Enterprise Software, Developer Tool)",
          "description": "Concise 1-sentence description"
        }}
      ],
      "contact_details": {{
        "company_name": "{c_name}",
        "official_website": "{url}",
        "headquarters": "Headquarters address/location or 'Not Available'",
        "contact_page": "{urllib.parse.urljoin(url, '/contact')}",
        "support_url": "Support page URL or 'Not Available'",
        "careers_url": "Careers page URL or 'Not Available'",
        "investor_relations": "Investor Relations URL or 'Not Available'",
        "newsroom": "Newsroom URL or 'Not Available'",
        "linkedin": "LinkedIn company page URL or 'Not Available'",
        "github": "GitHub organization URL or 'Not Available'",
        "facebook": "Facebook page URL or 'Not Available'",
        "x_twitter": "X (Twitter) page URL or 'Not Available'",
        "youtube": "YouTube page URL or 'Not Available'"
      }}
    }}

    Strict Rules:
    - Do not fabricate information. If a field like founded or headquarters cannot be determined from text, use 'Not Available'.
    """
    
    try:
        provider = get_llm_provider()
        llm_data = provider.generate_json(prompt, temperature=0.1)
        if not isinstance(llm_data, dict):
            raise ValueError("LLM did not return dict")
    except Exception as llm_err:
        logger.error(f"Gemini analysis error for client '{c_name}': {llm_err}")
        llm_data = {
            "company_overview": f"{c_name} is a global enterprise operating in the {industry} sector.",
            "primary_business": f"{industry} Enterprise Services",
            "headquarters": "Not Available",
            "founded": "Not Available",
            "public_private": "Not Available",
            "ai_summary": f"Overview of {c_name} covering core {industry} capabilities.",
            "services": [f"{industry} Solutions", "Digital Transformation", "Enterprise Consulting"],
            "industries_served": [industry, "Global Enterprise"],
            "key_business_offerings": ["Cloud & AI Solutions", "Digital Operations"],
            "products_and_services": [
                {"product_service": f"{c_name} Cloud Platform", "category": "Cloud Services", "description": f"Enterprise cloud offerings by {c_name}.", "source_section": "Products"},
                {"product_service": f"{c_name} Digital Services", "category": "Consulting", "description": "Global digital transformation services.", "source_section": "Services"}
            ],
            "technologies": [
                {"technology": f"{c_name} Enterprise Suite", "type": "Enterprise Software", "description": "Core software ecosystem."}
            ],
            "contact_details": {
                "company_name": c_name,
                "official_website": url,
                "headquarters": "Not Available",
                "contact_page": f"{url.rstrip('/')}/contact",
                "support_url": "Not Available",
                "careers_url": "Not Available",
                "investor_relations": "Not Available",
                "newsroom": "Not Available",
                "linkedin": "Not Available",
                "github": "Not Available",
                "facebook": "Not Available",
                "x_twitter": "Not Available",
                "youtube": "Not Available"
            }
        }

    return {
        "found": True,
        "client_name": c_name,
        "website": url,
        "industry": industry,
        "page_title": page_title,
        "company_overview": llm_data.get("company_overview", f"{c_name} operates in the {industry} industry."),
        "primary_business": llm_data.get("primary_business", f"{industry} Services"),
        "headquarters": llm_data.get("headquarters", "Not Available"),
        "founded": llm_data.get("founded", "Not Available"),
        "public_private": llm_data.get("public_private", "Not Available"),
        "services": llm_data.get("services", []),
        "industries_served": llm_data.get("industries_served", [industry]),
        "key_business_offerings": llm_data.get("key_business_offerings", []),
        "summary": llm_data.get("ai_summary", llm_data.get("company_overview", "")),
        "ai_summary": llm_data.get("ai_summary", llm_data.get("company_overview", "")),
        "products_and_services": llm_data.get("products_and_services", []),
        "technologies": llm_data.get("technologies", []),
        "contact_details": llm_data.get("contact_details", {}),
        "raw_extracted_content": raw_sections,
        "source": url,
        "fetch_success": fetch_success,
        "extraction_date": datetime.now().strftime("%Y-%m-%d")
    }


def export_client_data_to_excel(client_name: str = None, 
                                website_data: Optional[Dict[str, Any]] = None, 
                                output_filename: Optional[str] = None) -> Dict[str, Any]:
    """
    MCP Tool 2: export_client_data_to_excel()
    Exports extracted client website information into a multi-sheet openpyxl Excel (.xlsx) Enterprise Intelligence Report.
    Sheets:
    1. Executive Summary
    2. Products & Services
    3. Technologies
    4. Contact & Company Details
    5. Raw Extracted Content
    """
    if not website_data and client_name:
        website_data = fetch_client_website(client_name)

    if not website_data or not website_data.get("found"):
        err_msg = website_data.get("error", "No client website data provided for Excel export.") if website_data else "No client website data provided."
        return {
            "status": "failed",
            "error": err_msg,
            "file_name": None,
            "download_path": None,
            "rows_exported": 0
        }

    c_name = website_data.get("client_name", "Enterprise_Client")
    url = website_data.get("website", website_data.get("source", ""))
    industry = website_data.get("industry", "N/A")

    if not output_filename or not isinstance(output_filename, str):
        safe_name = re.sub(r'[^a-zA-Z0-9]', '_', c_name)
        output_filename = f"{safe_name}_Enterprise_Intelligence_Report.xlsx"

    if not output_filename.endswith(".xlsx"):
        output_filename += ".xlsx"

    output_path = settings.REPORTS_DIR / output_filename
    logger.info(f"Generating Enterprise Intelligence Excel report for '{c_name}' at {output_path}...")

    try:
        wb = openpyxl.Workbook()
        # Remove default sheet
        wb.remove(wb.active)

        # Styling Definitions
        HEADER_FILL = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid") # Corporate Navy
        KEY_FILL = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid") # Ice Blue
        ZEBRA_FILL = PatternFill(start_color="F9FAFC", end_color="F9FAFC", fill_type="solid")
        WHITE_FILL = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

        HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        KEY_FONT = Font(name="Calibri", size=11, bold=True, color="1F4E78")
        REGULAR_FONT = Font(name="Calibri", size=11)
        BOLD_FONT = Font(name="Calibri", size=11, bold=True)
        LINK_FONT = Font(name="Calibri", size=11, color="0056B3", underline="single")

        THIN_SIDE = Side(border_style="thin", color="D9D9D9")
        BORDER_ALL = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)

        ALIGN_TOP_LEFT = Alignment(horizontal="left", vertical="top", wrap_text=True)
        ALIGN_CENTER_CENTER = Alignment(horizontal="center", vertical="center")

        total_rows_exported = 0

        # ---------------------------------------------------------
        # SHEET 1: Executive Summary
        # ---------------------------------------------------------
        ws1 = wb.create_sheet(title="Executive Summary")
        ws1.freeze_panes = "A2"

        ws1.append(["Field", "Value"])
        ws1.cell(row=1, column=1).font = HEADER_FONT
        ws1.cell(row=1, column=1).fill = HEADER_FILL
        ws1.cell(row=1, column=1).alignment = ALIGN_CENTER_CENTER
        ws1.cell(row=1, column=2).font = HEADER_FONT
        ws1.cell(row=1, column=2).fill = HEADER_FILL
        ws1.cell(row=1, column=2).alignment = ALIGN_CENTER_CENTER
        ws1.row_dimensions[1].height = 24

        exec_summary_rows = [
            ("Client Name", website_data.get("client_name", c_name)),
            ("Industry", website_data.get("industry", industry)),
            ("Website", website_data.get("website", url)),
            ("Page Title", website_data.get("page_title", c_name)),
            ("Company Overview", website_data.get("company_overview", "")),
            ("Primary Business", website_data.get("primary_business", f"{industry} Services")),
            ("Headquarters (if available)", website_data.get("headquarters", "Not Available")),
            ("Founded (if available)", str(website_data.get("founded", "Not Available"))),
            ("Public/Private (if available)", website_data.get("public_private", "Not Available")),
            ("AI Generated Executive Summary", website_data.get("ai_summary", website_data.get("summary", ""))),
            ("Data Extraction Date", website_data.get("extraction_date", datetime.now().strftime("%Y-%m-%d"))),
            ("Source URL", website_data.get("source", url))
        ]

        for idx, (k, v) in enumerate(exec_summary_rows, start=2):
            ws1.append([k, v])
            cell_k = ws1.cell(row=idx, column=1)
            cell_v = ws1.cell(row=idx, column=2)
            
            cell_k.font = KEY_FONT
            cell_k.fill = KEY_FILL
            cell_k.alignment = ALIGN_TOP_LEFT
            cell_k.border = BORDER_ALL

            cell_v.font = LINK_FONT if "http" in str(v) else REGULAR_FONT
            cell_v.alignment = ALIGN_TOP_LEFT
            cell_v.border = BORDER_ALL
            if "http" in str(v):
                cell_v.hyperlink = str(v)
            total_rows_exported += 1

        ws1.column_dimensions["A"].width = 32
        ws1.column_dimensions["B"].width = 85

        # ---------------------------------------------------------
        # SHEET 2: Products & Services
        # ---------------------------------------------------------
        ws2 = wb.create_sheet(title="Products & Services")
        ws2.freeze_panes = "A2"

        headers_s2 = ["Product / Service", "Category", "Description", "Source Section"]
        ws2.append(headers_s2)
        ws2.row_dimensions[1].height = 24
        for col_idx in range(1, 5):
            c = ws2.cell(row=1, column=col_idx)
            c.font = HEADER_FONT
            c.fill = HEADER_FILL
            c.alignment = ALIGN_CENTER_CENTER
            c.border = BORDER_ALL

        prod_services_list = website_data.get("products_and_services", [])
        if not prod_services_list:
            # Construct from fallback services list
            svcs = website_data.get("services", [])
            offs = website_data.get("key_business_offerings", [])
            for s in svcs:
                prod_services_list.append({
                    "product_service": s,
                    "category": f"{industry} Service",
                    "description": f"{s} provided by {c_name}.",
                    "source_section": "Services"
                })
            for o in offs:
                if not any(p["product_service"] == o for p in prod_services_list):
                    prod_services_list.append({
                        "product_service": o,
                        "category": "Key Business Offering",
                        "description": f"Strategic business offering: {o}.",
                        "source_section": "Products & Solutions"
                    })

        row_idx = 2
        for item in prod_services_list:
            p_name = item.get("product_service", item.get("name", "Product"))
            p_cat = item.get("category", "General")
            p_desc = item.get("description", "Enterprise product/service offering.")
            p_sec = item.get("source_section", "Website")

            ws2.append([p_name, p_cat, p_desc, p_sec])
            fill = ZEBRA_FILL if row_idx % 2 == 1 else WHITE_FILL
            for c_i in range(1, 5):
                cell = ws2.cell(row=row_idx, column=c_i)
                cell.font = BOLD_FONT if c_i == 1 else REGULAR_FONT
                cell.fill = fill
                cell.alignment = ALIGN_TOP_LEFT
                cell.border = BORDER_ALL
            row_idx += 1
            total_rows_exported += 1

        ws2.column_dimensions["A"].width = 28
        ws2.column_dimensions["B"].width = 24
        ws2.column_dimensions["C"].width = 55
        ws2.column_dimensions["D"].width = 22

        # ---------------------------------------------------------
        # SHEET 3: Technologies
        # ---------------------------------------------------------
        ws3 = wb.create_sheet(title="Technologies")
        ws3.freeze_panes = "A2"

        headers_s3 = ["Technology", "Type", "Description"]
        ws3.append(headers_s3)
        ws3.row_dimensions[1].height = 24
        for col_idx in range(1, 4):
            c = ws3.cell(row=1, column=col_idx)
            c.font = HEADER_FONT
            c.fill = HEADER_FILL
            c.alignment = ALIGN_CENTER_CENTER
            c.border = BORDER_ALL

        tech_list = website_data.get("technologies", [])
        if not tech_list:
            tech_list = [
                {"technology": f"{c_name} Enterprise Stack", "type": "Enterprise Infrastructure", "description": f"Core technology ecosystem for {c_name}."},
                {"technology": "Cloud & AI Integration", "type": "Cloud Service", "description": "Enterprise cloud platform and AI tools."}
            ]

        row_idx = 2
        for item in tech_list:
            t_name = item.get("technology", item.get("name", "Technology"))
            t_type = item.get("type", "Platform")
            t_desc = item.get("description", "Enterprise software platform or technology stack.")

            ws3.append([t_name, t_type, t_desc])
            fill = ZEBRA_FILL if row_idx % 2 == 1 else WHITE_FILL
            for c_i in range(1, 4):
                cell = ws3.cell(row=row_idx, column=c_i)
                cell.font = BOLD_FONT if c_i == 1 else REGULAR_FONT
                cell.fill = fill
                cell.alignment = ALIGN_TOP_LEFT
                cell.border = BORDER_ALL
            row_idx += 1
            total_rows_exported += 1

        ws3.column_dimensions["A"].width = 28
        ws3.column_dimensions["B"].width = 25
        ws3.column_dimensions["C"].width = 60

        # ---------------------------------------------------------
        # SHEET 4: Contact & Company Details
        # ---------------------------------------------------------
        ws4 = wb.create_sheet(title="Contact & Company Details")
        ws4.freeze_panes = "A2"

        headers_s4 = ["Field", "Details / Link"]
        ws4.append(headers_s4)
        ws4.row_dimensions[1].height = 24
        ws4.cell(row=1, column=1).font = HEADER_FONT
        ws4.cell(row=1, column=1).fill = HEADER_FILL
        ws4.cell(row=1, column=1).alignment = ALIGN_CENTER_CENTER
        ws4.cell(row=1, column=2).font = HEADER_FONT
        ws4.cell(row=1, column=2).fill = HEADER_FILL
        ws4.cell(row=1, column=2).alignment = ALIGN_CENTER_CENTER

        c_details = website_data.get("contact_details", {})
        contact_fields = [
            ("Company Name", c_details.get("company_name", c_name)),
            ("Official Website", c_details.get("official_website", url)),
            ("Headquarters", c_details.get("headquarters", website_data.get("headquarters", "Not Available"))),
            ("Contact Page", c_details.get("contact_page", f"{url.rstrip('/')}/contact")),
            ("Support URL", c_details.get("support_url", "Not Available")),
            ("Careers URL", c_details.get("careers_url", "Not Available")),
            ("Investor Relations", c_details.get("investor_relations", "Not Available")),
            ("Newsroom", c_details.get("newsroom", "Not Available")),
            ("LinkedIn Company Page", c_details.get("linkedin", "Not Available")),
            ("GitHub Organization", c_details.get("github", "Not Available")),
            ("Facebook", c_details.get("facebook", "Not Available")),
            ("X (Twitter)", c_details.get("x_twitter", "Not Available")),
            ("YouTube", c_details.get("youtube", "Not Available"))
        ]

        for idx, (f_name, f_val) in enumerate(contact_fields, start=2):
            ws4.append([f_name, f_val])
            cell_k = ws4.cell(row=idx, column=1)
            cell_v = ws4.cell(row=idx, column=2)

            cell_k.font = KEY_FONT
            cell_k.fill = KEY_FILL
            cell_k.alignment = ALIGN_TOP_LEFT
            cell_k.border = BORDER_ALL

            is_url = "http" in str(f_val)
            cell_v.font = LINK_FONT if is_url else REGULAR_FONT
            cell_v.alignment = ALIGN_TOP_LEFT
            cell_v.border = BORDER_ALL
            if is_url:
                cell_v.hyperlink = str(f_val)
            total_rows_exported += 1

        ws4.column_dimensions["A"].width = 28
        ws4.column_dimensions["B"].width = 65

        # ---------------------------------------------------------
        # SHEET 5: Raw Extracted Content
        # ---------------------------------------------------------
        ws5 = wb.create_sheet(title="Raw Extracted Content")
        ws5.freeze_panes = "A2"

        headers_s5 = ["Section", "Extracted Text"]
        ws5.append(headers_s5)
        ws5.row_dimensions[1].height = 24
        ws5.cell(row=1, column=1).font = HEADER_FONT
        ws5.cell(row=1, column=1).fill = HEADER_FILL
        ws5.cell(row=1, column=1).alignment = ALIGN_CENTER_CENTER
        ws5.cell(row=1, column=2).font = HEADER_FONT
        ws5.cell(row=1, column=2).fill = HEADER_FILL
        ws5.cell(row=1, column=2).alignment = ALIGN_CENTER_CENTER

        raw_content_list = website_data.get("raw_extracted_content", [])
        if not raw_content_list:
            raw_content_list = [
                {"section": "Page Title", "text": website_data.get("page_title", c_name)},
                {"section": "Company Overview", "text": website_data.get("company_overview", "")},
                {"section": "AI Summary", "text": website_data.get("summary", "")}
            ]

        row_idx = 2
        for raw_item in raw_content_list:
            sec_name = raw_item.get("section", f"Section #{row_idx-1}")
            sec_text = raw_item.get("text", "")

            ws5.append([sec_name, sec_text])
            fill = ZEBRA_FILL if row_idx % 2 == 1 else WHITE_FILL
            cell_sec = ws5.cell(row=row_idx, column=1)
            cell_txt = ws5.cell(row=row_idx, column=2)

            cell_sec.font = BOLD_FONT
            cell_sec.fill = fill
            cell_sec.alignment = ALIGN_TOP_LEFT
            cell_sec.border = BORDER_ALL

            cell_txt.font = REGULAR_FONT
            cell_txt.fill = fill
            cell_txt.alignment = ALIGN_TOP_LEFT
            cell_txt.border = BORDER_ALL
            row_idx += 1
            total_rows_exported += 1

        ws5.column_dimensions["A"].width = 30
        ws5.column_dimensions["B"].width = 90

        # Save Workbook
        wb.save(str(output_path))
        logger.info(f"Successfully created Enterprise Intelligence Excel report with {total_rows_exported} rows across 5 sheets at {output_path}")

        return {
            "status": "success",
            "file_name": output_filename,
            "download_path": f"/reports/{output_filename}",
            "full_path": str(output_path),
            "rows_exported": total_rows_exported
        }

    except Exception as e:
        logger.error(f"Failed to generate Enterprise Intelligence Excel report for '{c_name}': {e}", exc_info=True)
        return {
            "status": "failed",
            "error": f"Excel generation failed: {str(e)}",
            "file_name": None,
            "download_path": None,
            "rows_exported": 0
        }

# Register tools in ToolRegistry
from backend.tools.registry import tool_registry

tool_registry.register(
    name="fetch_client_website",
    description="Retrieves public website information, subpages, products, technologies, and AI overview for a registered enterprise client.",
    category="knowledge",
    func=fetch_client_website,
    input_schema={"client_name": "str"}
)

tool_registry.register(
    name="export_client_data_to_excel",
    description="Exports extracted client website information into a 5-sheet Enterprise Intelligence Excel (.xlsx) report using openpyxl.",
    category="output",
    func=export_client_data_to_excel,
    input_schema={"client_name": "Optional[str]", "website_data": "Optional[dict]", "output_filename": "Optional[str]"}
)
