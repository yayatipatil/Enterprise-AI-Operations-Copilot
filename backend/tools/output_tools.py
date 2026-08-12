import logging
import uuid
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import docx
import openpyxl
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

from backend.config import settings
from backend.tools.registry import tool_registry

logger = logging.getLogger(__name__)

def generate_pdf_report(title: str = "Operational Summary Report",
                        stats: Any = None,
                        findings: Optional[str] = None,
                        recommendations: Any = None,
                        incidents: Any = None,
                        policies: Any = None,
                        output_filename: Optional[str] = None) -> Dict[str, Any]:
    """
    Generates a professional PDF report and saves it locally in the reports directory.
    Safely validates parameter types.
    """
    if not output_filename or not isinstance(output_filename, str):
        safe_title = "".join(c if c.isalnum() else "_" for c in str(title).replace(" ", "_"))[:30]
        output_filename = f"{safe_title}_{uuid.uuid4().hex[:8]}.pdf"
        
    if not output_filename.endswith(".pdf"):
        output_filename += ".pdf"
        
    output_path = settings.REPORTS_DIR / output_filename
    logger.info(f"Generating PDF report '{title}' at {output_path}...")
    
    try:
        doc = SimpleDocTemplate(str(output_path), pagesize=letter,
                                rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
        story = []
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            name='TitleStyle',
            fontName='Helvetica-Bold',
            fontSize=20,
            leading=24,
            textColor=colors.HexColor("#1e293b"),
            spaceAfter=12
        )
        
        h2_style = ParagraphStyle(
            name='H2Style',
            fontName='Helvetica-Bold',
            fontSize=13,
            leading=16,
            textColor=colors.HexColor("#4f46e5"),
            spaceBefore=10,
            spaceAfter=6
        )
        
        body_style = ParagraphStyle(
            name='BodyStyle',
            fontName='Helvetica',
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#334155")
        )
        
        bold_body_style = ParagraphStyle(
            name='BoldBodyStyle',
            parent=body_style,
            fontName='Helvetica-Bold'
        )

        # Header & Title
        story.append(Paragraph("Enterprise AI Operations Copilot", body_style))
        story.append(Paragraph(str(title), title_style))
        story.append(Spacer(1, 8))
        
        created_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        story.append(Paragraph(f"<b>Generated On:</b> {created_str} | <b>Author:</b> Enterprise Operations Agent", body_style))
        story.append(Spacer(1, 12))
        
        # Key Analytics Summary
        if stats:
            story.append(Paragraph("Executive Analytics Summary", h2_style))
            if isinstance(stats, dict):
                table_data = [
                    [Paragraph("<b>Metric</b>", bold_body_style), Paragraph("<b>Value</b>", bold_body_style)]
                ]
                for k, v in stats.items():
                    if isinstance(v, (dict, list)):
                        v_str = ", ".join(f"{sub_k}: {sub_v}" for sub_k, sub_v in list(v.items())[:5]) if isinstance(v, dict) else str(v)[:50]
                    else:
                        v_str = str(v)
                    table_data.append([str(k).replace("_", " ").title(), v_str])
                    
                t = Table(table_data, colWidths=[200, 300])
                t.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (1, 0), colors.HexColor("#f1f5f9")),
                    ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                    ('TOPPADDING', (0, 0), (-1, -1), 4),
                ]))
                story.append(t)
            else:
                story.append(Paragraph(str(stats), body_style))
            story.append(Spacer(1, 10))

        # Findings & Narrative
        if findings and isinstance(findings, str):
            story.append(Paragraph("Key Findings & Analysis", h2_style))
            paragraphs = findings.strip().split("\n\n")
            for p_text in paragraphs:
                if p_text.strip():
                    story.append(Paragraph(p_text.replace("\n", "<br/>"), body_style))
                    story.append(Spacer(1, 6))

        # Recommendations
        if recommendations:
            story.append(Paragraph("Operational Recommendations", h2_style))
            rec_list = recommendations if isinstance(recommendations, list) else [str(recommendations)]
            for rec in rec_list:
                story.append(Paragraph(f"• {rec}", body_style))
                story.append(Spacer(1, 4))
            story.append(Spacer(1, 8))

        # Document Citations / Grounding
        if policies and isinstance(policies, list):
            story.append(Paragraph("Grounding Documentation & References", h2_style))
            for p in policies:
                if isinstance(p, dict):
                    src = p.get("source", "Policy Document")
                    pg = f", Page {p.get('page')}" if p.get("page") else ""
                    snippet = str(p.get("text", ""))[:250].strip() + "..."
                    story.append(Paragraph(f"<b>Source:</b> {src}{pg}", bold_body_style))
                    story.append(Paragraph(f"<i>'{snippet}'</i>", body_style))
                    story.append(Spacer(1, 4))
                
        # Incident / Ticket Table
        if incidents and isinstance(incidents, list):
            story.append(Paragraph("Incident Records Listing", h2_style))
            headers = [Paragraph("<b>ID</b>", bold_body_style),
                       Paragraph("<b>Title</b>", bold_body_style),
                       Paragraph("<b>Severity</b>", bold_body_style),
                       Paragraph("<b>Status</b>", bold_body_style),
                       Paragraph("<b>Service</b>", bold_body_style)]
            
            inc_table_data = [headers]
            for inc in incidents[:15]:
                if isinstance(inc, dict):
                    inc_table_data.append([
                        str(inc.get("incident_id", "N/A")),
                        str(inc.get("title", "N/A"))[:28],
                        str(inc.get("severity", "N/A")),
                        str(inc.get("status", "N/A")),
                        str(inc.get("service", "N/A"))
                    ])
                
            inc_table = Table(inc_table_data, colWidths=[65, 190, 60, 65, 120])
            inc_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                ('TOPPADDING', (0, 0), (-1, -1), 4),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
            ]))
            story.append(inc_table)
            
        doc.build(story)
        logger.info(f"PDF successfully generated at {output_path}.")
        return {
            "filename": output_filename,
            "report_path": f"/reports/{output_filename}",
            "full_path": str(output_path),
            "format": "pdf"
        }
    except Exception as e:
        logger.error(f"Failed to generate PDF report: {e}", exc_info=True)
        raise RuntimeError(f"PDF compilation error: {str(e)}")

