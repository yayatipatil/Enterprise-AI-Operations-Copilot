import logging
import pandas as pd
from typing import List, Dict, Any, Optional
from backend.tools.registry import tool_registry

logger = logging.getLogger(__name__)

def analyze_incidents(incidents: Any) -> Dict[str, Any]:
    """
    Performs deterministic aggregation and statistics on incidents using Pandas.
    Safely handles non-list or empty inputs.
    """
    if not incidents or not isinstance(incidents, list):
        logger.warning(f"Invalid or empty incident list provided for analysis: {type(incidents)}.")
        return {
            "total_count": 0,
            "severity_distribution": {},
            "status_distribution": {},
            "avg_resolution_time_hours": 0.0,
            "resolved_count": 0,
            "open_count": 0,
            "service_frequency": {},
            "assigned_team_distribution": {}
        }

    try:
        df = pd.DataFrame(incidents)
        if df.empty:
            return {
                "total_count": 0,
                "severity_distribution": {},
                "status_distribution": {},
                "avg_resolution_time_hours": 0.0,
                "resolved_count": 0,
                "open_count": 0,
                "service_frequency": {},
                "assigned_team_distribution": {}
            }

        total_count = len(df)
        severity_dist = df["severity"].value_counts().to_dict() if "severity" in df.columns else {}
        status_dist = df["status"].value_counts().to_dict() if "status" in df.columns else {}
        
        resolved_count = int((df["status"] == "Resolved").sum()) if "status" in df.columns else 0
        open_count = int((df["status"] == "Open").sum()) if "status" in df.columns else 0
        
        avg_res_time = 0.0
        if "resolution_time_hours" in df.columns:
            resolved_times = df["resolution_time_hours"].dropna()
            if not resolved_times.empty:
                avg_res_time = float(resolved_times.mean())
                
        service_freq = df["service"].value_counts().to_dict() if "service" in df.columns else {}
        team_dist = df["assigned_team"].value_counts().to_dict() if "assigned_team" in df.columns else {}
        
        analysis = {
            "total_count": total_count,
            "severity_distribution": {str(k): int(v) for k, v in severity_dist.items()},
            "status_distribution": {str(k): int(v) for k, v in status_dist.items()},
            "avg_resolution_time_hours": round(avg_res_time, 2),
            "resolved_count": resolved_count,
            "open_count": open_count,
            "service_frequency": {str(k): int(v) for k, v in service_freq.items()},
            "assigned_team_distribution": {str(k): int(v) for k, v in team_dist.items()}
        }
        logger.info(f"Analyzed {total_count} incidents successfully.")
        return analysis
    except Exception as e:
        logger.error(f"Error analyzing incidents with Pandas: {e}", exc_info=True)
        return {
            "total_count": 0,
            "severity_distribution": {},
            "status_distribution": {},
            "avg_resolution_time_hours": 0.0,
            "resolved_count": 0,
            "open_count": 0,
            "service_frequency": {},
            "assigned_team_distribution": {},
            "error": str(e)
        }

def analyze_tickets(tickets: Any) -> Dict[str, Any]:
    """
    Performs deterministic calculations on support ticket records.
    """
    if not tickets or not isinstance(tickets, list):
        return {
            "total_tickets": 0,
            "priority_distribution": {},
            "category_distribution": {},
            "status_distribution": {},
            "top_categories": []
        }
    try:
        df = pd.DataFrame(tickets)
        if df.empty:
            return {
                "total_tickets": 0,
                "priority_distribution": {},
                "category_distribution": {},
                "status_distribution": {},
                "top_categories": []
            }
            
        total_tickets = len(df)
        priority_dist = df["priority"].value_counts().to_dict() if "priority" in df.columns else {}
        category_dist = df["category"].value_counts().to_dict() if "category" in df.columns else {}
        status_dist = df["status"].value_counts().to_dict() if "status" in df.columns else {}
        
        top_cats = [{"category": str(k), "count": int(v)} for k, v in category_dist.items()]
        
        return {
            "total_tickets": total_tickets,
            "priority_distribution": {str(k): int(v) for k, v in priority_dist.items()},
            "category_distribution": {str(k): int(v) for k, v in category_dist.items()},
            "status_distribution": {str(k): int(v) for k, v in status_dist.items()},
            "top_categories": top_cats
        }
    except Exception as e:
        logger.error(f"Error analyzing tickets with Pandas: {e}", exc_info=True)
        return {
            "total_tickets": 0,
            "priority_distribution": {},
            "category_distribution": {},
            "status_distribution": {},
            "top_categories": [],
            "error": str(e)
        }

def calculate_metrics(records: Any, group_by: Optional[str] = None) -> Dict[str, Any]:
    """
    Generic deterministic metrics aggregator for any list of record dictionaries.
    """
    if not records or not isinstance(records, list):
        return {"count": 0, "grouped": {}}
        
    try:
        df = pd.DataFrame(records)
        total_count = len(df)
        grouped_res = {}
        
        if group_by and group_by in df.columns:
            counts = df[group_by].value_counts().to_dict()
            grouped_res = {str(k): int(v) for k, v in counts.items()}
            
        return {
            "count": total_count,
            "grouped_by": group_by,
            "grouped": grouped_res
        }
    except Exception as e:
        logger.error(f"Error calculating metrics: {e}", exc_info=True)
        return {"count": 0, "grouped": {}, "error": str(e)}

