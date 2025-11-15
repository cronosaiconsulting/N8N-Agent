"""
Database models for workflow generation tracking.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
import enum

Base = declarative_base()


class WorkflowStatus(str, enum.Enum):
    """Workflow generation status."""
    INTENT_PARSED = "intent_parsed"
    PLAN_CREATED = "plan_created"
    AWAITING_CONFIRMATION = "awaiting_confirmation"
    SKELETON_GENERATED = "skeleton_generated"
    PARAMETERS_FILLED = "parameters_filled"
    VALIDATION_FAILED = "validation_failed"
    VALIDATED = "validated"
    STAGED_IN_N8N = "staged_in_n8n"
    ACTIVE_IN_N8N = "active_in_n8n"
    FAILED = "failed"


class WorkflowGeneration(Base):
    """Tracks workflow generation requests and their progress."""

    __tablename__ = "workflow_generations"

    id = Column(Integer, primary_key=True, index=True)

    # User input
    user_prompt = Column(Text, nullable=False)
    recipe_type = Column(String(100), nullable=True)

    # Status tracking
    status = Column(
        Enum(WorkflowStatus),
        default=WorkflowStatus.INTENT_PARSED,
        nullable=False,
        index=True
    )

    # Agent outputs (stored as JSON)
    optimized_prompt = Column(Text, nullable=True)  # Agent G output
    prompt_confidence = Column(Integer, nullable=True)  # 0-100 from Agent G
    parsed_intent = Column(JSON, nullable=True)
    node_plan = Column(JSON, nullable=True)
    template_used = Column(String(255), nullable=True)  # Template name if used
    template_confidence = Column(Integer, nullable=True)  # 0-100 template match score
    human_readable_plan = Column(Text, nullable=True)
    workflow_skeleton = Column(JSON, nullable=True)
    final_workflow_json = Column(JSON, nullable=True)

    # Validation
    validation_errors = Column(JSON, nullable=True)
    health_score = Column(Integer, nullable=True)  # 0-100 from advanced validator
    required_credentials = Column(JSON, nullable=True)  # List of required credentials
    repair_attempts = Column(Integer, default=0)

    # n8n integration
    n8n_workflow_id = Column(String(100), nullable=True, index=True)
    n8n_workflow_name = Column(String(255), nullable=True)
    is_active = Column(Integer, default=0)  # 0 = inactive, 1 = active

    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    error_message = Column(Text, nullable=True)

    def __repr__(self):
        return f"<WorkflowGeneration(id={self.id}, status={self.status})>"
