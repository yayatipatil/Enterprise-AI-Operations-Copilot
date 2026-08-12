import logging
import pandas as pd
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

def analyze_incidents(incidents: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Performs deterministic calculations and statistics on a list of incidents using Pandas.
    """
    if not incidents:
        logger.warning("Empty incident list provided for analysis.")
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
        # Load list of dicts into DataFrame
        df = pd.DataFrame(incidents)
        
        # 1. Total incidents count
        total_count = len(df)
        
        # 2. Severity distribution
        severity_dist = df["severity"].value_counts().to_dict()
        
        # 3. Status distribution
        status_dist = df["status"].value_counts().to_dict()
        
        # 4. Resolved vs Open Counts
        resolved_count = int((df["status"] == "Resolved").sum())
        open_count = int((df["status"] == "Open").sum())
        
        # 5. Average resolution time (hours)
        avg_res_time = 0.0
        if "resolution_time_hours" in df.columns:
            # Drop null/empty values and calculate mean
            resolved_times = df["resolution_time_hours"].dropna()
            if not resolved_times.empty:
                avg_res_time = float(resolved_times.mean())
                
        # 6. Service frequency
        service_freq = df["service"].value_counts().to_dict()
        
        # 7. Team distribution
        team_dist = df["assigned_team"].value_counts().to_dict()
        
        analysis = {
            "total_count": total_count,
            "severity_distribution": {k: int(v) for k, v in severity_dist.items()},
            "status_distribution": {k: int(v) for k, v in status_dist.items()},
            "avg_resolution_time_hours": round(avg_res_time, 2),
            "resolved_count": resolved_count,
            "open_count": open_count,
            "service_frequency": {k: int(v) for k, v in service_freq.items()},
            "assigned_team_distribution": {k: int(v) for k, v in team_dist.items()}
        }
        
        logger.info(f"Analyzed {total_count} incidents successfully.")
        return analysis
    except Exception as e:
        logger.error(f"Error analyzing incidents with Pandas: {e}", exc_info=True)
        raise RuntimeError(f"Pandas analytics failed: {str(e)}")
