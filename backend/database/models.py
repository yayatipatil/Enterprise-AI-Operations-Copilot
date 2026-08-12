from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Date, ForeignKey, Text
from backend.database.database import Base

class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(String(50), unique=True, index=True, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    severity = Column(String(20), nullable=False)  # S1, S2, S3
    status = Column(String(50), nullable=False, default="Open")  # Open, Resolved
    service = Column(String(100), nullable=False)  # e.g., VPN, Auth, Billing
    assigned_team = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(String(50), unique=True, index=True, nullable=False)
    title = Column(String(255), nullable=False)
    category = Column(String(100), nullable=False)  # Access, Hardware, Software
    priority = Column(String(20), nullable=False)  # Low, Medium, High, Critical
    status = Column(String(50), nullable=False, default="Open")  # Open, Closed
    assigned_team = Column(String(100))
    created_at = Column(DateTime, default=datetime.utcnow)

class CloudCost(Base):
    __tablename__ = "cloud_costs"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False)
    service = Column(String(100), nullable=False)  # EC2, RDS, S3, Lambda
    region = Column(String(50), nullable=False)  # us-east-1, eu-west-1
    cost = Column(Float, nullable=False)

class CloudResource(Base):
    __tablename__ = "cloud_resources"

    id = Column(Integer, primary_key=True, index=True)
    resource_id = Column(String(100), unique=True, index=True, nullable=False)
    service = Column(String(100), nullable=False)  # EC2, RDS, S3, etc.
    resource_type = Column(String(100), nullable=False)  # t3.medium, db.m5.large
    region = Column(String(50), nullable=False)
    utilization = Column(Float, nullable=False)  # Percentage (e.g. 5.5 for CPU)
    monthly_cost = Column(Float, nullable=False)
    status = Column(String(50), nullable=False, default="active")  # active, unused, terminated, pending_deletion

class AgentRun(Base):
    __tablename__ = "agent_runs"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String(100), unique=True, index=True, nullable=False)
    user_request = Column(Text, nullable=False)
    agent_type = Column(String(50), nullable=False)  # incident, multi-agent
    status = Column(String(50), nullable=False, default="running")  # running, awaiting_approval, completed, failed
    plan = Column(Text, nullable=True)  # JSON serialized steps plan
    logs = Column(Text, nullable=True)  # JSON serialized logs
    results = Column(Text, nullable=True)  # JSON serialized values/recs
    report_path = Column(String(255), nullable=True)
    final_answer = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    action = Column(String(100), nullable=False)
    actor = Column(String(100), nullable=False)
    details = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)
    client_name = Column(String(100), unique=True, index=True, nullable=False)
    website_url = Column(String(255), nullable=False)
    industry = Column(String(100), nullable=False)
    status = Column(String(50), nullable=False, default="Active")

class ClientGithub(Base):
    __tablename__ = "client_github"

    id = Column(Integer, primary_key=True, index=True)
    client_name = Column(String(100), unique=True, index=True, nullable=False)
    github_organization = Column(String(100), nullable=False)
    company_website = Column(String(255), nullable=True)
    industry = Column(String(100), nullable=True)
    status = Column(String(50), nullable=False, default="Active")


