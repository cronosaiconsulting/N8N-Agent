"""Workflow generation API routes."""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from app.utils.database import get_db
from app.models.workflow import WorkflowGeneration, WorkflowStatus
from app.schemas.workflow import (
    WorkflowGenerateRequest,
    WorkflowGenerateResponse,
    WorkflowConfirmationRequest,
    WorkflowStatusResponse,
)
from app.services import get_llm_client, get_n8n_client, get_kb_client
from app.agents import (
    IntentParserAgent,
    NodeSelectorAgent,
    HumanReadablePlannerAgent,
    SkeletonGeneratorAgent,
    ParameterFillerAgent,
    QARepairAgent,
)
from app.validation import validate_workflow
from app.config import settings
import logging
import json

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/workflows", tags=["workflows"])


async def run_workflow_pipeline(
    workflow_id: int,
    db: Session,
    skip_to_skeleton: bool = False
):
    """
    Background task to run the full workflow generation pipeline.

    Args:
        workflow_id: ID of the workflow generation record
        db: Database session
        skip_to_skeleton: Skip to skeleton generation (after confirmation)
    """
    try:
        # Get workflow record
        workflow_gen = db.query(WorkflowGeneration).filter(
            WorkflowGeneration.id == workflow_id
        ).first()

        if not workflow_gen:
            logger.error(f"Workflow {workflow_id} not found")
            return

        # Initialize clients and agents
        llm_client = get_llm_client()
        n8n_client = get_n8n_client()
        kb_client = get_kb_client()

        agent_a = IntentParserAgent(llm_client)
        agent_b = NodeSelectorAgent(llm_client, kb_client)
        agent_c = HumanReadablePlannerAgent(llm_client)
        agent_d = SkeletonGeneratorAgent(llm_client, kb_client)
        agent_e = ParameterFillerAgent(llm_client, kb_client)
        agent_f = QARepairAgent(llm_client)

        if not skip_to_skeleton:
            # Agent A: Parse Intent
            logger.info(f"[Workflow {workflow_id}] Running Agent A: Intent Parser")
            parsed_intent = await agent_a.parse(
                workflow_gen.user_prompt,
                workflow_gen.recipe_type
            )
            workflow_gen.parsed_intent = parsed_intent.model_dump()
            workflow_gen.status = WorkflowStatus.INTENT_PARSED
            db.commit()

            # Agent B: Select Nodes
            logger.info(f"[Workflow {workflow_id}] Running Agent B: Node Selector")
            node_plan = await agent_b.select_nodes(parsed_intent)
            workflow_gen.node_plan = node_plan.model_dump()
            workflow_gen.status = WorkflowStatus.PLAN_CREATED
            db.commit()

            # Agent C: Create Human-Readable Plan
            logger.info(f"[Workflow {workflow_id}] Running Agent C: Planner")
            human_plan = await agent_c.create_plan(node_plan)
            workflow_gen.human_readable_plan = human_plan.summary
            db.commit()

            # Check if user confirmation is required
            if settings.enable_user_confirmation:
                logger.info(f"[Workflow {workflow_id}] Awaiting user confirmation")
                workflow_gen.status = WorkflowStatus.AWAITING_CONFIRMATION
                db.commit()
                return  # Stop here, wait for user confirmation

        # If we reach here, either confirmation is disabled or we're resuming after confirmation

        # Agent D: Generate Skeleton
        logger.info(f"[Workflow {workflow_id}] Running Agent D: Skeleton Generator")

        # Reconstruct objects from JSON
        from app.schemas.workflow import NodePlan, ParsedIntent
        node_plan = NodePlan(**workflow_gen.node_plan)
        parsed_intent = ParsedIntent(**workflow_gen.parsed_intent)

        workflow_name = f"AI Generated: {workflow_gen.user_prompt[:50]}"
        skeleton = await agent_d.generate_skeleton(node_plan, workflow_name)
        workflow_gen.workflow_skeleton = skeleton.model_dump()
        workflow_gen.status = WorkflowStatus.SKELETON_GENERATED
        db.commit()

        # Agent E: Fill Parameters
        logger.info(f"[Workflow {workflow_id}] Running Agent E: Parameter Filler")
        filled_workflow = await agent_e.fill_parameters(skeleton, parsed_intent)
        workflow_gen.final_workflow_json = filled_workflow.model_dump()
        workflow_gen.status = WorkflowStatus.PARAMETERS_FILLED
        db.commit()

        # Validate workflow
        logger.info(f"[Workflow {workflow_id}] Validating workflow")
        is_valid, errors = validate_workflow(filled_workflow)

        if not is_valid:
            logger.warning(f"[Workflow {workflow_id}] Validation failed, running Agent F")
            workflow_gen.validation_errors = errors
            workflow_gen.status = WorkflowStatus.VALIDATION_FAILED
            db.commit()

            # Agent F: Repair
            max_attempts = 3
            for attempt in range(1, max_attempts + 1):
                repaired = await agent_f.repair(filled_workflow, errors, attempt)
                is_valid, errors = validate_workflow(repaired)

                if is_valid:
                    filled_workflow = repaired
                    workflow_gen.final_workflow_json = filled_workflow.model_dump()
                    workflow_gen.repair_attempts = attempt
                    break

            if not is_valid:
                workflow_gen.status = WorkflowStatus.FAILED
                workflow_gen.error_message = f"Validation failed after {max_attempts} repair attempts"
                db.commit()
                return

        workflow_gen.status = WorkflowStatus.VALIDATED
        workflow_gen.validation_errors = None
        db.commit()

        # Stage in n8n (create disabled workflow)
        logger.info(f"[Workflow {workflow_id}] Staging in n8n")
        workflow_json = filled_workflow.model_dump(exclude={"tags", "pinData", "staticData"}, exclude_none=True)

        n8n_response = await n8n_client.create_workflow(workflow_json, active=False)
        workflow_gen.n8n_workflow_id = n8n_response.get("id")
        workflow_gen.n8n_workflow_name = n8n_response.get("name")
        workflow_gen.status = WorkflowStatus.STAGED_IN_N8N
        db.commit()

        logger.info(f"[Workflow {workflow_id}] Pipeline complete! n8n ID: {workflow_gen.n8n_workflow_id}")

    except Exception as e:
        logger.error(f"[Workflow {workflow_id}] Pipeline failed: {e}", exc_info=True)
        workflow_gen.status = WorkflowStatus.FAILED
        workflow_gen.error_message = str(e)
        db.commit()


