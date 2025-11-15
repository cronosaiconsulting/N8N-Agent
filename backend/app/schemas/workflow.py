"""
Pydantic schemas for workflow generation pipeline.
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


# ============================================================================
# API Request/Response Schemas
# ============================================================================

class WorkflowGenerateRequest(BaseModel):
    """Request to generate a workflow from natural language."""
    prompt: str = Field(..., description="Natural language description of the workflow")
    recipe_type: Optional[str] = Field(None, description="Optional recipe type hint")


class WorkflowGenerateResponse(BaseModel):
    """Response after initiating workflow generation."""
    workflow_id: int
    status: str
    human_readable_plan: Optional[str] = None
    awaiting_confirmation: bool = False


class WorkflowConfirmationRequest(BaseModel):
    """User confirmation to proceed with workflow generation."""
    workflow_id: int
    confirmed: bool
    feedback: Optional[str] = None


class WorkflowStatusResponse(BaseModel):
    """Current status of a workflow generation."""
    workflow_id: int
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    optimized_prompt: Optional[str] = None
    prompt_confidence: Optional[int] = None  # 0-100
    template_used: Optional[str] = None
    template_confidence: Optional[int] = None  # 0-100
    human_readable_plan: Optional[str] = None
    health_score: Optional[int] = None  # 0-100
    required_credentials: Optional[List[str]] = None
    final_workflow_json: Optional[Dict[str, Any]] = None
    n8n_workflow_id: Optional[str] = None
    error_message: Optional[str] = None


# ============================================================================
# Agent A: Intent Parser Output
# ============================================================================

class ServiceReference(BaseModel):
    """A service/integration referenced in the workflow."""
    name: str
    operations: List[str] = []


class ParsedIntent(BaseModel):
    """Structured intent parsed from user's natural language prompt."""
    triggers: List[str] = Field(
        default_factory=list,
        description="What initiates the workflow (schedule, webhook, email, etc.)"
    )
    actions: List[str] = Field(
        default_factory=list,
        description="What actions should be performed"
    )
    conditions: List[str] = Field(
        default_factory=list,
        description="Conditional logic or filters"
    )
    services: List[ServiceReference] = Field(
        default_factory=list,
        description="External services/integrations needed"
    )
    schedule: Optional[str] = Field(
        None,
        description="Cron expression or schedule description if applicable"
    )
    data_transformations: List[str] = Field(
        default_factory=list,
        description="Data manipulation or transformation steps"
    )
    notes: Optional[str] = Field(
        None,
        description="Any additional context or requirements"
    )


# ============================================================================
# Agent B: Node & Pattern Selector Output
# ============================================================================

class NodeReference(BaseModel):
    """A node in the planned workflow."""
    id: str = Field(..., description="Unique node identifier")
    type: str = Field(..., description="n8n node type (e.g., 'n8n-nodes-base.httpRequest')")
    role: str = Field(..., description="Role in workflow (trigger, action, condition, etc.)")
    operation: Optional[str] = Field(None, description="Specific operation if applicable")


class EdgeReference(BaseModel):
    """A connection between nodes."""
    from_node: str = Field(..., description="Source node ID", alias="from")
    to_node: str = Field(..., description="Target node ID", alias="to")
    output: str = Field(default="main", description="Output type")

    class Config:
        populate_by_name = True


class NodePlan(BaseModel):
    """High-level plan of nodes and connections."""
    nodes: List[NodeReference]
    edges: List[EdgeReference]
    description: Optional[str] = None


# ============================================================================
# Agent C: Human-Readable Planner Output
# ============================================================================

class FlowStep(BaseModel):
    """A simplified step in the workflow for UI display."""
    step_number: int
    title: str
    description: str
    node_type: str


class HumanReadablePlan(BaseModel):
    """Human-friendly representation of the workflow plan."""
    summary: str = Field(..., description="Overall workflow summary")
    steps: List[FlowStep] = Field(
        default_factory=list,
        description="Sequential steps in the workflow"
    )
    services_used: List[str] = Field(
        default_factory=list,
        description="List of services that will be integrated"
    )
    estimated_complexity: str = Field(
        default="medium",
        description="Simple, medium, or complex"
    )
    warnings: List[str] = Field(
        default_factory=list,
        description="Any warnings or considerations for the user"
    )


# ============================================================================
# Agent D: Workflow Skeleton Generator Output
# ============================================================================

class N8nNodePosition(BaseModel):
    """Position of a node in the n8n canvas."""
    x: float = 0
    y: float = 0


class N8nNode(BaseModel):
    """Minimal n8n node structure."""
    id: str
    name: str
    type: str
    typeVersion: float = 1.0
    position: List[float] = Field(default_factory=lambda: [0, 0])
    parameters: Dict[str, Any] = Field(default_factory=dict)


class N8nConnection(BaseModel):
    """n8n connection structure."""
    node: str
    type: str = "main"
    index: int = 0


class WorkflowSkeleton(BaseModel):
    """Minimal valid n8n workflow JSON structure."""
    name: str
    nodes: List[N8nNode]
    connections: Dict[str, Dict[str, List[List[N8nConnection]]]] = Field(
        default_factory=dict
    )
    settings: Dict[str, Any] = Field(
        default_factory=lambda: {"executionOrder": "v1"}
    )
    staticData: Optional[Dict[str, Any]] = None
    tags: List[str] = Field(default_factory=list)
    pinData: Optional[Dict[str, Any]] = None


# ============================================================================
# Agent E: Node Parameter Filler (uses WorkflowSkeleton with filled params)
# ============================================================================
# Output is the same as WorkflowSkeleton, but with fully populated parameters

# ============================================================================
# Agent F: QA / Repair Agent (uses WorkflowSkeleton)
# ============================================================================
# Output is the same as WorkflowSkeleton, but with corrections applied
