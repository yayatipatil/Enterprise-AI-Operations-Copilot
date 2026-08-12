import logging
import time
from pathlib import Path
from typing import Dict, Any, List
import docx
import openpyxl
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from backend.config import settings

logger = logging.getLogger(__name__)

def generate_pdf_report(data: Dict[str, Any], output_path: Path) -> str:
    """
    Generates a professional PDF report from operational stats and incidents.
    """
    logger.info(f"Generating PDF report at {output_path}...")
    try:
        doc = SimpleDocTemplate(str(output_path), pagesize=letter,
                                rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
        story = []
        styles = getSampleStyleSheet()
        
        # Define custom styles
        title_style = ParagraphStyle(
            name='TitleStyle',
            fontName='Helvetica-Bold',
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#1e293b"),
            spaceAfter=15
        )
        
        h2_style = ParagraphStyle(
            name='H2Style',
            fontName='Helvetica-Bold',
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#4f46e5"),
            spaceBefore=12,
            spaceAfter=8
        )
        
        body_style = ParagraphStyle(
            name='BodyStyle',
            fontName='Helvetica',
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#334155")
        )
        
        bold_body_style = ParagraphStyle(
            name='BoldBodyStyle',
            parent=body_style,
            fontName='Helvetica-Bold'
        )

        # Title
        story.append(Paragraph("Enterprise AI Operations Copilot", body_style))
        story.append(Paragraph("Operational Status & Incident Report", title_style))
        story.append(Spacer(1, 10))
        
        # Subtitle details
        created_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        story.append(Paragraph(f"<b>Generated On:</b> {created_str} | <b>Target:</b> Incident Management Sweep", body_style))
        story.append(Spacer(1, 15))
        
        # Overview stats table
        stats = data.get("stats", {})
        story.append(Paragraph("Key Analytics Summary", h2_style))
        
        table_data = [
            [Paragraph("<b>Metric</b>", bold_body_style), Paragraph("<b>Value</b>", bold_body_style)],
            ["Total Incidents Found", str(stats.get("total_count", 0))],
            ["Open Incidents", str(stats.get("open_count", 0))],
            ["Resolved Incidents", str(stats.get("resolved_count", 0))],
            ["Average Resolution Time (hrs)", f"{stats.get('avg_resolution_time_hours', 0.0)} hrs"]
        ]
        
        t = Table(table_data, colWidths=[200, 300])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (1, 0), colors.HexColor("#f1f5f9")),
            ('TEXTCOLOR', (0, 0), (1, 0), colors.HexColor("#1e293b")),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ]))
        story.append(t)
        story.append(Spacer(1, 15))
        
        # Escalation SLA & Policy highlights (from ChromaDB)
        policies = data.get("policies", [])
        if policies:
            story.append(Paragraph("Internal SLA & Policy Groundings", h2_style))
            for i, p in enumerate(policies):
                source = p.get("source", "Standard Policy")
                page = f", Page {p.get('page')}" if p.get('page') else ""
                snippet = p.get("text", "")[:300].strip() + "..."
                story.append(Paragraph(f"<b>Source:</b> {source} {page}", bold_body_style))
                story.append(Paragraph(f"<i>'{snippet}'</i>", body_style))
                story.append(Spacer(1, 6))
            story.append(Spacer(1, 10))
            
        # Incidents listing
        incidents = data.get("incidents", [])
        if incidents:
            story.append(Paragraph("Detailed Incidents Listing", h2_style))
            inc_headers = [Paragraph("<b>ID</b>", bold_body_style), 
                           Paragraph("<b>Title</b>", bold_body_style), 
                           Paragraph("<b>Severity</b>", bold_body_style), 
                           Paragraph("<b>Status</b>", bold_body_style), 
                           Paragraph("<b>Service</b>", bold_body_style)]
            
            inc_table_data = [inc_headers]
            for inc in incidents:
                inc_table_data.append([
                    inc.get("incident_id", "N/A"),
                    inc.get("title", "N/A")[:30],
                    inc.get("severity", "N/A"),
                    inc.get("status", "N/A"),
                    inc.get("service", "N/A")
                ])
                
            inc_table = Table(inc_table_data, colWidths=[65, 200, 60, 65, 110])
            inc_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
            ]))
            story.append(inc_table)
            
        doc.build(story)
        logger.info("PDF generated successfully.")
        return str(output_path)
    except Exception as e:
        logger.error(f"Failed to generate PDF: {e}", exc_info=True)
        raise RuntimeError(f"ReportLab PDF compilation failed: {str(e)}")