@router.post("/generate", response_model=WorkflowGenerateResponse)
async def generate_workflow(
    request: WorkflowGenerateRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Initiate workflow generation from natural language prompt.
    """
    logger.info(f"Received workflow generation request: {request.prompt[:100]}")

    # Create database record
    workflow_gen = WorkflowGeneration(
        user_prompt=request.prompt,
        recipe_type=request.recipe_type,
        status=WorkflowStatus.INTENT_PARSED
    )
    db.add(workflow_gen)
    db.commit()
    db.refresh(workflow_gen)

    # Run pipeline in background
    background_tasks.add_task(run_workflow_pipeline, workflow_gen.id, db)

    return WorkflowGenerateResponse(
        workflow_id=workflow_gen.id,
        status=workflow_gen.status.value,
        awaiting_confirmation=False
    )


@router.post("/confirm", response_model=WorkflowStatusResponse)
async def confirm_workflow(
    request: WorkflowConfirmationRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Confirm or reject a workflow plan.
    """
    workflow_gen = db.query(WorkflowGeneration).filter(
        WorkflowGeneration.id == request.workflow_id
    ).first()

    if not workflow_gen:
        raise HTTPException(status_code=404, detail="Workflow not found")

    if workflow_gen.status != WorkflowStatus.AWAITING_CONFIRMATION:
        raise HTTPException(
            status_code=400,
            detail=f"Workflow is not awaiting confirmation (current status: {workflow_gen.status})"
        )

    if not request.confirmed:
        workflow_gen.status = WorkflowStatus.FAILED
        workflow_gen.error_message = "User rejected the plan"
        if request.feedback:
            workflow_gen.error_message += f": {request.feedback}"
        db.commit()

        return WorkflowStatusResponse(
            workflow_id=workflow_gen.id,
            status=workflow_gen.status.value,
            created_at=workflow_gen.created_at,
            error_message=workflow_gen.error_message
        )

    # User confirmed, continue pipeline
    background_tasks.add_task(run_workflow_pipeline, workflow_gen.id, db, skip_to_skeleton=True)

    return WorkflowStatusResponse(
        workflow_id=workflow_gen.id,
        status="processing",
        created_at=workflow_gen.created_at,
        human_readable_plan=workflow_gen.human_readable_plan
    )


@router.get("/{workflow_id}", response_model=WorkflowStatusResponse)
async def get_workflow_status(
    workflow_id: int,
    db: Session = Depends(get_db)
):
    """
    Get the current status of a workflow generation.
    """
    workflow_gen = db.query(WorkflowGeneration).filter(
        WorkflowGeneration.id == workflow_id
    ).first()

    if not workflow_gen:
        raise HTTPException(status_code=404, detail="Workflow not found")

    return WorkflowStatusResponse(
        workflow_id=workflow_gen.id,
        status=workflow_gen.status.value,
        created_at=workflow_gen.created_at,
        updated_at=workflow_gen.updated_at,
        human_readable_plan=workflow_gen.human_readable_plan,
        final_workflow_json=workflow_gen.final_workflow_json,
        n8n_workflow_id=workflow_gen.n8n_workflow_id,
        error_message=workflow_gen.error_message
    )


@router.post("/{workflow_id}/activate")
async def activate_workflow(
    workflow_id: int,
    db: Session = Depends(get_db)
):
    """
    Activate a workflow in n8n.
    """
    workflow_gen = db.query(WorkflowGeneration).filter(
        WorkflowGeneration.id == workflow_id
    ).first()

    if not workflow_gen:
        raise HTTPException(status_code=404, detail="Workflow not found")

    if not workflow_gen.n8n_workflow_id:
        raise HTTPException(
            status_code=400,
            detail="Workflow has not been staged in n8n yet"
        )

    # Activate in n8n
    n8n_client = get_n8n_client()
    await n8n_client.activate_workflow(workflow_gen.n8n_workflow_id)

    # Update status
    workflow_gen.status = WorkflowStatus.ACTIVE_IN_N8N
    workflow_gen.is_active = 1
    db.commit()

    return {"message": "Workflow activated", "n8n_workflow_id": workflow_gen.n8n_workflow_id}


@router.get("/", response_model=List[WorkflowStatusResponse])
async def list_workflows(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """
    List all workflow generations.
    """
    workflows = db.query(WorkflowGeneration).order_by(
        WorkflowGeneration.created_at.desc()
    ).offset(skip).limit(limit).all()

    return [
        WorkflowStatusResponse(
            workflow_id=w.id,
            status=w.status.value,
            created_at=w.created_at,
            updated_at=w.updated_at,
            human_readable_plan=w.human_readable_plan,
            final_workflow_json=w.final_workflow_json,
            n8n_workflow_id=w.n8n_workflow_id,
            error_message=w.error_message
        )
        for w in workflows
    ]
