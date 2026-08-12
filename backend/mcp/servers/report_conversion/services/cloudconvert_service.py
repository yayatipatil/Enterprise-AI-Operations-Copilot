import os
import logging
import time
import json
import fitz  # PyMuPDF
import docx
import pandas as pd
from pathlib import Path
from typing import Dict, Any, Optional

logger = logging.getLogger("mcp_server.cloudconvert")

class CloudConvertService:
    """
    Service for converting PDF documents into DOCX, TXT, XLSX, CSV, or HTML format.
    Supports official CloudConvert API calls with fallback to local high-fidelity conversion.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("CLOUDCONVERT_API_KEY")
        self.use_real_api = bool(
            self.api_key and 
            self.api_key.strip() and 
            self.api_key not in ["your_api_key", "your_cloudconvert_api_key_here", "dummy_key"]
        )
        
        if self.use_real_api:
            try:
                import cloudconvert
                self.cloudconvert_sdk = cloudconvert.Api(api_key=self.api_key)
                logger.info("CloudConvert API SDK initialized successfully.")
            except Exception as e:
                logger.warning(f"Could not initialize CloudConvert SDK ({e}). Falling back to local converter.")
                self.use_real_api = False
        else:
            logger.info("CloudConvert API key not configured or set to placeholder. Operating in local conversion mode.")

    def convert_document(self, input_pdf_path: str, output_path: str, target_format: str) -> Dict[str, Any]:
        """
        Converts input PDF into requested target format.
        """
        input_path = Path(input_pdf_path)
        output_path_obj = Path(output_path)
        target_format = target_format.lower().strip()

        if not input_path.exists():
            raise FileNotFoundError(f"Input PDF file not found: {input_pdf_path}")

        logger.info(f"Starting conversion: {input_path.name} -> {output_path_obj.name} ({target_format})")

        if self.use_real_api:
            try:
                return self._convert_via_cloudconvert(input_path, output_path_obj, target_format)
            except Exception as e:
                logger.error(f"CloudConvert API conversion failed: {e}. Attempting local conversion fallback.", exc_info=True)
                return self._convert_locally(input_path, output_path_obj, target_format)
        else:
            return self._convert_locally(input_path, output_path_obj, target_format)

    def _convert_via_cloudconvert(self, input_path: Path, output_path: Path, target_format: str) -> Dict[str, Any]:
        """
        Executes conversion via official CloudConvert API.
        """
        import cloudconvert
        
        # Create CloudConvert Job
        job = self.cloudconvert_sdk.Job.create(payload={
            "tasks": {
                "upload-file": {
                    "operation": "import/upload"
                },
                "convert-file": {
                    "operation": "convert",
                    "input": ["upload-file"],
                    "output_format": target_format,
                    "engine": "office" if target_format in ["docx", "xlsx"] else "default"
                },
                "export-file": {
                    "operation": "export/url",
                    "input": ["convert-file"]
                }
            }
        })
        
        upload_task_id = job['tasks'][0]['id']
        upload_task = self.cloudconvert_sdk.Task.find(id=upload_task_id)
        
        # Upload the PDF file
        self.cloudconvert_sdk.Task.upload(
            file_name=str(input_path),
            task=upload_task
        )

        # Wait for job completion
        job = self.cloudconvert_sdk.Job.wait(id=job['id'])
        
        # Download output file
        export_task = None
        for task in job.get("tasks", []):
            if task.get("operation") == "export/url" and task.get("status") == "finished":
                export_task = task
                break
                
        if not export_task or not export_task.get("results", {}).get("files"):
            raise RuntimeError("CloudConvert export task did not return output files.")

        file_url = export_task["results"]["files"][0]["url"]
        self.cloudconvert_sdk.Task.download(file_name=str(output_path), url=file_url)

        return {
            "status": "success",
            "method": "cloudconvert_api",
            "original_file": input_path.name,
            "converted_file": output_path.name,
            "target_format": target_format,
            "file_path": str(output_path),
            "message": f"Successfully converted {input_path.name} to {target_format.upper()} via CloudConvert API."
        }

    def _convert_locally(self, input_path: Path, output_path: Path, target_format: str) -> Dict[str, Any]:
        """
        Local conversion fallback using PyMuPDF, python-docx, openpyxl, and pandas.
        """
        doc = fitz.open(input_path)
        pages_text = []
        for page in doc:
            pages_text.append(page.get_text("text"))

        full_text = "\n\n".join(pages_text)

        if target_format == "txt":
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(full_text)

        elif target_format == "docx":
            word_doc = docx.Document()
            word_doc.add_heading(input_path.stem.replace("_", " "), level=1)
            
            for p_idx, p_text in enumerate(pages_text):
                if p_idx > 0:
                    word_doc.add_page_break()
                lines = [line.strip() for line in p_text.splitlines() if line.strip()]
                for line in lines:
                    if line.isupper() and len(line) < 60:
                        word_doc.add_heading(line, level=2)
                    else:
                        word_doc.add_paragraph(line)
                        
            word_doc.save(output_path)

        elif target_format in ["xlsx", "csv"]:
            # Parse text into structured table rows
            rows = []
            for page_num, p_text in enumerate(pages_text, 1):
                lines = [line.strip() for line in p_text.splitlines() if line.strip()]
                for line in lines:
                    # Attempt simple CSV/delimiter split or line key-value split
                    if ":" in line:
                        parts = line.split(":", 1)
                        rows.append({"Page": page_num, "Field": parts[0].strip(), "Value": parts[1].strip()})
                    elif "," in line:
                        parts = [p.strip() for p in line.split(",")]
                        rows.append({"Page": page_num, "Col1": parts[0], "Col2": parts[1] if len(parts)>1 else "", "Col3": parts[2] if len(parts)>2 else ""})
                    else:
                        rows.append({"Page": page_num, "Content": line, "Value": ""})
            
            df = pd.DataFrame(rows)
            if df.empty:
                df = pd.DataFrame([{"Content": full_text}])

            if target_format == "xlsx":
                df.to_excel(output_path, index=False, engine="openpyxl")
            else:
                df.to_csv(output_path, index=False, encoding="utf-8")

        elif target_format == "html":
            html_pages = []
            for page in doc:
                html_pages.append(page.get_text("html"))
            
            combined_html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{input_path.stem}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 2rem; background: #0f172a; color: #f8fafc; }}
        .page {{ background: #1e293b; padding: 2rem; border-radius: 8px; margin-bottom: 2rem; border: 1px solid #334155; }}
    </style>
</head>
<body>
    <div class="header"><h1>{input_path.stem.replace('_', ' ')}</h1></div>
    {"".join(f'<div class="page">{hp}</div>' for hp in html_pages)}
</body>
</html>"""
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(combined_html)

        else:
            raise ValueError(f"Unsupported target format: {target_format}")

        doc.close()

        return {
            "status": "success",
            "method": "local_fallback",
            "original_file": input_path.name,
            "converted_file": output_path.name,
            "target_format": target_format,
            "file_path": str(output_path),
            "message": f"Successfully converted {input_path.name} to {target_format.upper()}."
        }
