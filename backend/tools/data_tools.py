import logging
from datetime import datetime, timedelta, date
from typing import List, Dict, Any, Optional
from backend.database.database import SessionLocal
from backend.database.models import CloudCost, CloudResource, Incident, Ticket
from backend.tools.registry import tool_registry
from backend.tools.incident_tool import get_incidents
from backend.tools.ticket_tool import get_tickets

logger = logging.getLogger(__name__)

def get_cloud_costs(days: int = 30,
                    service: Optional[str] = None,
                    region: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Query cloud expenditure entries from database for past N days.
    """
    db = SessionLocal()
    try:
        cutoff = date.today() - timedelta(days=days)
        query = db.query(CloudCost).filter(CloudCost.date >= cutoff)
        
        if service and service.lower() != "all":
            query = query.filter(CloudCost.service.ilike(f"%{service}%"))
            
        if region and region.lower() != "all":
            query = query.filter(CloudCost.region.ilike(f"%{region}%"))
            
        costs = query.order_by(CloudCost.date.desc()).all()
        
        results = []
        for c in costs:
            results.append({
                "id": c.id,
                "date": c.date.isoformat() if isinstance(c.date, (date, datetime)) else str(c.date),
                "service": c.service,
                "region": c.region,
                "cost": float(c.cost)
            })
        logger.info(f"Retrieved {len(results)} cloud cost entries from DB.")
        return results
    except Exception as e:
        logger.error(f"Error querying cloud costs: {e}", exc_info=True)
        raise RuntimeError(f"Cloud cost query failed: {str(e)}")
    finally:
        db.close()

def get_cloud_resources(service: Optional[str] = None,
                        region: Optional[str] = None,
                        status: Optional[str] = None) -> List[Dict[str, Any]]:
    """
    Query inventory of cloud compute and storage resources.
    """
    db = SessionLocal()
    try:
        query = db.query(CloudResource)
        
        if service and service.lower() != "all":
            query = query.filter(CloudResource.service.ilike(f"%{service}%"))
            
        if region and region.lower() != "all":
            query = query.filter(CloudResource.region.ilike(f"%{region}%"))
            
        if status and status.lower() != "all":
            query = query.filter(CloudResource.status.ilike(f"%{status}%"))
            
        resources = query.all()
        
        results = []
        for r in resources:
            results.append({
                "resource_id": r.resource_id,
                "service": r.service,
                "resource_type": r.resource_type,
                "region": r.region,
                "utilization": float(r.utilization),
                "monthly_cost": float(r.monthly_cost),
                "status": r.status
            })
        logger.info(f"Retrieved {len(results)} cloud resource entries from DB.")
        return results
    except Exception as e:
        logger.error(f"Error querying cloud resources: {e}", exc_info=True)
        raise RuntimeError(f"Cloud resource query failed: {str(e)}")
    finally:
        db.close()

def query_database(entity_type: str,
                   filters: Optional[Dict[str, Any]] = None,
                   limit: int = 100) -> List[Dict[str, Any]]:
    """
    Generic safe database query runner for predefined entities (incidents, tickets, cloud_costs, cloud_resources).
    Uses validated ORM parameter mapping to prevent SQL injection vulnerabilities.
    """
    filters = filters or {}
    entity_type = entity_type.lower()
    
    if entity_type == "incidents":
        days = int(filters.get("days", 30))
        severity = filters.get("severity")
        service = filters.get("service")
        status = filters.get("status")
        return get_incidents(days=days, severity=severity, service=service, status=status)
    elif entity_type == "tickets":
        days = int(filters.get("days", 30))
        priority = filters.get("priority")
        category = filters.get("category")
        search_term = filters.get("search_term")
        return get_tickets(days=days, priority=priority, category=category, search_term=search_term)
    elif entity_type in ["cloud_costs", "costs"]:
        days = int(filters.get("days", 30))
        service = filters.get("service")
        region = filters.get("region")
        return get_cloud_costs(days=days, service=service, region=region)
    elif entity_type in ["cloud_resources", "resources"]:
        service = filters.get("service")
        region = filters.get("region")
        status = filters.get("status")
        return get_cloud_resources(service=service, region=region, status=status)
    else:
        raise ValueError(f"Unsupported database entity type '{entity_type}'. Allowed: 'incidents', 'tickets', 'cloud_costs', 'cloud_resources'.")

# Register tools in registry
tool_registry.register(
    name="get_cloud_costs",
    description="Queries cloud expenditure entries from SQLite database. Accepts parameters: days, service ('EC2', 'RDS', 'S3', 'Lambda'), region ('us-east-1', 'eu-west-1').",
    category="data",
    func=get_cloud_costs,
    input_schema={"days": "int (default 30)", "service": "Optional[str]", "region": "Optional[str]"}
)

tool_registry.register(
    name="get_cloud_resources",
    description="Queries cloud resource inventory and utilization metrics from database. Accepts parameters: service, region, status ('active', 'unused').",
    category="data",
    func=get_cloud_resources,
    input_schema={"service": "Optional[str]", "region": "Optional[str]", "status": "Optional[str]"}
)

tool_registry.register(
    name="query_database",
    description="Safely queries structured enterprise database entities ('incidents', 'tickets', 'cloud_costs', 'cloud_resources') with parameter filters.",
    category="data",
    func=query_database,
    input_schema={"entity_type": "str", "filters": "Optional[dict]", "limit": "int"}
)