def generate_docx_report(title: str = "Operational Summary Report",
                         stats: Any = None,
                         findings: Optional[str] = None,
                         recommendations: Any = None,
                         incidents: Any = None,
                         policies: Any = None,
                         output_filename: Optional[str] = None) -> Dict[str, Any]:
    """
    Generates a Microsoft Word (.docx) report. Safely validates parameter types.
    """
    if not output_filename or not isinstance(output_filename, str):
        safe_title = "".join(c if c.isalnum() else "_" for c in str(title).replace(" ", "_"))[:30]
        output_filename = f"{safe_title}_{uuid.uuid4().hex[:8]}.docx"
        
    if not output_filename.endswith(".docx"):
        output_filename += ".docx"
        
    output_path = settings.REPORTS_DIR / output_filename
    logger.info(f"Generating DOCX report '{title}' at {output_path}...")
    
    try:
        doc = docx.Document()
        doc.add_heading(str(title), 0)
        
        created_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        doc.add_paragraph(f"Generated On: {created_str} | Author: Enterprise Operations Agent")
        
        if stats and isinstance(stats, dict):
            doc.add_heading('Analytics Summary', level=1)
            t = doc.add_table(rows=1, cols=2)
            t.style = 'Table Grid'
            hdr = t.rows[0].cells
            hdr[0].text = "Metric"
            hdr[1].text = "Value"
            for k, v in stats.items():
                row = t.add_row().cells
                row[0].text = str(k).replace("_", " ").title()
                row[1].text = str(v)
                
        if findings and isinstance(findings, str):
            doc.add_heading('Findings & Narrative', level=1)
            doc.add_paragraph(findings)
            
        if recommendations:
            doc.add_heading('Recommendations', level=1)
            rec_list = recommendations if isinstance(recommendations, list) else [str(recommendations)]
            for rec in rec_list:
                doc.add_paragraph(str(rec), style='List Bullet')
                
        if policies and isinstance(policies, list):
            doc.add_heading('References & Policy Grounding', level=1)
            for p in policies:
                if isinstance(p, dict):
                    doc.add_paragraph(f"Source: {p.get('source')} (Page {p.get('page', 1)})\n'{p.get('text')}'", style='Quote')
                
        if incidents and isinstance(incidents, list):
            doc.add_heading('Incidents Listing', level=1)
            inc_t = doc.add_table(rows=1, cols=4)
            inc_t.style = 'Table Grid'
            h = inc_t.rows[0].cells
            h[0].text = 'ID'
            h[1].text = 'Title'
            h[2].text = 'Severity'
            h[3].text = 'Status'
            for inc in incidents[:20]:
                if isinstance(inc, dict):
                    r = inc_t.add_row().cells
                    r[0].text = str(inc.get("incident_id", ""))
                    r[1].text = str(inc.get("title", ""))
                    r[2].text = str(inc.get("severity", ""))
                    r[3].text = str(inc.get("status", ""))
                
        doc.save(str(output_path))
        return {
            "filename": output_filename,
            "report_path": f"/reports/{output_filename}",
            "full_path": str(output_path),
            "format": "docx"
        }
    except Exception as e:
        logger.error(f"Failed to generate DOCX report: {e}", exc_info=True)
        raise RuntimeError(f"DOCX compilation error: {str(e)}")