def compare_periods(current_data: Any,
                    previous_data: Any,
                    key_field: Optional[str] = None) -> Dict[str, Any]:
    """
    Compares two datasets deterministically. Safely handles non-list inputs.
    """
    curr_list = current_data if isinstance(current_data, list) else []
    prev_list = previous_data if isinstance(previous_data, list) else []
    
    curr_count = len(curr_list)
    prev_count = len(prev_list)
    
    diff = curr_count - prev_count
    pct_change = round((diff / prev_count * 100.0), 2) if prev_count > 0 else (100.0 if curr_count > 0 else 0.0)
    
    curr_df = pd.DataFrame(curr_list) if curr_list else pd.DataFrame()
    prev_df = pd.DataFrame(prev_list) if prev_list else pd.DataFrame()
    
    breakdown = {}
    if key_field:
        curr_group = curr_df[key_field].value_counts().to_dict() if (not curr_df.empty and key_field in curr_df.columns) else {}
        prev_group = prev_df[key_field].value_counts().to_dict() if (not prev_df.empty and key_field in prev_df.columns) else {}
        
        all_keys = set(curr_group.keys()) | set(prev_group.keys())
        for k in all_keys:
            c = int(curr_group.get(k, 0))
            p = int(prev_group.get(k, 0))
            d = c - p
            breakdown[str(k)] = {
                "current": c,
                "previous": p,
                "difference": d
            }
            
    return {
        "current_period_count": curr_count,
        "previous_period_count": prev_count,
        "absolute_change": diff,
        "percentage_change": pct_change,
        "trend": "increased" if diff > 0 else ("decreased" if diff < 0 else "unchanged"),
        "key_field_breakdown": breakdown
    }

def identify_recurring_issues(records: Any, group_by_field: str = "service") -> Dict[str, Any]:
    """
    Identifies recurring operational friction points by grouping records.
    """
    if not records or not isinstance(records, list):
        return {"recurring_issues": []}
        
    try:
        df = pd.DataFrame(records)
        if df.empty or group_by_field not in df.columns:
            return {"recurring_issues": []}
            
        counts = df[group_by_field].value_counts()
        recurring = counts[counts > 1].to_dict()
        
        issues = []
        for category, count in recurring.items():
            sample_titles = df[df[group_by_field] == category]["title"].tolist() if "title" in df.columns else []
            issues.append({
                "category": str(category),
                "occurrence_count": int(count),
                "sample_titles": sample_titles[:3]
            })
            
        return {
            "group_by_field": group_by_field,
            "recurring_count": len(issues),
            "recurring_issues": issues
        }
    except Exception as e:
        logger.error(f"Error identifying recurring issues: {e}", exc_info=True)
        return {"recurring_issues": [], "error": str(e)}

def analyze_trends(records: Any, date_field: str = "created_at") -> Dict[str, Any]:
    """
    Performs trend analysis on timestamped operational records.
    """
    if not records or not isinstance(records, list):
        return {"trend_summary": "No valid data list available."}
        
    try:
        df = pd.DataFrame(records)
        if df.empty or date_field not in df.columns:
            return {"trend_summary": f"Date field '{date_field}' not present in records."}
            
        df[date_field] = pd.to_datetime(df[date_field])
        df = df.sort_values(date_field)
        
        first_date = df[date_field].min().strftime("%Y-%m-%d")
        last_date = df[date_field].max().strftime("%Y-%m-%d")
        total = len(df)
        
        return {
            "total_records": total,
            "earliest_date": first_date,
            "latest_date": last_date,
            "distribution_by_day": df[date_field].dt.strftime("%Y-%m-%d").value_counts().to_dict()
        }
    except Exception as e:
        logger.error(f"Error analyzing trends: {e}", exc_info=True)
        return {"trend_summary": f"Error parsing dates: {str(e)}"}

# Register tools
tool_registry.register(
    name="analyze_incidents",
    description="Calculates deterministic incident analytics using Pandas (total count, severity distribution, status, average resolution time, service frequency).",
    category="analysis",
    func=analyze_incidents,
    input_schema={"incidents": "List[Dict]"}
)

tool_registry.register(
    name="analyze_tickets",
    description="Calculates deterministic support ticket analytics using Pandas (total count, priority distribution, category breakdown, top categories).",
    category="analysis",
    func=analyze_tickets,
    input_schema={"tickets": "List[Dict]"}
)

tool_registry.register(
    name="calculate_metrics",
    description="Aggregates and counts any list of record dictionaries deterministically.",
    category="analysis",
    func=calculate_metrics,
    input_schema={"records": "List[Dict]", "group_by": "Optional[str]"}
)

tool_registry.register(
    name="compare_periods",
    description="Compares current period data against previous period data to derive volume diffs, percentage change, and trend direction.",
    category="analysis",
    func=compare_periods,
    input_schema={"current_data": "List[Dict]", "previous_data": "List[Dict]", "key_field": "Optional[str]"}
)

tool_registry.register(
    name="identify_recurring_issues",
    description="Finds recurring issues and clusters by grouping field (e.g. service, category).",
    category="analysis",
    func=identify_recurring_issues,
    input_schema={"records": "List[Dict]", "group_by_field": "str"}
)

tool_registry.register(
    name="analyze_trends",
    description="Analyzes time-series date distributions for operational tickets or incidents.",
    category="analysis",
    func=analyze_trends,
    input_schema={"records": "List[Dict]", "date_field": "str"}
)
