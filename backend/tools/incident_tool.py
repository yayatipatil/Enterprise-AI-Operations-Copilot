import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from backend.database.database import SessionLocal
from backend.database.models import Incident
from backend.tools.registry import tool_registry

logger = logging.getLogger(__name__)

SEVERITY_MAPPING = {
    "S1": "S1",
    "S2": "S2",
    "S3": "S3",
    "CRITICAL": "S1",
    "HIGH": "S2",
    "MEDIUM": "S3",
    "LOW": "S3"
}

def get_incidents(days: Any = 30, 
                  severity: Optional[str] = None,
                  service: Optional[str] = None,
                  status: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Retrieve incident records from SQLite database for the specified past number of days.
    Validates and sanitizes parameters for severity, service, and status.
    """
    # 1. Parameter Validation & Sanitization
    try:
        days_int = int(days)
        if days_int <= 0:
            days_int = 30
    except (ValueError, TypeError):
        logger.warning(f"Invalid 'days' parameter '{days}'. Defaulting to 30.")
        days_int = 30

    normalized_severity = None
    if severity and str(severity).strip().upper() != "ALL":
        raw_sev = str(severity).strip().upper()
        normalized_severity = SEVERITY_MAPPING.get(raw_sev, raw_sev if raw_sev in ["S1", "S2", "S3"] else None)
        if not normalized_severity:
            logger.warning(f"Unrecognized severity level '{severity}'. Ignoring severity filter.")

    db = SessionLocal()
    try:
        cutoff_date = datetime.utcnow() - timedelta(days=days_int)
        query = db.query(Incident).filter(Incident.created_at >= cutoff_date)
        
        if normalized_severity:
            query = query.filter(Incident.severity == normalized_severity)
            
        if service and str(service).strip().lower() != "all":
            query = query.filter(Incident.service.ilike(f"%{str(service).strip()}%"))
            
        if status and str(status).strip().lower() != "all":
            query = query.filter(Incident.status.ilike(f"%{str(status).strip()}%"))
            
        incidents = query.order_by(Incident.created_at.desc()).all()
        
        results = []
        for inc in incidents:
            res_hours = None
            if inc.resolved_at and inc.created_at:
                diff = inc.resolved_at - inc.created_at
                res_hours = round(diff.total_seconds() / 3600, 2)
                
            results.append({
                "incident_id": inc.incident_id,
                "title": inc.title,
                "description": inc.description,
                "severity": inc.severity,
                "status": inc.status,
                "service": inc.service,
                "assigned_team": inc.assigned_team,
                "created_at": inc.created_at.isoformat() if inc.created_at else None,
                "resolved_at": inc.resolved_at.isoformat() if inc.resolved_at else None,
                "resolution_time_hours": res_hours
            })
            
        logger.info(f"Retrieved {len(results)} incidents from DB (past {days_int} days, severity={normalized_severity}, service={service}).")
        return results
    except Exception as e:
        logger.error(f"Error querying incidents from DB: {e}", exc_info=True)
        raise RuntimeError(f"Database query failed: {str(e)}")
    finally:
        db.close()

# Register tool
tool_registry.register(
    name="get_incidents",
    description="Queries SQLite database for IT operational incident records. Parameters: days (int), severity ('S1', 'S2', 'S3', or 'Critical'/'High'/'Medium'), service (str), status ('Open', 'Resolved').",
    category="data",
    func=get_incidents,
    input_schema={"days": "int (default 30)", "severity": "Optional[str]", "service": "Optional[str]", "status": "Optional[str]"}
)