def generate_docx_report(data: Dict[str, Any], output_path: Path) -> str:
    """
    Generates a Microsoft Word (DOCX) report.
    """
    logger.info(f"Generating DOCX report at {output_path}...")
    try:
        doc = docx.Document()
        doc.add_heading('Operational Status & Incident Report', 0)
        
        created_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        doc.add_paragraph(f"Generated On: {created_str} | Target: Incident Management Sweep")
        
        doc.add_heading('Key Analytics Summary', level=1)
        stats = data.get("stats", {})
        
        table = doc.add_table(rows=5, cols=2)
        table.style = 'Light Shading Accent 1'
        
        table.cell(0, 0).text = 'Metric'
        table.cell(0, 1).text = 'Value'
        
        table.cell(1, 0).text = 'Total Incidents Found'
        table.cell(1, 1).text = str(stats.get("total_count", 0))
        
        table.cell(2, 0).text = 'Open Incidents'
        table.cell(2, 1).text = str(stats.get("open_count", 0))
        
        table.cell(3, 0).text = 'Resolved Incidents'
        table.cell(3, 1).text = str(stats.get("resolved_count", 0))
        
        table.cell(4, 0).text = 'Average Resolution Time (hrs)'
        table.cell(4, 1).text = f"{stats.get('avg_resolution_time_hours', 0.0)} hrs"
        
        # Policy citations
        policies = data.get("policies", [])
        if policies:
            doc.add_heading('Internal SLA & Policy Groundings', level=1)
            for p in policies:
                p_text = f"Source: {p.get('source')} (Page {p.get('page')})\n'{p.get('text')[:300]}...'"
                doc.add_paragraph(p_text, style='Quote')
                
        # Incident lists
        incidents = data.get("incidents", [])
        if incidents:
            doc.add_heading('Detailed Incidents Listing', level=1)
            inc_table = doc.add_table(rows=1, cols=5)
            inc_table.style = 'Table Grid'
            
            hdr_cells = inc_table.rows[0].cells
            hdr_cells[0].text = 'Incident ID'
            hdr_cells[1].text = 'Title'
            hdr_cells[2].text = 'Severity'
            hdr_cells[3].text = 'Status'
            hdr_cells[4].text = 'Service'
            
            for inc in incidents:
                row_cells = inc_table.add_row().cells
                row_cells[0].text = inc.get("incident_id", "N/A")
                row_cells[1].text = inc.get("title", "N/A")
                row_cells[2].text = inc.get("severity", "N/A")
                row_cells[3].text = inc.get("status", "N/A")
                row_cells[4].text = inc.get("service", "N/A")
                
        doc.save(str(output_path))
        return str(output_path)
    except Exception as e:
        logger.error(f"Failed to generate DOCX: {e}", exc_info=True)
        raise RuntimeError(f"python-docx compilation failed: {str(e)}")

def generate_excel_report(data: Dict[str, Any], output_path: Path) -> str:
    """
    Generates a Microsoft Excel (XLSX) spreadsheet.
    """
    logger.info(f"Generating Excel spreadsheet at {output_path}...")
    try:
        wb = openpyxl.Workbook()
        
        # Sheet 1: Summary Stats
        ws1 = wb.active
        ws1.title = "Summary Stats"
        ws1.append(["Operational Incident Analytics Report"])
        ws1.append([])
        ws1.append(["Metric", "Value"])
        
        stats = data.get("stats", {})
        ws1.append(["Total Incidents Found", stats.get("total_count", 0)])
        ws1.append(["Open Incidents", stats.get("open_count", 0)])
        ws1.append(["Resolved Incidents", stats.get("resolved_count", 0)])
        ws1.append(["Average Resolution Time (hrs)", stats.get("avg_resolution_time_hours", 0.0)])
        
        # Sheet 2: Incident Logs
        ws2 = wb.create_sheet(title="Incident Logs")
        incidents = data.get("incidents", [])
        if incidents:
            ws2.append(["Incident ID", "Title", "Description", "Severity", "Status", "Service", "Assigned Team", "Created At", "Resolved At"])
            for inc in incidents:
                ws2.append([
                    inc.get("incident_id"),
                    inc.get("title"),
                    inc.get("description"),
                    inc.get("severity"),
                    inc.get("status"),
                    inc.get("service"),
                    inc.get("assigned_team"),
                    inc.get("created_at"),
                    inc.get("resolved_at")
                ])
                
        wb.save(str(output_path))
        return str(output_path)
    except Exception as e:
        logger.error(f"Failed to generate Excel sheet: {e}", exc_info=True)
        raise RuntimeError(f"openpyxl Excel creation failed: {str(e)}")
