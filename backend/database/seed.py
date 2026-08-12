import csv
import logging
from datetime import datetime, date, timedelta
from pathlib import Path
from backend.config import settings
from backend.database.database import SessionLocal, init_db, engine
from backend.database import models

logger = logging.getLogger(__name__)

def generate_csv_datasets():
    """
    Generates synthetic CSV files inside datasets/ if they don't already exist.
    """
    settings.DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    
    # 1. Incidents Dataset
    incidents_path = settings.DATASETS_DIR / "incidents.csv"
    if not incidents_path.exists():
        logger.info("Generating datasets/incidents.csv...")
        incidents_data = [
            ["incident_id", "title", "description", "severity", "status", "service", "assigned_team", "created_offset_days", "resolution_hours"],
            ["INC-001", "Database Outage in Prod", "PostgreSQL database primary node experienced memory exhaustion and restarted.", "S1", "Resolved", "Database", "SRE Team", 12, 4],
            ["INC-002", "VPN Connection Failures", "Users reporting inability to authenticate via FortiClient VPN gateway.", "S2", "Resolved", "VPN", "Network Team", 10, 8],
            ["INC-003", "Auth Service Latency Spike", "OAuth2 auth endpoint response times exceeded 5 seconds globally.", "S1", "Resolved", "Authentication", "DevOps", 8, 2],
            ["INC-004", "Billing Webhook Failures", "Stripe payment completion webhooks failing due to expired SSL cert.", "S2", "Resolved", "Billing", "Finance Apps", 6, 24],
            ["INC-005", "HR Dashboard Loading Error", "Internal employee portal throwing 500 error when viewing payslips.", "S3", "Resolved", "Portal", "IT Support", 5, 12],
            ["INC-006", "Email Delivery Blocked", "Outbound system emails getting flagged as spam due to missing DKIM record.", "S3", "Resolved", "Mail", "IT Support", 4, 36],
            ["INC-007", "AWS RDS Storage Limit Reached", "Analytics RDS instance ran out of disk space. Disk resized to 500GB.", "S1", "Resolved", "Database", "SRE Team", 3, 3],
            ["INC-008", "LDAP Sync Failure", "Active Directory to LDAP sync failed, preventing new hires from logging in.", "S2", "Resolved", "Authentication", "Network Team", 2, 6],
            ["INC-009", "Customer API Gateway 502", "Rate limiter service crashed, throwing bad gateway error for public APIs.", "S1", "Resolved", "Portal", "DevOps", 1, 1],
            ["INC-010", "Staging Environment Offline", "Kubernetes cluster namespace deleted by mistaken deployment script.", "S2", "Open", "DevOps", "DevOps", 0, ""],
            ["INC-011", "Slack Alert Router Failure", "Incident alert bot failed to route webhook notifications to critical channel.", "S3", "Open", "Operations", "SRE Team", 0, ""]
        ]
        with open(incidents_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerows(incidents_data)

    # 2. Tickets Dataset
    tickets_path = settings.DATASETS_DIR / "tickets.csv"
    if not tickets_path.exists():
        logger.info("Generating datasets/tickets.csv...")
        tickets_data = [
            ["ticket_id", "title", "category", "priority", "status", "assigned_team", "created_offset_days"],
            ["TKT-101", "Request for FortiClient VPN access", "Access", "Medium", "Closed", "Network Team", 14],
            ["TKT-102", "Laptop battery replacement required", "Hardware", "Low", "Open", "IT Support", 10],
            ["TKT-103", "Software license for IntelliJ Ultimate", "Software", "Low", "Closed", "IT Support", 8],
            ["TKT-104", "Unable to access HR portal payslips", "Access", "Medium", "Closed", "IT Support", 6],
            ["TKT-105", "New monitor request for workspace setup", "Hardware", "Low", "Open", "IT Support", 4],
            ["TKT-106", "Reset temporary password for Active Directory", "Access", "High", "Closed", "IT Support", 2],
            ["TKT-107", "Jira dashboard permissions missing", "Access", "Medium", "Open", "IT Support", 1]
        ]
        with open(tickets_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerows(tickets_data)

    # 3. Cloud Costs Dataset
    costs_path = settings.DATASETS_DIR / "cloud_costs.csv"
    if not costs_path.exists():
        logger.info("Generating datasets/cloud_costs.csv...")
        costs_data = [["date", "service", "region", "cost"]]
        services = ["EC2", "RDS", "S3", "Lambda", "CloudFront"]
        regions = ["us-east-1", "eu-west-1"]
        base_costs = {"EC2": 120.0, "RDS": 85.0, "S3": 45.0, "Lambda": 8.0, "CloudFront": 15.0}
        
        # Write daily costs for past 30 days
        for day in range(30, -1, -1):
            target_date = date.today() - timedelta(days=day)
            for s in services:
                for r in regions:
                    # Introduce slight random variations
                    var = (hash(f"{target_date}-{s}-{r}") % 10) - 5
                    cost = max(1.0, base_costs[s] + var)
                    costs_data.append([target_date.isoformat(), s, r, round(cost, 2)])
                    
        with open(costs_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerows(costs_data)

    # 4. Cloud Resources Dataset
    resources_path = settings.DATASETS_DIR / "cloud_resources.csv"
    if not resources_path.exists():
        logger.info("Generating datasets/cloud_resources.csv...")
        resources_data = [
            ["resource_id", "service", "resource_type", "region", "utilization", "monthly_cost", "status"],
            ["i-04f828a21f8a8", "EC2", "m5.large", "us-east-1", 72.5, 96.00, "active"],
            ["i-0c1a932b70f3f", "EC2", "t3.xlarge", "us-east-1", 2.3, 146.00, "unused"], # Unused resource
            ["i-0df78ca39a7b1", "EC2", "t3.medium", "eu-west-1", 1.2, 36.50, "unused"], # Unused resource
            ["db-prod-cluster", "RDS", "db.r5.xlarge", "us-east-1", 64.0, 380.00, "active"],
            ["db-test-dev", "RDS", "db.m5.large", "eu-west-1", 3.1, 120.00, "unused"], # Unused resource
            ["s3-logs-bucket", "S3", "Standard Storage", "us-east-1", 12.0, 150.00, "active"],
            ["s3-dev-backup-test", "S3", "Standard Storage", "eu-west-1", 0.5, 45.00, "unused"], # Unused resource
            ["lambda-data-loader", "Lambda", "1024MB Memory", "us-east-1", 15.0, 25.00, "active"]
        ]
        with open(resources_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerows(resources_data)

def seed_database():
    """
    Seeds database tables with the CSV data.
    """
    # Ensure tables exist
    init_db()
    
    db = SessionLocal()
    try:
        # 1. Seed Incidents
        if db.query(models.Incident).count() == 0:
            logger.info("Seeding database incidents...")
            incidents_path = settings.DATASETS_DIR / "incidents.csv"
            with open(incidents_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    created_time = datetime.utcnow() - timedelta(days=int(row["created_offset_days"]))
                    resolved_time = None
                    if row["resolution_hours"]:
                        resolved_time = created_time + timedelta(hours=int(row["resolution_hours"]))
                        
                    incident = models.Incident(
                        incident_id=row["incident_id"],
                        title=row["title"],
                        description=row["description"],
                        severity=row["severity"],
                        status=row["status"],
                        service=row["service"],
                        assigned_team=row["assigned_team"],
                        created_at=created_time,
                        resolved_at=resolved_time
                    )
                    db.add(incident)

        # 2. Seed Tickets
        if db.query(models.Ticket).count() == 0:
            logger.info("Seeding database tickets...")
            tickets_path = settings.DATASETS_DIR / "tickets.csv"
            with open(tickets_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    created_time = datetime.utcnow() - timedelta(days=int(row["created_offset_days"]))
                    ticket = models.Ticket(
                        ticket_id=row["ticket_id"],
                        title=row["title"],
                        category=row["category"],
                        priority=row["priority"],
                        status=row["status"],
                        assigned_team=row["assigned_team"],
                        created_at=created_time
                    )
                    db.add(ticket)

        # 3. Seed Cloud Costs
        if db.query(models.CloudCost).count() == 0:
            logger.info("Seeding database cloud costs...")
            costs_path = settings.DATASETS_DIR / "cloud_costs.csv"
            with open(costs_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    cost_entry = models.CloudCost(
                        date=date.fromisoformat(row["date"]),
                        service=row["service"],
                        region=row["region"],
                        cost=float(row["cost"])
                    )
                    db.add(cost_entry)

        # 4. Seed Cloud Resources
        if db.query(models.CloudResource).count() == 0:
            logger.info("Seeding database cloud resources...")
            resources_path = settings.DATASETS_DIR / "cloud_resources.csv"
            with open(resources_path, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    res_entry = models.CloudResource(
                        resource_id=row["resource_id"],
                        service=row["service"],
                        resource_type=row["resource_type"],
                        region=row["region"],
                        utilization=float(row["utilization"]),
                        monthly_cost=float(row["monthly_cost"]),
                        status=row["status"]
                    )
                    db.add(res_entry)

        # 5. Seed Enterprise Clients
        if db.query(models.Client).count() == 0:
            logger.info("Seeding enterprise clients...")
            sample_clients = [
                ("Microsoft", "https://www.microsoft.com", "Technology", "Active"),
                ("IBM", "https://www.ibm.com", "Technology", "Active"),
                ("Tata Consultancy Services (TCS)", "https://www.tcs.com", "IT Services", "Active"),
                ("Infosys", "https://www.infosys.com", "IT Services", "Active"),
                ("Wipro", "https://www.wipro.com", "IT Services", "Active"),
                ("Accenture", "https://www.accenture.com", "Consulting", "Active"),
                ("Capgemini", "https://www.capgemini.com", "Consulting", "Active"),
                ("Cognizant", "https://www.cognizant.com", "IT Services", "Active")
            ]
            for name, url, ind, status in sample_clients:
                client_entry = models.Client(
                    client_name=name,
                    website_url=url,
                    industry=ind,
                    status=status
                )
                db.add(client_entry)

        # 6. Seed Client GitHub Organizations
        if db.query(models.ClientGithub).count() == 0:
            logger.info("Seeding client GitHub organizations...")
            sample_github_clients = [
                ("Microsoft", "microsoft", "https://www.microsoft.com", "Technology", "Active"),
                ("Google", "google", "https://www.google.com", "Technology", "Active"),
                ("IBM", "IBM", "https://www.ibm.com", "Technology", "Active"),
                ("Netflix", "Netflix", "https://www.netflix.com", "Entertainment & Tech", "Active"),
                ("Red Hat", "redhat-developer", "https://www.redhat.com", "Open Source & Cloud", "Active"),
                ("Kubernetes", "kubernetes", "https://kubernetes.io", "Cloud & DevOps", "Active"),
                ("HashiCorp", "hashicorp", "https://www.hashicorp.com", "Infrastructure & DevOps", "Active"),
                ("Grafana Labs", "grafana", "https://grafana.com", "Monitoring & Observability", "Active")
            ]
            for name, org, url, ind, status in sample_github_clients:
                gh_entry = models.ClientGithub(
                    client_name=name,
                    github_organization=org,
                    company_website=url,
                    industry=ind,
                    status=status
                )
                db.add(gh_entry)

        db.commit()
        logger.info("Database seeding finished successfully.")
    except Exception as e:
        db.rollback()
        logger.error(f"Error seeding database: {e}", exc_info=True)
        raise e
    finally:
        db.close()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    generate_csv_datasets()
    seed_database()
