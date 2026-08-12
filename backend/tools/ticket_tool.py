import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from backend.database.database import SessionLocal
from backend.database.models import Ticket
from backend.tools.registry import tool_registry

logger = logging.getLogger(__name__)

PRIORITY_MAPPING = {
    "CRITICAL": "Critical",
    "HIGH": "High",
    "MEDIUM": "Medium",
    "LOW": "Low",
    "S1": "Critical",
    "S2": "High",
    "S3": "Medium"
}

CATEGORY_MAPPING = {
    "ACCESS": "Access",
    "HARDWARE": "Hardware",
    "SOFTWARE": "Software"
}

def get_tickets(days: Any = 30, 
                priority: Optional[str] = None,
                category: Optional[str] = None,
                search_term: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Retrieve support ticket records from SQLite database for past N days.
    Validates and sanitizes priority, category, and date range parameters.
    """
    # 1. Parameter Validation & Sanitization
    try:
        days_int = int(days)
        if days_int <= 0:
            days_int = 30
    except (ValueError, TypeError):
        logger.warning(f"Invalid 'days' parameter '{days}'. Defaulting to 30.")
        days_int = 30

    normalized_priority = None
    if priority and str(priority).strip().lower() != "all":
        raw_prio = str(priority).strip().upper()
        normalized_priority = PRIORITY_MAPPING.get(raw_prio, str(priority).strip().capitalize())

    normalized_category = None
    if category and str(category).strip().lower() != "all":
        raw_cat = str(category).strip().upper()
        normalized_category = CATEGORY_MAPPING.get(raw_cat, str(category).strip().capitalize())

    db = SessionLocal()
    try:
        cutoff_date = datetime.utcnow() - timedelta(days=days_int)
        query = db.query(Ticket).filter(Ticket.created_at >= cutoff_date)
        
        if normalized_priority:
            query = query.filter(Ticket.priority.ilike(f"%{normalized_priority}%"))
            
        if normalized_category:
            query = query.filter(Ticket.category.ilike(f"%{normalized_category}%"))
            
        if search_term and str(search_term).strip():
            term = str(search_term).strip()
            query = query.filter(
                (Ticket.title.ilike(f"%{term}%")) | 
                (Ticket.category.ilike(f"%{term}%"))
            )
            
        tickets = query.order_by(Ticket.created_at.desc()).all()
        
        results = []
        for t in tickets:
            results.append({
                "ticket_id": t.ticket_id,
                "title": t.title,
                "category": t.category,
                "priority": t.priority,
                "status": t.status,
                "assigned_team": t.assigned_team,
                "created_at": t.created_at.isoformat() if t.created_at else None
            })
            
        logger.info(f"Retrieved {len(results)} tickets from DB (past {days_int} days, priority={normalized_priority}, category={normalized_category}, search={search_term}).")
        return results
    except Exception as e:
        logger.error(f"Error querying tickets from DB: {e}", exc_info=True)
        raise RuntimeError(f"Database query failed: {str(e)}")
    finally:
        db.close()

tool_registry.register(
    name="get_tickets",
    description="Queries SQLite database for support ticket records. Parameters: days (int), priority ('Low', 'Medium', 'High', 'Critical'), category ('Access', 'Hardware', 'Software'), search_term (str).",
    category="data",
    func=get_tickets,
    input_schema={"days": "int (default 30)", "priority": "Optional[str]", "category": "Optional[str]", "search_term": "Optional[str]"}
)
