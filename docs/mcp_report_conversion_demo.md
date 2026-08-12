# Phase 4 — True MCP PDF Report Conversion Demonstration

This document demonstrates the standards-compliant Model Context Protocol (MCP) integration for converting PDF reports in the Enterprise AI Operations Copilot application.

---

## 1. Architecture Overview

The PDF report conversion capability operates strictly over the Model Context Protocol (MCP) using the official Python MCP SDK (`mcp` package) and stdio transport.

```text
+-----------------------+
|   Frontend (UI)       |
+-----------------------+
            |  POST /api/reports/{filename}/convert
            v
+-----------------------+
|  FastAPI Backend      |
+-----------------------+
            |  MCP Stdio Transport
            v
+-----------------------+
|  MCP Client           |  (backend/mcp/client/report_mcp_client.py)
+-----------------------+
            |  JSON-RPC 2.0 over Stdio (list_tools / call_tool)
            v
+-----------------------+
|  MCP Server           |  (backend/mcp/servers/report_conversion/server.py)
+-----------------------+
            |  Exposes: convert_report_format MCP Tool
            v
+-----------------------+
|  CloudConvertService  |  (backend/mcp/servers/report_conversion/services/cloudconvert_service.py)
+-----------------------+
            |  CloudConvert API (or PyMuPDF / python-docx / openpyxl local fallback)
            v
+-----------------------+
|  Converted File       |  Saved to backend/reports/{filename}.{format}
+-----------------------+
```

---

## 2. MCP Tool Discovery Output

When the MCP Client initializes a session with the MCP Server, it discovers available tools exposing JSON schemas conforming to the MCP specification.

**Discovery Endpoint:** `GET /api/reports/mcp/tools`

**Raw MCP Tool Discovery Response:**

```json
{
  "mcp_server": "ReportConversionMCPServer",
  "transport": "stdio",
  "tools": [
    {
      "name": "convert_report_format",
      "description": "Converts an existing PDF report into docx, txt, xlsx, csv, or html format.",
      "input_schema": {
        "type": "object",
        "properties": {
          "report_path": {
            "title": "Report Path",
            "type": "string"
          },
          "target_format": {
            "title": "Target Format",
            "type": "string"
          }
        },
        "required": [
          "report_path",
          "target_format"
        ]
      }
    }
  ]
}
```

---

## 3. MCP Tool Invocation Demonstration

### Example 1: PDF to DOCX Conversion

**MCP Tool Call:** `convert_report_format`

**Input Payload:**
```json
{
  "report_path": "Cloud_FinOps_Audit_9922daa7.pdf",
  "target_format": "docx"
}
```

**Returned MCP Result:**
```json
{
  "status": "success",
  "original_file": "Cloud_FinOps_Audit_9922daa7.pdf",
  "converted_file": "Cloud_FinOps_Audit_9922daa7.docx",
  "target_format": "docx",
  "file_path": "D:\\Enterprise Ops Copilot\\backend\\reports\\Cloud_FinOps_Audit_9922daa7.docx",
  "message": "Successfully converted Cloud_FinOps_Audit_9922daa7.pdf to DOCX."
}
```

---

### Example 2: PDF to XLSX Conversion

**MCP Tool Call:** `convert_report_format`

**Input Payload:**
```json
{
  "report_path": "Incident_Summary_0e837786.pdf",
  "target_format": "xlsx"
}
```

**Returned MCP Result:**
```json
{
  "status": "success",
  "original_file": "Incident_Summary_0e837786.pdf",
  "converted_file": "Incident_Summary_0e837786.xlsx",
  "target_format": "xlsx",
  "file_path": "D:\\Enterprise Ops Copilot\\backend\\reports\\Incident_Summary_0e837786.xlsx",
  "message": "Successfully converted Incident_Summary_0e837786.pdf to XLSX."
}
```

---

## 4. MCP Server Logging Trace

The MCP Server outputs structured server-side logs without leaking sensitive credentials:

```text
2026-08-09 18:25:22,869 [INFO] MCP Server: MCP Server created: ReportConversionMCPServer
2026-08-09 18:25:22,869 [INFO] MCP Server: MCP Server started
2026-08-09 18:25:22,965 [INFO] MCP Server: Tool called: convert_report_format | Input report: Cloud_FinOps_Audit_9922daa7.pdf | Input format: docx
2026-08-09 18:25:22,965 [INFO] MCP Server: Conversion started
2026-08-09 18:25:22,966 [INFO] mcp_server.cloudconvert: Operating in conversion mode.
2026-08-09 18:25:22,967 [INFO] mcp_server.cloudconvert: Starting conversion: Cloud_FinOps_Audit_9922daa7.pdf -> Cloud_FinOps_Audit_9922daa7.docx (docx)
2026-08-09 18:25:23,017 [INFO] mcp_server.tools.conversion: Report conversion completed: Cloud_FinOps_Audit_9922daa7.docx
2026-08-09 18:25:23,017 [INFO] MCP Server: Conversion completed: Cloud_FinOps_Audit_9922daa7.docx
```

---

## 5. Security Enforcements

1. **Path Traversal Protection:** Input paths are constrained to `settings.REPORTS_DIR` via absolute path containment checks (`relative_to`). Attempts like `../../etc/passwd` return `403 Unauthorized report access`.
2. **Format Allowlist Validation:** Target formats are checked against `{"docx", "txt", "xlsx", "csv", "html"}`. Unsupported formats return `400 Bad Request`.
3. **API Key Isolation:** `CLOUDCONVERT_API_KEY` environment variables are read exclusively within the MCP Server process and are never returned to the frontend or saved in client-side state.