def generate_excel_report(title: str = "Operational Data Summary",
                           stats: Any = None,
                           incidents: Any = None,
                           tickets: Any = None,
                           output_filename: Optional[str] = None) -> Dict[str, Any]:
    """
    Generates a Microsoft Excel (.xlsx) spreadsheet. Safely validates parameter types.
    """
    if not output_filename or not isinstance(output_filename, str):
        safe_title = "".join(c if c.isalnum() else "_" for c in str(title).replace(" ", "_"))[:30]
        output_filename = f"{safe_title}_{uuid.uuid4().hex[:8]}.xlsx"
        
    if not output_filename.endswith(".xlsx"):
        output_filename += ".xlsx"
        
    output_path = settings.REPORTS_DIR / output_filename
    logger.info(f"Generating Excel report '{title}' at {output_path}...")
    
    try:
        wb = openpyxl.Workbook()
        ws1 = wb.active
        ws1.title = "Summary"
        ws1.append([str(title)])
        ws1.append([])
        ws1.append(["Metric", "Value"])
        
        if stats and isinstance(stats, dict):
            for k, v in stats.items():
                ws1.append([str(k).replace("_", " ").title(), str(v)])
                
        if incidents and isinstance(incidents, list):
            ws2 = wb.create_sheet(title="Incidents")
            ws2.append(["Incident ID", "Title", "Severity", "Status", "Service", "Created At", "Resolved At"])
            for inc in incidents:
                if isinstance(inc, dict):
                    ws2.append([
                        inc.get("incident_id"),
                        inc.get("title"),
                        inc.get("severity"),
                        inc.get("status"),
                        inc.get("service"),
                        inc.get("created_at"),
                        inc.get("resolved_at")
                    ])
                
        if tickets and isinstance(tickets, list):
            ws3 = wb.create_sheet(title="Tickets")
            ws3.append(["Ticket ID", "Title", "Category", "Priority", "Status", "Created At"])
            for tkt in tickets:
                if isinstance(tkt, dict):
                    ws3.append([
                        tkt.get("ticket_id"),
                        tkt.get("title"),
                        tkt.get("category"),
                        tkt.get("priority"),
                        tkt.get("status"),
                        tkt.get("created_at")
                    ])
                
        wb.save(str(output_path))
        return {
            "filename": output_filename,
            "report_path": f"/reports/{output_filename}",
            "full_path": str(output_path),
            "format": "xlsx"
        }
    except Exception as e:
        logger.error(f"Failed to generate Excel report: {e}", exc_info=True)
        raise RuntimeError(f"Excel compilation error: {str(e)}")

def save_report(report_content: str, filename: str) -> Dict[str, Any]:
    """
    Saves raw text or markdown report content into a file in the reports directory.
    """
    if not filename.endswith(".txt") and not filename.endswith(".md"):
        filename += ".md"
        
    output_path = settings.REPORTS_DIR / filename
    output_path.write_text(str(report_content), encoding="utf-8")
    return {
        "filename": filename,
        "report_path": f"/reports/{filename}",
        "full_path": str(output_path),
        "format": "markdown"
    }

# Register Output Tools in Registry
tool_registry.register(
    name="generate_pdf_report",
    description="Generates a formatted PDF report with executive summary, metrics, findings, recommendations, and policy citations. Saves file locally.",
    category="output",
    func=generate_pdf_report,
    input_schema={"title": "str", "stats": "Optional[dict]", "findings": "Optional[str]", "recommendations": "Optional[List[str]]", "incidents": "Optional[List[dict]]", "policies": "Optional[List[dict]]"}
)

tool_registry.register(
    name="generate_docx_report",
    description="Generates a Microsoft Word (.docx) document report.",
    category="output",
    func=generate_docx_report,
    input_schema={"title": "str", "stats": "Optional[dict]", "findings": "Optional[str]", "recommendations": "Optional[List[str]]"}
)

tool_registry.register(
    name="generate_excel_report",
    description="Generates a Microsoft Excel (.xlsx) spreadsheet with summary and data sheets.",
    category="output",
    func=generate_excel_report,
    input_schema={"title": "str", "stats": "Optional[dict]", "incidents": "Optional[List[dict]]", "tickets": "Optional[List[dict]]"}
)

tool_registry.register(
    name="save_report",
    description="Saves a text/markdown report locally.",
    category="output",
    func=save_report,
    input_schema={"report_content": "str", "filename": "str"}
)
